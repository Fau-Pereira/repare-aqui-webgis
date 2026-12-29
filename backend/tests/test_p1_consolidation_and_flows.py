import csv
import io
import json
from pathlib import Path
import sys
from unittest.mock import patch

from flask_migrate import upgrade as alembic_upgrade
import pytest
from sqlalchemy import inspect as sa_inspect
from werkzeug.security import generate_password_hash

BACKEND_DIR = Path(__file__).resolve().parents[1]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app import create_app, db  # noqa: E402
from app.catalogs import seed_catalogos_iniciais  # noqa: E402
from app.models import HistoricoStatus, Ocorrencia, Usuario  # noqa: E402

CPF_VALIDO = "52998224725"


@pytest.fixture
def app():
    application = create_app(
        test_config={
            "TESTING": True,
            "APP_ENV": "testing",
            "SQLALCHEMY_DATABASE_URI": "sqlite:///:memory:",
            "SECRET_KEY": "test-secret-key-p1-only-pytest",
            "JWT_SECRET_KEY": "test-jwt-secret-key-p1-only-pytest",
            "DEMO_GOVBR_ENABLED": True,
            "RATELIMIT_ENABLED": False,
        }
    )
    with application.app_context():
        db.create_all()
        seed_catalogos_iniciais()
        gestor = Usuario(
            nome_completo="Gestor P1",
            email="gestor@salvador.ba.gov.br",
            senha_hash=generate_password_hash("SenhaForte#2026"),
            tipo_perfil="corporativo",
        )
        db.session.add(gestor)
        db.session.commit()
    yield application
    with application.app_context():
        db.session.remove()
        db.drop_all()


@pytest.fixture
def client(app):
    return app.test_client()


def _headers_cidadao(client):
    res = client.post(
        "/api/auth/login-govbr",
        json={"cpf": CPF_VALIDO, "senha": "senha_cidadao_123", "nome": "Ana Cidada"},
    )
    token = res.get_json()["access_token"]
    return {"Authorization": f"Bearer {token}"}


def _headers_corporativo(client):
    res = client.post(
        "/api/auth/login-corporativo",
        json={"email": "gestor@salvador.ba.gov.br", "senha": "SenhaForte#2026"},
    )
    token = res.get_json()["access_token"]
    return {"Authorization": f"Bearer {token}"}


# --- B-08: Migração Alembic limpa em banco vazio ---

def test_alembic_upgrade_cria_schema_completo(tmp_path):
    db_file = tmp_path / "alembic_test.sqlite"
    application = create_app(
        test_config={
            "TESTING": True,
            "APP_ENV": "testing",
            "SQLALCHEMY_DATABASE_URI": f"sqlite:///{db_file.as_posix()}",
            "SECRET_KEY": "test-secret-key-alembic",
            "JWT_SECRET_KEY": "test-jwt-secret-key-alembic",
            "RATELIMIT_ENABLED": False,
        }
    )
    migrations_dir = str(BACKEND_DIR / "migrations")
    with application.app_context():
        alembic_upgrade(directory=migrations_dir, revision="head")
        tabelas = set(sa_inspect(db.engine).get_table_names())
        esperadas = {
            "usuarios",
            "secretarias",
            "categorias_ocorrencia",
            "ocorrencias",
            "historico_status",
            "tokens_acesso",
            "alembic_version",
        }
        assert esperadas.issubset(tabelas)
        db.session.remove()
        db.engine.dispose()


# --- B-09: Seed idempotente + categorias + HistoricoStatus atômico + MTTR ---

def test_seed_catalogos_idempotente_e_endpoint_categorias(app, client):
    runner = app.test_cli_runner()
    res = runner.invoke(args=["seed-catalogos"])
    assert res.exit_code == 0
    assert "0 secretarias e 0 categorias criadas" in res.output

    cats = client.get("/api/cidadao/categorias")
    assert cats.status_code == 200
    nomes = [c["nome"] for c in cats.get_json()]
    assert "Buraco na via" in nomes
    assert "Semáforo quebrado" in nomes


