from datetime import timedelta
import json
import os
from pathlib import Path
import uuid
import click
from dotenv import load_dotenv
from flask import Flask, g, jsonify, request
from flask_cors import CORS
from flask_migrate import Migrate
from flask_sqlalchemy import SQLAlchemy
from sqlalchemy import text
from werkzeug.security import generate_password_hash

from app.logging_cfg import configure_logging

load_dotenv()

db = SQLAlchemy()
migrate = Migrate()

PLACEHOLDER_PREFIX = "SUBSTITUA_POR_"


def _valor_config_valido(valor: str | None) -> bool:
    if not valor or not isinstance(valor, str):
        return False
    limpo = valor.strip()
    return bool(limpo) and not limpo.startswith(PLACEHOLDER_PREFIX)


def _registrar_error_handlers(app: Flask) -> None:
    @app.errorhandler(400)
    def _bad_request(_err):
        return jsonify({"erro": "Requisição inválida."}), 400

    @app.errorhandler(404)
    def _not_found(_err):
        return jsonify({"erro": "Recurso não encontrado."}), 404

    @app.errorhandler(405)
    def _method_not_allowed(_err):
        return jsonify({"erro": "Método HTTP não permitido."}), 405

    @app.errorhandler(422)
    def _unprocessable(_err):
        return jsonify({"erro": "Dados inválidos para processamento."}), 422

    @app.errorhandler(429)
    def _rate_limit_exceeded(_err):
        return jsonify({"erro": "Muitas tentativas. Aguarde antes de tentar novamente."}), 429

    @app.errorhandler(500)
    def _internal_error(err):
        app.logger.exception("Erro interno não tratado: %s", err)
        return jsonify({"erro": "Erro interno do servidor."}), 500


