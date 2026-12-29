from datetime import datetime, timedelta, timezone
import logging
import secrets
from flask import Blueprint, current_app, jsonify, request
from flask_jwt_extended import get_jwt, get_jwt_identity, jwt_required
from werkzeug.security import check_password_hash, generate_password_hash

from app.models import TokenAcesso, Usuario, db
from app.schemas import PERFIS_CORPORATIVOS
from app.security import (
    issue_access_token,
    limpar_cpf,
    limiter,
    mascarar_cpf,
    validar_cpf,
    validar_email,
)
from app.services.email_svc import enviar_email_otp
from app.services.oidc_svc import construir_url_autorizacao_oidc, obter_config_oidc

logger = logging.getLogger(__name__)
auth_bp = Blueprint('auth', __name__)

MAX_TENTATIVAS_OTP = 5
MIN_TAMANHO_SENHA_DEMO = 6


def _serializar_usuario(usuario: Usuario, autenticado_via: str | None = None) -> dict:
    payload = {
        "id": usuario.id,
        "nome": usuario.nome_completo,
        "email": usuario.email,
        "perfil": usuario.tipo_perfil,
    }
    cpf_mascarado = mascarar_cpf(usuario.cpf)
    if cpf_mascarado:
        payload["cpf_mascarado"] = cpf_mascarado
    if autenticado_via:
        payload["autenticado_via"] = autenticado_via
    return payload


@auth_bp.route('/solicitar-token', methods=['POST'])
@limiter.limit("5 per 10 minutes")
def solicitar_token():
    dados = request.get_json(silent=True)
    if not isinstance(dados, dict):
        return jsonify({"erro": "Payload JSON inválido ou ausente."}), 400

    email = str(dados.get('email') or '').strip().lower()
    if not validar_email(email):
        return jsonify({"erro": "Informe um e-mail válido."}), 400

    usuario = Usuario.query.filter_by(email=email).first()
    if not usuario:
        usuario = Usuario(
            nome_completo="Cidadão",
            email=email,
            cpf=None,
            tipo_perfil="cidadao",
        )
        db.session.add(usuario)

    # Invalida códigos anteriores do mesmo e-mail
    TokenAcesso.query.filter_by(email=email).delete()

    # Gera código OTP criptograficamente seguro (CSPRNG) e armazena apenas o hash
    codigo_gerado = f"{secrets.randbelow(900000) + 100000}"
    expiracao = datetime.now(timezone.utc) + timedelta(minutes=10)

    novo_token = TokenAcesso(
        email=email,
        codigo=generate_password_hash(codigo_gerado),
        tentativas=0,
        data_expiracao=expiracao,
    )
    db.session.add(novo_token)
    db.session.commit()

    is_dev = current_app.config.get("APP_ENV") == "development"
    enviar_email_otp(destinatario=email, codigo=codigo_gerado, modo_dev=is_dev)

    return jsonify({"mensagem": "Se o e-mail for válido, um código de acesso foi enviado."}), 200


@auth_bp.route('/validar-token', methods=['POST'])
@limiter.limit("10 per 10 minutes")
def validar_token():
    dados = request.get_json(silent=True)
    if not isinstance(dados, dict):
        return jsonify({"erro": "Payload JSON inválido ou ausente."}), 400

    email = str(dados.get('email') or '').strip().lower()
    codigo = str(dados.get('codigo') or '').strip()

    if not validar_email(email) or not (codigo.isdigit() and len(codigo) == 6):
        return jsonify({"erro": "E-mail e código de 6 dígitos são obrigatórios."}), 400

    token_salvo = (
        TokenAcesso.query.filter_by(email=email)
        .order_by(TokenAcesso.id.desc())
        .first()
    )

    if not token_salvo:
        return jsonify({"erro": "Código inválido ou expirado."}), 401

    agora = datetime.now(timezone.utc)
    expiracao_token = token_salvo.data_expiracao
    if expiracao_token.tzinfo is None:
        expiracao_token = expiracao_token.replace(tzinfo=timezone.utc)

    if agora > expiracao_token:
        db.session.delete(token_salvo)
        db.session.commit()
        return jsonify({"erro": "O código expirou. Solicite um novo."}), 401

    if token_salvo.tentativas >= MAX_TENTATIVAS_OTP:
        db.session.delete(token_salvo)
        db.session.commit()
        return jsonify({"erro": "Limite de tentativas excedido. Solicite um novo código."}), 429

    if not check_password_hash(token_salvo.codigo, codigo):
        token_salvo.tentativas += 1
        if token_salvo.tentativas >= MAX_TENTATIVAS_OTP:
            db.session.delete(token_salvo)
        db.session.commit()
        return jsonify({"erro": "Código inválido."}), 401

    usuario = Usuario.query.filter_by(email=email).first()
    if not usuario:
        db.session.delete(token_salvo)
        db.session.commit()
        return jsonify({"erro": "Usuário não encontrado."}), 401

    # Consome o token após validação bem-sucedida
    db.session.delete(token_salvo)
    db.session.commit()

    access_token = issue_access_token(usuario, autenticado_via="otp_email")

    return jsonify({
        "mensagem": "Login realizado com sucesso!",
        "access_token": access_token,
        "usuario": _serializar_usuario(usuario, autenticado_via="otp_email"),
    }), 200


