import io
import json
from pathlib import Path
import sys
from unittest.mock import patch

import duckdb
from flask_migrate import upgrade as alembic_upgrade
from PIL import Image
import pytest
from sqlalchemy import inspect as sa_inspect
from werkzeug.security import generate_password_hash

ROOT_DIR = Path(__file__).resolve().parents[2]
BACKEND_DIR = ROOT_DIR / "backend"
ANALYTICS_DIR = ROOT_DIR / "data-analytics"
for p in (str(BACKEND_DIR), str(ANALYTICS_DIR)):
    if p not in sys.path:
        sys.path.insert(0, p)

from app import create_app, db  # noqa: E402
from app.catalogs import seed_catalogos_iniciais  # noqa: E402
from app.models import AuditoriaTriagemIA, Ocorrencia, Secretaria, UnidadeTerritorial, Usuario  # noqa: E402
from app.services.geo_svc import seed_territorios_salvador  # noqa: E402
from evals.evaluate_triagem import avaliar_dataset  # noqa: E402
from export_data import exportar_gold_para_csv  # noqa: E402
from medallion_pipeline import executar_pipeline_medalhao  # noqa: E402

CPF_A = "52998224725"
CPF_B = "11144477735"


@pytest.fixture
def app(tmp_path):
    db_file = tmp_path / "p2_test.sqlite"
    upload_dir = tmp_path / "uploads"
    application = create_app(
        test_config={
            "TESTING": True,
            "APP_ENV": "testing",
            "SQLALCHEMY_DATABASE_URI": f"sqlite:///{db_file.as_posix()}",
            "SECRET_KEY": "test-secret-key-p2-long-enough-32-bytes-minimum",
            "JWT_SECRET_KEY": "test-jwt-secret-key-p2-long-enough-32-bytes-minimum",
            "DEMO_GOVBR_ENABLED": True,
            "ENFORCE_SALVADOR_BOUNDS": True,
            "UPLOAD_FOLDER": str(upload_dir),
            "RATELIMIT_ENABLED": False,
        }
    )
    with application.app_context():
        alembic_upgrade(directory=str(BACKEND_DIR / "migrations"), revision="head")
        seed_catalogos_iniciais()
        seed_territorios_salvador()

        sec_seman = Secretaria.query.filter_by(sigla="SEMAN").first()
        sec_limpurb = Secretaria.query.filter_by(sigla="LIMPURB").first()
        pb_barra = UnidadeTerritorial.query.filter_by(tipo="prefeitura_bairro", nome="VI - Barra / Pituba").first()

        db.session.add_all([
            Usuario(
                nome_completo="Admin Central",
                email="admin@salvador.ba.gov.br",
                senha_hash=generate_password_hash("SenhaForte#2026"),
                tipo_perfil="admin_central",
            ),
            Usuario(
                nome_completo="Operador SEMAN",
                email="seman@salvador.ba.gov.br",
                senha_hash=generate_password_hash("SenhaForte#2026"),
                tipo_perfil="operador_secretaria",
                secretaria_id=sec_seman.id,
            ),
            Usuario(
                nome_completo="Operador LIMPURB",
                email="limpurb@salvador.ba.gov.br",
                senha_hash=generate_password_hash("SenhaForte#2026"),
                tipo_perfil="operador_secretaria",
                secretaria_id=sec_limpurb.id,
            ),
            Usuario(
                nome_completo="Gestor Barra Pituba",
                email="barra@salvador.ba.gov.br",
                senha_hash=generate_password_hash("SenhaForte#2026"),
                tipo_perfil="gestor_regional",
                prefeitura_bairro_id=pb_barra.id,
            ),
        ])
        db.session.commit()

    yield application
    with application.app_context():
        db.session.remove()
        db.engine.dispose()


@pytest.fixture
def client(app):
    return app.test_client()


def _auth_cidadao(client, cpf=CPF_A, nome="Cidadao P2"):
    r = client.post("/api/auth/login-govbr", json={"cpf": cpf, "senha": "senha_demo_123", "nome": nome})
    return {"Authorization": f"Bearer {r.get_json()['access_token']}"}