def _registrar_cli(app: Flask) -> None:
    @app.cli.command("create-admin")
    @click.option("--email", envvar="ADMIN_EMAIL", prompt="E-mail institucional do gestor")
    @click.option("--nome", envvar="ADMIN_NAME", default="Gestor Municipal", show_default=True)
    @click.option(
        "--senha",
        envvar="ADMIN_PASSWORD",
        prompt=True,
        hide_input=True,
        confirmation_prompt=True,
    )
    def create_admin_command(email: str, nome: str, senha: str) -> None:
        """Cria ou atualiza um usuário corporativo sem credenciais fixas no código."""
        from app.models import Usuario
        from app.security import validar_email

        email_norm = email.strip().lower()
        if not validar_email(email_norm):
            raise click.ClickException("E-mail institucional inválido.")
        if len(senha) < 8:
            raise click.ClickException("A senha deve ter no mínimo 8 caracteres.")

        usuario = Usuario.query.filter_by(email=email_norm).first()
        if usuario:
            usuario.nome_completo = nome.strip() or usuario.nome_completo
            usuario.senha_hash = generate_password_hash(senha)
            usuario.tipo_perfil = "corporativo"
            acao = "atualizado"
        else:
            usuario = Usuario(
                nome_completo=nome.strip() or "Gestor Municipal",
                email=email_norm,
                senha_hash=generate_password_hash(senha),
                tipo_perfil="corporativo",
            )
            db.session.add(usuario)
            acao = "criado"

        db.session.commit()
        click.echo(f"Usuário corporativo '{email_norm}' {acao} com sucesso.")

    @app.cli.command("seed-catalogos")
    def seed_catalogos_command() -> None:
        """Popula secretarias e categorias iniciais de forma idempotente."""
        from app.catalogs import seed_catalogos_iniciais

        resumo = seed_catalogos_iniciais()
        click.echo(
            f"Catálogos sincronizados: {resumo['secretarias_criadas']} secretarias e "
            f"{resumo['categorias_criadas']} categorias criadas."
        )

    @app.cli.command("seed-territorios")
    @click.option("--geojson", default=None, type=click.Path(exists=True, dir_okay=False, path_type=Path))
    def seed_territorios_command(geojson: Path | None) -> None:
        """Carrega município, 10 Prefeituras-Bairro e bairros de Salvador."""
        from app.services.geo_svc import seed_territorios_salvador

        resumo = seed_territorios_salvador(caminho_json=geojson)
        click.echo(
            f"Territórios sincronizados: {resumo['municipio']} município, "
            f"{resumo['prefeitura_bairro']} prefeituras-bairro e {resumo['bairro']} bairros."
        )

    @app.cli.command("seed-municipio")
    @click.option("--slug", default="salvador-ba", show_default=True)
    @click.option("--nome", default="Salvador", show_default=True)
    @click.option("--uf", default="BA", show_default=True)
    @click.option("--ibge", default="2927408", show_default=True)
    @click.option("--lat", default=-12.9777, type=float, show_default=True)
    @click.option("--lng", default=-38.5016, type=float, show_default=True)
    def seed_municipio_command(slug: str, nome: str, uf: str, ibge: str, lat: float, lng: float) -> None:
        """Configura de forma idempotente o município ativo (suporte multi-cidade)."""
        from app.models import MunicipioConfig

        mun = MunicipioConfig.query.filter_by(slug=slug).first()
        if not mun:
            canais_padrao = [
                {"nome": f"Central 156 ({nome})", "detalhe": "Atendimento 24h • Disque 156"},
                {"nome": "Ouvidoria Geral do Município", "detalhe": f"ouvidoria@{slug.split('-')[0]}.gov.br"},
                {"nome": "Unidades Regionais / Prefeitura-Bairro", "detalhe": "Atendimento presencial"},
            ]
            mun = MunicipioConfig(
                slug=slug,
                nome=nome,
                uf=uf.upper()[:2],
                codigo_ibge=ibge,
                subtitulo=f"Ouvindo Nosso Bairro • {nome}",
                centro_lat=lat,
                centro_lng=lng,
                zoom_inicial=13,
                canais_atendimento_json=json.dumps(canais_padrao, ensure_ascii=False),
                ativo=True,
            )
            db.session.add(mun)
            db.session.commit()
            click.echo(f"Município '{nome}-{uf.upper()}' ({slug}) criado com sucesso.")
        else:
            click.echo(f"Município '{slug}' já configurado.")

    @app.cli.command("export-data")
    @click.option("--formato", type=click.Choice(["csv", "geojson"]), default="geojson", show_default=True)
    @click.option("--saida", type=click.Path(dir_okay=False, path_type=Path), required=True)
    @click.option("--status", default=None, help="Filtrar por status específico.")
    def export_data_command(formato: str, saida: Path, status: str | None) -> None:
        """Exporta ocorrências anonimizadas diretamente do banco principal (CSV ou GeoJSON)."""
        from app.services.export_svc import gerar_csv_ocorrencias, gerar_geojson_ocorrencias

        saida.parent.mkdir(parents=True, exist_ok=True)
        if formato == "csv":
            saida.write_text(gerar_csv_ocorrencias(status=status), encoding="utf-8")
        else:
            saida.write_text(
                json.dumps(gerar_geojson_ocorrencias(status=status), ensure_ascii=False, indent=2),
                encoding="utf-8",
            )
        click.echo(f"Exportação ({formato}) concluída em: {saida}")