@patch("app.services.ocorrencia_svc.enviar_email_confirmacao", return_value=True)
@patch(
    "app.services.ocorrencia_svc.analisar_ocorrencia_agente",
    return_value={"urgencia": "Alta", "secretaria": "TRANSALVADOR"},
)
def test_historico_status_atomico_e_mttr(_mock_ia, _mock_mail, app, client):
    h_cid = _headers_cidadao(client)
    h_corp = _headers_corporativo(client)

    reg = client.post(
        "/api/cidadao/registrar",
        headers=h_cid,
        json={
            "tipo": "Semáforo quebrado",
            "descricao": "Semáforo apagado no cruzamento principal",
            "latitude": -12.9714,
            "longitude": -38.5014,
        },
    )
    assert reg.status_code == 201

    with app.app_context():
        occ = Ocorrencia.query.first()
        assert occ.secretaria_id is not None
        assert occ.categoria_id is not None
        assert HistoricoStatus.query.filter_by(ocorrencia_id=occ.id).count() == 1
        occ_id = occ.id

    # Transições: Aberto -> Em Andamento -> Resolvido
    r1 = client.put(
        f"/api/corporativo/ocorrencias/{occ_id}/status",
        headers=h_corp,
        json={"status": "Em Andamento", "observacao": "Equipe deslocada para o local"},
    )
    assert r1.status_code == 200
    assert r1.get_json()["resolvido_em"] is None

    r2 = client.put(
        f"/api/corporativo/ocorrencias/{occ_id}/status",
        headers=h_corp,
        json={"status": "Resolvido", "observacao": "Semáforo religado e testado"},
    )
    assert r2.status_code == 200
    assert r2.get_json()["resolvido_em"] is not None

    # Consulta trilha de auditoria completa
    hist = client.get(f"/api/corporativo/ocorrencias/{occ_id}/historico", headers=h_corp)
    assert hist.status_code == 200
    eventos = hist.get_json()
    assert len(eventos) == 3
    assert [e["novo_status"] for e in eventos] == ["Aberto", "Em Andamento", "Resolvido"]
    assert eventos[1]["status_anterior"] == "Aberto"
    assert eventos[2]["status_anterior"] == "Em Andamento"
    assert eventos[2]["alterado_por"] == "Gestor P1"
    assert eventos[2]["observacao"] == "Semáforo religado e testado"

    # KPIs agregados em SQL incluem taxa_resolucao e MTTR
    painel = client.get("/api/corporativo/ocorrencias", headers=h_corp).get_json()
    assert painel["resumo"]["total"] == 1
    assert painel["resumo"]["resolvidos"] == 1
    assert painel["resumo"]["taxa_resolucao_pct"] == 100.0
    assert painel["resumo"]["tempo_medio_resolucao_horas"] is not None
    assert painel["resumo"]["tempo_medio_resolucao_horas"] >= 0.0


# --- B-11: Paginação e filtros server-side ---

@patch("app.services.ocorrencia_svc.enviar_email_confirmacao", return_value=True)
@patch(
    "app.services.ocorrencia_svc.analisar_ocorrencia_agente",
    return_value={"urgencia": "Média", "secretaria": "SEMAN"},
)
def test_paginacao_e_filtros_corporativo(_mock_ia, _mock_mail, client):
    h_cid = _headers_cidadao(client)
    h_corp = _headers_corporativo(client)

    for idx in range(5):
        client.post(
            "/api/cidadao/registrar",
            headers=h_cid,
            json={
                "tipo": "Buraco na via" if idx < 3 else "Calçada irregular",
                "descricao": f"Ocorrencia numero {idx}",
                "latitude": -12.97 - idx * 0.001,
                "longitude": -38.50,
            },
        )

    pag1 = client.get("/api/corporativo/ocorrencias?page=1&per_page=2", headers=h_corp).get_json()
    assert len(pag1["items"]) == 2
    assert pag1["meta"]["total"] == 5
    assert pag1["meta"]["total_pages"] == 3

    filtrado = client.get("/api/corporativo/ocorrencias?q=Calçada", headers=h_corp).get_json()
    assert filtrado["meta"]["total"] == 2
    assert all(item["tipo"] == "Calçada irregular" for item in filtrado["items"])