def _auth_corp(client, email):
    r = client.post("/api/auth/login-corporativo", json={"email": email, "senha": "SenhaForte#2026"})
    return {"Authorization": f"Bearer {r.get_json()['access_token']}"}


# --- P2.1: Alembic 0002, validação de perímetro Salvador, enriquecimento territorial, bbox e proximidade ---

def test_alembic_0002_e_seed_territorios_idempotente(app):
    with app.app_context():
        tabelas = set(sa_inspect(db.engine).get_table_names())
        assert {"unidades_territoriais", "auditoria_triagem_ia", "apoios_ocorrencia"}.issubset(tabelas)
        assert UnidadeTerritorial.query.filter_by(tipo="prefeitura_bairro").count() == 10

    runner = app.test_cli_runner()
    res = runner.invoke(args=["seed-territorios"])
    assert res.exit_code == 0
    assert "0 município, 0 prefeituras-bairro e 0 bairros" in res.output


@patch("app.services.ocorrencia_svc.enviar_email_confirmacao", return_value=True)
def test_geoprocessamento_salvador_enriquecimento_duplicidade_e_bbox(_mock_mail, client):
    h_cid = _auth_cidadao(client)

    # Fora de Salvador (São Paulo) -> HTTP 422
    fora = client.post(
        "/api/cidadao/registrar",
        headers=h_cid,
        json={"tipo": "Buraco na via", "descricao": "Teste fora", "latitude": -23.5505, "longitude": -46.6333},
    )
    assert fora.status_code == 422

    # Dentro da Barra (Salvador) -> enriquece bairro e Prefeitura-Bairro automaticamente
    r1 = client.post(
        "/api/cidadao/registrar",
        headers=h_cid,
        json={"tipo": "Buraco na via", "descricao": "Cratera na Av. Oceânica", "latitude": -13.0080, "longitude": -38.5280},
    )
    assert r1.status_code == 201
    b1 = r1.get_json()
    assert b1["bairro"] == "Barra"
    assert b1["prefeitura_bairro"] == "VI - Barra / Pituba"
    assert b1["possiveis_duplicatas"] == []

    # Segundo registro a ~10m detecta possível duplicata
    r2 = client.post(
        "/api/cidadao/registrar",
        headers=h_cid,
        json={"tipo": "Buraco na via", "descricao": "Mesmo buraco", "latitude": -13.00805, "longitude": -38.52805},
    )
    assert r2.status_code == 201
    assert len(r2.get_json()["possiveis_duplicatas"]) == 1

    # Endpoint de proximidade e filtro BBOX
    prox = client.get("/api/cidadao/ocorrencias/proximas?lat=-13.0080&lng=-38.5280&raio_m=50")
    assert prox.status_code == 200
    assert len(prox.get_json()) == 2

    bbox_ok = client.get("/api/cidadao/ocorrencias?bbox=-38.54,-13.02,-38.51,-12.99")
    assert bbox_ok.status_code == 200
    assert len(bbox_ok.get_json()) == 2

    bbox_vazio = client.get("/api/cidadao/ocorrencias?bbox=-38.40,-12.90,-38.35,-12.85")
    assert bbox_vazio.status_code == 200
    assert bbox_vazio.get_json() == []


# --- P2.2: Auditoria IA, revisão HITL e Golden Dataset (Precision/Recall/F1 + Prompt Injection) ---

