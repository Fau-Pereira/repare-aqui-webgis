import json
from pathlib import Path
import sys
from unittest.mock import patch

import duckdb
from flask_migrate import upgrade as alembic_upgrade
import pytest
from werkzeug.security import generate_password_hash

ROOT_DIR = Path(__file__).resolve().parents[2]
BACKEND_DIR = ROOT_DIR / "backend"
ANALYTICS_DIR = ROOT_DIR / "data-analytics"
for p in (str(BACKEND_DIR), str(ANALYTICS_DIR)):
    if p not in sys.path:
        sys.path.insert(0, p)

from app import create_app, db  # noqa: E402
from app.catalogs import seed_catalogos_iniciais  # noqa: E402
from app.models import Usuario  # noqa: E402
from app.services.geo_svc import seed_territorios_salvador  # noqa: E402
from app.services.webhook_svc import assinar_payload_webhook, construir_envelope_evento  # noqa: E402
from inteligencia_territorial import gerar_inteligencia_territorial  # noqa: E402
from medallion_pipeline import executar_pipeline_medalhao  # noqa: E402

CPF_A = "52998224725"


@pytest.fixture
def app(tmp_path):
    db_file = tmp_path / "p3_test.sqlite"
    application = create_app(
        test_config={
            "TESTING": True,
            "APP_ENV": "testing",
            "SQLALCHEMY_DATABASE_URI": f"sqlite:///{db_file.as_posix()}",
            "SECRET_KEY": "test-secret-key-p3-long-enough-32-bytes-minimum",
            "JWT_SECRET_KEY": "test-jwt-secret-key-p3-long-enough-32-bytes-minimum",
            "DEMO_GOVBR_ENABLED": True,
            "ENFORCE_SALVADOR_BOUNDS": True,
            "RATELIMIT_ENABLED": False,
        }
    )
    with application.app_context():
        alembic_upgrade(directory=str(BACKEND_DIR / "migrations"), revision="head")
        seed_catalogos_iniciais()
        seed_territorios_salvador()
        db.session.add(
            Usuario(
                nome_completo="Admin P3",
                email="admin@salvador.ba.gov.br",
                senha_hash=generate_password_hash("SenhaForte#2026"),
                tipo_perfil="admin_central",
            )
        )
        db.session.commit()
    yield application
    with application.app_context():
        db.session.remove()
        db.engine.dispose()


@pytest.fixture
def client(app):
    return app.test_client()


def _auth_cidadao(client):
    r = client.post("/api/auth/login-govbr", json={"cpf": CPF_A, "senha": "senha_demo_123", "nome": "Cidadao P3"})
    return {"Authorization": f"Bearer {r.get_json()['access_token']}"}


def _auth_admin(client):
    r = client.post("/api/auth/login-corporativo", json={"email": "admin@salvador.ba.gov.br", "senha": "SenhaForte#2026"})
    return {"Authorization": f"Bearer {r.get_json()['access_token']}"}


@patch("app.services.ocorrencia_svc.enviar_email_confirmacao", return_value=True)
def test_transparencia_ativa_dados_abertos_e_hotspots(_mock_mail, client):
    h_cid = _auth_cidadao(client)
    h_adm = _auth_admin(client)

    r1 = client.post(
        "/api/cidadao/registrar",
        headers=h_cid,
        json={"tipo": "Buraco na via", "descricao": "Buraco 1", "latitude": -13.008, "longitude": -38.528},
    )
    client.post(
        "/api/cidadao/registrar",
        headers=h_cid,
        json={"tipo": "Buraco na via", "descricao": "Buraco 2", "latitude": -13.0081, "longitude": -38.5281},
    )
    client.put(
        f"/api/corporativo/ocorrencias/{r1.get_json()['id']}/status",
        headers=h_adm,
        json={"status": "Resolvido"},
    )

    # Indicadores públicos sem autenticação
    ind = client.get("/api/transparencia/indicadores")
    assert ind.status_code == 200
    body = ind.get_json()
    assert body["resumo"]["total"] == 2
    assert body["resumo"]["resolvidos"] == 1
    assert body["resumo"]["taxa_resolucao_pct"] == 50.0
    assert len(body["por_categoria"]) == 1

    # Hotspots públicos
    hot = client.get("/api/transparencia/hotspots")
    assert hot.status_code == 200
    assert hot.get_json()[0]["total"] == 2

    # Dados abertos CC-BY-4.0 sem PII
    geo_res = client.get("/api/transparencia/dados-abertos?formato=geojson")
    assert geo_res.status_code == 200
    assert geo_res.headers.get("X-License") == "CC-BY-4.0"
    texto = geo_res.get_data(as_text=True)
    assert CPF_A not in texto
    assert "Cidadao P3" not in texto
    assert json.loads(texto)["type"] == "FeatureCollection"

    csv_res = client.get("/api/transparencia/dados-abertos?formato=csv")
    assert csv_res.status_code == 200
    assert CPF_A not in csv_res.get_data(as_text=True)