@auth_bp.route('/login-corporativo', methods=['POST'])
@limiter.limit("10 per 10 minutes")
def login_corporativo():
    dados = request.get_json(silent=True)
    if not isinstance(dados, dict):
        return jsonify({"erro": "Payload JSON inválido ou ausente."}), 400

    email = str(dados.get('email') or '').strip().lower()
    senha = str(dados.get('senha') or '')

    if not validar_email(email) or not senha:
        return jsonify({"erro": "E-mail válido e senha são obrigatórios."}), 400

    usuario = Usuario.query.filter_by(email=email).first()

    if not usuario or not usuario.senha_hash or not check_password_hash(usuario.senha_hash, senha):
        return jsonify({"erro": "Credenciais inválidas. Verifique seu e-mail e senha."}), 401

    if usuario.tipo_perfil not in PERFIS_CORPORATIVOS:
        return jsonify({"erro": "Acesso negado. Este usuário não possui perfil corporativo."}), 403

    access_token = issue_access_token(usuario, autenticado_via="corporativo")

    return jsonify({
        "mensagem": "Login corporativo realizado com sucesso!",
        "access_token": access_token,
        "usuario": _serializar_usuario(usuario, autenticado_via="corporativo"),
    }), 200


@auth_bp.route('/login-govbr', methods=['POST'])
@limiter.limit("10 per 10 minutes")
def login_govbr():
    if not current_app.config.get("DEMO_GOVBR_ENABLED", False):
        return jsonify({
            "erro": "Simulação local gov.br desabilitada neste ambiente. Utilize OIDC oficial."
        }), 403

    dados = request.get_json(silent=True)
    if not isinstance(dados, dict):
        return jsonify({"erro": "Payload JSON inválido ou ausente."}), 400

    cpf_limpo = limpar_cpf(dados.get('cpf'))
    senha = str(dados.get('senha') or '')
    nome_informado = str(dados.get('nome') or '').strip()[:150]

    if not validar_cpf(cpf_limpo):
        return jsonify({"erro": "CPF inválido. Verifique os 11 dígitos informados."}), 400

    if len(senha) < MIN_TAMANHO_SENHA_DEMO:
        return jsonify({
            "erro": f"A senha de demonstração deve ter pelo menos {MIN_TAMANHO_SENHA_DEMO} caracteres."
        }), 400

    email_govbr = f"{cpf_limpo}@cidadao.demo.local"
    usuario = Usuario.query.filter_by(cpf=cpf_limpo).first()
    if not usuario:
        usuario = Usuario.query.filter_by(email=email_govbr).first()

    if usuario:
        # Correção SEC-02: valida obrigatoriamente o hash da senha para CPFs já cadastrados
        if not usuario.senha_hash or not check_password_hash(usuario.senha_hash, senha):
            return jsonify({"erro": "Credenciais inválidas para este CPF."}), 401
        if usuario.tipo_perfil != 'cidadao':
            return jsonify({"erro": "Use o acesso corporativo para esta conta."}), 403
    else:
        nome_final = nome_informado if nome_informado else f"Cidadão ({mascarar_cpf(cpf_limpo)})"
        usuario = Usuario(
            cpf=cpf_limpo,
            nome_completo=nome_final,
            email=email_govbr,
            senha_hash=generate_password_hash(senha),
            tipo_perfil='cidadao',
        )
        db.session.add(usuario)
        db.session.commit()

    access_token = issue_access_token(usuario, autenticado_via="govbr_demo")

    return jsonify({
        "mensagem": "Autenticação de demonstração concluída com sucesso!",
        "modo_simulacao": True,
        "access_token": access_token,
        "usuario": _serializar_usuario(usuario, autenticado_via="govbr_demo"),
    }), 200


@auth_bp.route('/me', methods=['GET'])
@jwt_required()
def usuario_atual():
    usuario = db.session.get(Usuario, get_jwt_identity())
    if not usuario:
        return jsonify({"erro": "Sessão inválida."}), 401
    claims = get_jwt()
    return jsonify({
        "usuario": _serializar_usuario(usuario, autenticado_via=claims.get("autenticado_via")),
    }), 200


@auth_bp.route('/oidc/config', methods=['GET'])
def oidc_status():
    """Informa se a integração OIDC oficial (Keycloak / gov.br) está habilitada."""
    cfg = obter_config_oidc()
    return jsonify({
        "oidc_habilitado": cfg["habilitado"],
        "demo_govbr_habilitado": bool(current_app.config.get("DEMO_GOVBR_ENABLED", False)),
    }), 200


@auth_bp.route('/oidc/authorize', methods=['GET'])
def oidc_authorize():
    """Gera URL OAuth2/OIDC com PKCE para redirecionamento ao provedor oficial."""
    try:
        dados_fluxo = construir_url_autorizacao_oidc()
    except RuntimeError as exc:
        return jsonify({"erro": str(exc)}), 501
    return jsonify({
        "authorization_url": dados_fluxo["authorization_url"],
        "state": dados_fluxo["state"],
    }), 200