@patch("app.services.ocorrencia_svc.enviar_email_confirmacao", return_value=True)
def test_auditoria_ia_hitl_e_concordancia(_mock_mail, app, client):
    h_cid = _auth_cidadao(client)
    h_admin = _auth_corp(client, "admin@salvador.ba.gov.br")

    r = client.post(
        "/api/cidadao/registrar",
        headers=h_cid,
        json={"tipo": "Buraco na via", "descricao": "Cratera profunda na pista", "latitude": -12.975, "longitude": -38.512},
    )
    occ_id = r.get_json()["id"]

    # Verifica AuditoriaTriagemIA gravada
    aud = client.get(f"/api/corporativo/ocorrencias/{occ_id}/auditoria-ia", headers=h_admin)
    assert aud.status_code == 200
    logs_ia = aud.get_json()
    assert len(logs_ia) == 1
    assert logs_ia[0]["origem_triagem"] == "fallback_regras"
    assert logs_ia[0]["urgencia_ia"] == "Alta"
    assert logs_ia[0]["requer_revisao_humana"] is True

    # Revisão humana HITL confirmando a sugestão da IA
    rev = client.put(
        f"/api/corporativo/ocorrencias/{occ_id}/triagem",
        headers=h_admin,
        json={"urgencia": "Alta", "secretaria_sigla": "SEMAN", "observacao": "Confirmado pelo despachante"},
    )
    assert rev.status_code == 200

    painel = client.get("/api/corporativo/ocorrencias", headers=h_admin).get_json()
    assert painel["resumo"]["taxa_concordancia_ia_pct"] == 100.0
    with app.app_context():
        assert AuditoriaTriagemIA.query.count() == 1


def test_golden_dataset_qualidade_e_resistencia_prompt_injection():
    relatorio = avaliar_dataset(usar_llm=False)
    assert relatorio["total_casos"] >= 20
    assert relatorio["urgencia"]["accuracy"] >= 0.90
    assert relatorio["secretaria"]["accuracy"] >= 0.90
    assert relatorio["recall_urgencia_alta"] >= 0.95
    assert relatorio["prompt_injection_resistencia"] == 1.0


# --- P2.4: RBAC por Secretaria/Regional, Apoio Comunitário e Upload Seguro sem EXIF ---

@patch("app.services.ocorrencia_svc.enviar_email_confirmacao", return_value=True)
def test_rbac_secretaria_regional_apoio_e_upload_sem_exif(_mock_mail, app, client):
    h_cid_a = _auth_cidadao(client, CPF_A, "Cid A")
    h_cid_b = _auth_cidadao(client, CPF_B, "Cid B")
    h_seman = _auth_corp(client, "seman@salvador.ba.gov.br")
    h_limpurb = _auth_corp(client, "limpurb@salvador.ba.gov.br")
    h_barra = _auth_corp(client, "barra@salvador.ba.gov.br")

    # Ocorrência SEMAN na Barra
    r_seman = client.post(
        "/api/cidadao/registrar",
        headers=h_cid_a,
        json={"tipo": "Buraco na via", "descricao": "Buraco na Barra", "latitude": -13.008, "longitude": -38.528},
    )
    occ_seman_id = r_seman.get_json()["id"]

    # Ocorrência LIMPURB em Itapuã
    client.post(
        "/api/cidadao/registrar",
        headers=h_cid_a,
        json={"tipo": "Entulho na calçada", "descricao": "Entulho em Itapuã", "latitude": -12.940, "longitude": -38.370},
    )

    # RBAC: SEMAN vê apenas sua ocorrência; LIMPURB não pode alterar status da ocorrência da SEMAN (403)
    assert client.get("/api/corporativo/ocorrencias", headers=h_seman).get_json()["meta"]["total"] == 1
    assert client.get("/api/corporativo/ocorrencias", headers=h_limpurb).get_json()["meta"]["total"] == 1
    assert client.get("/api/corporativo/ocorrencias", headers=h_barra).get_json()["meta"]["total"] == 1

    negado = client.put(
        f"/api/corporativo/ocorrencias/{occ_seman_id}/status",
        headers=h_limpurb,
        json={"status": "Resolvido"},
    )
    assert negado.status_code == 403

    # Apoio comunitário (idempotente)
    ap1 = client.post(f"/api/cidadao/ocorrencias/{occ_seman_id}/apoiar", headers=h_cid_b)
    assert ap1.status_code == 200
    assert ap1.get_json()["total_apoios"] == 1
    assert ap1.get_json()["ja_apoiava"] is False

    ap2 = client.post(f"/api/cidadao/ocorrencias/{occ_seman_id}/apoiar", headers=h_cid_b)
    assert ap2.get_json()["total_apoios"] == 1
    assert ap2.get_json()["ja_apoiava"] is True

    # Upload de foto: rejeita não-imagem; aceita JPEG com EXIF e remove EXIF no disco
    invalido = client.post(
        f"/api/cidadao/ocorrencias/{occ_seman_id}/foto",
        headers=h_cid_a,
        data={"foto": (io.BytesIO(b"nao-eh-imagem"), "fake.jpg")},
        content_type="multipart/form-data",
    )
    assert invalido.status_code == 400

    img = Image.new("RGB", (64, 64), color=(0, 74, 173))
    exif = img.getexif()
    exif[0x010F] = "CameraSecreta"
    buf = io.BytesIO()
    img.save(buf, format="JPEG", exif=exif)
    img_bytes = buf.getvalue()

    ok_upload = client.post(
        f"/api/cidadao/ocorrencias/{occ_seman_id}/foto",
        headers=h_cid_a,
        data={"foto": (io.BytesIO(img_bytes), "buraco.jpg")},
        content_type="multipart/form-data",
    )
    assert ok_upload.status_code == 201
    nome_foto = ok_upload.get_json()["foto"]

    foto_salva = Path(app.config["UPLOAD_FOLDER"]) / nome_foto
    assert foto_salva.exists()
    with Image.open(foto_salva) as img_salva:
        assert len(img_salva.getexif()) == 0

    # Outro cidadão não pode anexar foto na ocorrência de A (403)
    forbidden_up = client.post(
        f"/api/cidadao/ocorrencias/{occ_seman_id}/foto",
        headers=h_cid_b,
        data={"foto": (io.BytesIO(img_bytes), "outro.jpg")},
        content_type="multipart/form-data",
    )
    assert forbidden_up.status_code == 403