def create_app(test_config: dict | None = None) -> Flask:
    app = Flask(__name__)

    configure_logging(os.getenv("LOG_LEVEL", "INFO"))

    app_env = os.getenv("APP_ENV", "development").strip().lower()
    database_url = os.getenv("DATABASE_URL")
    secret_key = os.getenv("SECRET_KEY")
    jwt_secret_key = os.getenv("JWT_SECRET_KEY")
    jwt_expires_min = int(os.getenv("JWT_ACCESS_TOKEN_EXPIRES_MINUTES", "480"))

    demo_govbr_default = "false" if app_env == "production" else "true"
    demo_govbr_enabled = os.getenv("DEMO_GOVBR_ENABLED", demo_govbr_default).strip().lower() == "true"

    app.config.from_mapping(
        APP_ENV=app_env,
        SQLALCHEMY_DATABASE_URI=database_url,
        SQLALCHEMY_TRACK_MODIFICATIONS=False,
        SECRET_KEY=secret_key,
        JWT_SECRET_KEY=jwt_secret_key,
        JWT_ACCESS_TOKEN_EXPIRES=timedelta(minutes=jwt_expires_min),
        DEMO_GOVBR_ENABLED=demo_govbr_enabled,
        ENFORCE_SALVADOR_BOUNDS=os.getenv("ENFORCE_SALVADOR_BOUNDS", "true").strip().lower() == "true",
        UPLOAD_FOLDER=os.getenv("UPLOAD_FOLDER", str(Path(__file__).resolve().parents[1] / "uploads")),
        RATELIMIT_ENABLED=True,
    )

    if test_config:
        app.config.update(test_config)

    obrigatorias = ("SQLALCHEMY_DATABASE_URI", "SECRET_KEY", "JWT_SECRET_KEY")
    ausentes = [chave for chave in obrigatorias if not _valor_config_valido(app.config.get(chave))]
    if ausentes:
        raise RuntimeError(
            "Configuração obrigatória ausente ou com placeholder: "
            + ", ".join(ausentes)
            + ". Configure o arquivo .env a partir de backend/.env.example."
        )

    cors_raw = os.getenv("CORS_ORIGINS", "http://localhost:5173,http://127.0.0.1:5173")
    cors_origins = [o.strip() for o in cors_raw.split(",") if o.strip()]
    CORS(app, resources={r"/api/*": {"origins": cors_origins}})

    from app.security import jwt, limiter, register_jwt_handlers

    db.init_app(app)
    migrate.init_app(app, db)
    jwt.init_app(app)
    register_jwt_handlers(jwt)
    limiter.init_app(app)

    @app.before_request
    def _assign_request_id():
        g.request_id = request.headers.get("X-Request-ID") or str(uuid.uuid4())

    @app.after_request
    def _security_headers(response):
        response.headers.setdefault("X-Content-Type-Options", "nosniff")
        response.headers.setdefault("X-Frame-Options", "DENY")
        response.headers.setdefault("Referrer-Policy", "strict-origin-when-cross-origin")
        if hasattr(g, "request_id"):
            response.headers["X-Request-ID"] = g.request_id
        if request.path.startswith("/api/auth"):
            response.headers["Cache-Control"] = "no-store"
        return response

    @app.route("/api/health", methods=["GET"])
    @app.route("/api/health/live", methods=["GET"])
    def health_live():
        return jsonify({"status": "ok", "ambiente": app.config["APP_ENV"]}), 200

    @app.route("/api/health/ready", methods=["GET"])
    def health_ready():
        try:
            db.session.execute(text("SELECT 1"))
            return jsonify({"status": "ready", "database": "ok"}), 200
        except Exception:
            app.logger.exception("Falha na verificação de prontidão do banco de dados")
            return jsonify({"status": "unready", "database": "error"}), 503

    from app.routes.auth import auth_bp
    from app.routes.cidadao import cidadao_bp
    from app.routes.corporativo import corporativo_bp
    from app.routes.docs import docs_bp
    from app.routes.transparencia import transparencia_bp

    app.register_blueprint(cidadao_bp, url_prefix="/api/cidadao")
    app.register_blueprint(auth_bp, url_prefix="/api/auth")
    app.register_blueprint(corporativo_bp, url_prefix="/api/corporativo")
    app.register_blueprint(docs_bp, url_prefix="/api")
    app.register_blueprint(transparencia_bp, url_prefix="/api")

    _registrar_error_handlers(app)
    _registrar_cli(app)

    return app