def test_multimunicipio_oidc_e_webhook(app, client, monkeypatch):
    runner = app.test_cli_runner()
    res_seed = runner.invoke(
        args=[
            "seed-municipio",
            "--slug",
            "salvador-ba",
            "--nome",
            "Salvador",
            "--uf",
            "BA",
            "--ibge",
            "2927408",
        ]
    )
    assert res_seed.exit_code == 0

    cfg_mun = client.get("/api/config/municipio")
    assert cfg_mun.status_code == 200
    assert cfg_mun.get_json()["slug"] == "salvador-ba"

    # OIDC sem variáveis -> 501; com variáveis -> URL PKCE S256
    monkeypatch.delenv("OIDC_ISSUER_URL", raising=False)
    assert client.get("/api/auth/oidc/config").get_json()["oidc_habilitado"] is False
    assert client.get("/api/auth/oidc/authorize").status_code == 501

    monkeypatch.setenv("OIDC_ISSUER_URL", "https://sso.staging.acesso.gov.br")
    monkeypatch.setenv("OIDC_CLIENT_ID", "repareaqui-salvador")
    monkeypatch.setenv("OIDC_REDIRECT_URI", "https://repareaqui.salvador.ba.gov.br/callback")
    auth_oidc = client.get("/api/auth/oidc/authorize")
    assert auth_oidc.status_code == 200
    url = auth_oidc.get_json()["authorization_url"]
    assert "code_challenge_method=S256" in url
    assert "client_id=repareaqui-salvador" in url

    # Webhook assinado HMAC-SHA256
    monkeypatch.setenv("WEBHOOK_SIGNING_SECRET", "chave-hmac-integracao-156-teste")
    corpo, headers = construir_envelope_evento("ocorrencia.criada", {"protocolo": "REP-123"})
    esperado = assinar_payload_webhook(corpo, "chave-hmac-integracao-156-teste")
    assert headers["X-RepareAqui-Signature"] == esperado
    assert headers["X-RepareAqui-Event"] == "ocorrencia.criada"


@patch("app.services.ocorrencia_svc.enviar_email_confirmacao", return_value=True)
def test_inteligencia_territorial_equidade_e_hotspots_zscore(_mock_mail, app, client, tmp_path):
    h_cid = _auth_cidadao(client)
    h_adm = _auth_admin(client)

    # 1 ocorrência resolvida na Barra (Baixa vulnerabilidade)
    r_barra = client.post(
        "/api/cidadao/registrar",
        headers=h_cid,
        json={"tipo": "Buraco na via", "descricao": "Buraco Barra", "latitude": -13.008, "longitude": -38.528},
    )
    client.put(
        f"/api/corporativo/ocorrencias/{r_barra.get_json()['id']}/status",
        headers=h_adm,
        json={"status": "Resolvido"},
    )

    # 3 ocorrências abertas na mesma célula em Cajazeiras (Alta vulnerabilidade -> hotspot)
    for idx in range(3):
        client.post(
            "/api/cidadao/registrar",
            headers=h_cid,
            json={
                "tipo": "Entulho na calçada",
                "descricao": f"Entulho Cajazeiras {idx}",
                "latitude": -12.885,
                "longitude": -38.405,
            },
        )

    lakehouse_dir = tmp_path / "lakehouse"
    db_url = app.config["SQLALCHEMY_DATABASE_URI"]
    executar_pipeline_medalhao(db_url, lakehouse_dir, incremental=False)
    relatorio = gerar_inteligencia_territorial(lakehouse_dir)

    # Barra (100% resolvida) vs Cajazeiras (0% resolvida) -> gap de -100 pp
    assert relatorio["equidade_por_vulnerabilidade"]["Baixa"]["taxa_resolucao_pct"] == 100.0
    assert relatorio["equidade_por_vulnerabilidade"]["Alta"]["taxa_resolucao_pct"] == 0.0
    assert relatorio["gap_resolucao_alta_vs_baixa_pp"] == -100.0

    con = duckdb.connect(":memory:")
    top_hotspot = con.execute(
        f"SELECT prefeitura_bairro, recorrencias, z_score FROM read_parquet('{(lakehouse_dir / 'gold' / 'agg_hotspots_estatisticos.parquet').as_posix()}') LIMIT 1"
    ).fetchone()
    con.close()
    assert top_hotspot[0] == "III - Cajazeiras"
    assert top_hotspot[1] == 3
    assert top_hotspot[2] > 0