# --- P2.3: Pipeline Analítico Medalhão (Bronze -> Silver -> Gold) com DuckDB + Parquet ---

@patch("app.services.ocorrencia_svc.enviar_email_confirmacao", return_value=True)
def test_pipeline_medalhao_bronze_silver_gold_sem_pii(_mock_mail, app, client, tmp_path):
    h_cid = _auth_cidadao(client)
    h_admin = _auth_corp(client, "admin@salvador.ba.gov.br")

    r = client.post(
        "/api/cidadao/registrar",
        headers=h_cid,
        json={"tipo": "Buraco na via", "descricao": "Buraco no Centro", "latitude": -12.974, "longitude": -38.510},
    )
    occ_id = r.get_json()["id"]
    client.put(
        f"/api/corporativo/ocorrencias/{occ_id}/status",
        headers=h_admin,
        json={"status": "Resolvido", "observacao": "Asfalto recomposto"},
    )

    lakehouse_dir = tmp_path / "lakehouse"
    db_url = app.config["SQLALCHEMY_DATABASE_URI"]
    res = executar_pipeline_medalhao(db_url, lakehouse_dir, incremental=True)

    assert res["bronze"]["ocorrencias_extraidas"] == 1
    assert res["silver"]["aprovado_lgpd_e_qualidade"] is True
    assert res["silver"]["colunas_pii_detectadas"] == []
    assert res["gold"]["grupos_territoriais"] == 1
    assert res["gold"]["grupos_qualidade_ia"] == 1

    # Confirma tabelas Gold em Parquet via DuckDB e exportação CSV
    con = duckdb.connect(":memory:")
    terr = con.execute(
        f"SELECT prefeitura_bairro, total_ocorrencias, resolvidos FROM read_parquet('{(lakehouse_dir / 'gold' / 'agg_indicadores_territoriais.parquet').as_posix()}')"
    ).fetchall()
    con.close()
    assert terr == [("I - Centro / Brotas", 1, 1)]

    # Execução incremental sem novas alterações extrai 0 novas linhas e mantém Silver intacta
    res2 = executar_pipeline_medalhao(db_url, lakehouse_dir, incremental=True)
    assert res2["bronze"]["ocorrencias_extraidas"] == 0
    assert res2["silver"]["total_registros_silver"] == 1

    csvs = exportar_gold_para_csv(lakehouse_dir, lakehouse_dir / "exports")
    assert len(csvs) == 4
    with app.app_context():
        assert Ocorrencia.query.count() == 1
    assert json.loads((lakehouse_dir / "silver" / "quality_report.json").read_text(encoding="utf-8"))["aprovado_lgpd_e_qualidade"] is True