# --- B-10: Exportação CSV e GeoJSON (RFC 7946) sem PII via API e CLI ---

@patch("app.services.ocorrencia_svc.enviar_email_confirmacao", return_value=True)
@patch(
    "app.services.ocorrencia_svc.analisar_ocorrencia_agente",
    return_value={"urgencia": "Baixa", "secretaria": "LIMPURB"},
)
def test_exportacao_csv_e_geojson_sem_pii(_mock_ia, _mock_mail, app, client, tmp_path):
    h_cid = _headers_cidadao(client)
    h_corp = _headers_corporativo(client)

    client.post(
        "/api/cidadao/registrar",
        headers=h_cid,
        json={
            "tipo": "Entulho na calçada",
            "descricao": "Restos de obra na rua X",
            "latitude": -12.9812,
            "longitude": -38.5123,
        },
    )

    # Sem auth -> 401; cidadão -> 403
    assert client.get("/api/corporativo/exportar?formato=geojson").status_code == 401
    assert client.get("/api/corporativo/exportar?formato=geojson", headers=h_cid).status_code == 403
    assert client.get("/api/corporativo/exportar?formato=xml", headers=h_corp).status_code == 400

    # GeoJSON RFC 7946: ordem [longitude, latitude] e ZERO PII
    res_geo = client.get("/api/corporativo/exportar?formato=geojson", headers=h_corp)
    assert res_geo.status_code == 200
    texto_geo = res_geo.get_data(as_text=True)
    assert CPF_VALIDO not in texto_geo
    assert "usuario_id" not in texto_geo
    assert "Ana Cidada" not in texto_geo

    geo = json.loads(texto_geo)
    assert geo["type"] == "FeatureCollection"
    assert len(geo["features"]) == 1
    feat = geo["features"][0]
    assert feat["geometry"]["type"] == "Point"
    assert feat["geometry"]["coordinates"] == [-38.5123, -12.9812]
    assert feat["properties"]["secretaria"] == "LIMPURB"

    # CSV: colunas esperadas e ZERO PII
    res_csv = client.get("/api/corporativo/exportar?formato=csv", headers=h_corp)
    assert res_csv.status_code == 200
    texto_csv = res_csv.get_data(as_text=True)
    assert CPF_VALIDO not in texto_csv
    assert "usuario_id" not in texto_csv
    linhas = list(csv.DictReader(io.StringIO(texto_csv)))
    assert len(linhas) == 1
    assert linhas[0]["tipo"] == "Entulho na calçada"
    assert linhas[0]["secretaria"] == "LIMPURB"

    # CLI export-data
    runner = app.test_cli_runner()
    destino = tmp_path / "saida.geojson"
    res_cli = runner.invoke(args=["export-data", "--formato", "geojson", "--saida", str(destino)])
    assert res_cli.exit_code == 0
    assert destino.exists()
    assert json.loads(destino.read_text(encoding="utf-8"))["type"] == "FeatureCollection"


# --- B-11 / B-14: Health checks, Request-ID e OpenAPI 3.1 ---

def test_health_checks_request_id_e_openapi(client):
    live = client.get("/api/health/live")
    assert live.status_code == 200
    assert "X-Request-ID" in live.headers

    ready = client.get("/api/health/ready")
    assert ready.status_code == 200
    assert ready.get_json()["database"] == "ok"

    spec_res = client.get("/api/openapi.json")
    assert spec_res.status_code == 200
    spec = spec_res.get_json()
    assert spec["openapi"] == "3.1.0"
    assert "/api/corporativo/exportar" in spec["paths"]

    docs_res = client.get("/api/docs")
    assert docs_res.status_code == 200
    assert "swagger-ui" in docs_res.get_data(as_text=True)
