from functools import wraps
import re
from flask import jsonify
from flask_jwt_extended import JWTManager, create_access_token, get_jwt, jwt_required
from flask_limiter import Limiter
from flask_limiter.util import get_remote_address

jwt = JWTManager()
limiter = Limiter(
    key_func=get_remote_address,
    storage_uri="memory://",
    default_limits=[],
)

EMAIL_REGEX = re.compile(
    r"^[A-Za-z0-9.!#$%&'*+/=?^_`{|}~-]+@[A-Za-z0-9-]+(?:\.[A-Za-z0-9-]+)+$"
)


def validar_email(email: str) -> bool:
    if not isinstance(email, str):
        return False
    limpo = email.strip()
    return 0 < len(limpo) <= 150 and bool(EMAIL_REGEX.match(limpo))


def limpar_cpf(cpf: str) -> str:
    return re.sub(r"\D", "", str(cpf or ""))


def validar_cpf(cpf: str) -> bool:
    """Valida formato e dígitos verificadores oficiais de um CPF brasileiro."""
    digitos = limpar_cpf(cpf)
    if len(digitos) != 11 or len(set(digitos)) == 1:
        return False

    soma1 = sum(int(digitos[i]) * (10 - i) for i in range(9))
    dv1 = (soma1 * 10) % 11
    dv1 = 0 if dv1 == 10 else dv1

    soma2 = sum(int(digitos[i]) * (11 - i) for i in range(10))
    dv2 = (soma2 * 10) % 11
    dv2 = 0 if dv2 == 10 else dv2

    return digitos[9] == str(dv1) and digitos[10] == str(dv2)


def mascarar_cpf(cpf: str | None) -> str | None:
    if not cpf:
        return None
    digitos = limpar_cpf(cpf)
    if len(digitos) != 11:
        return None
    return f"***.{digitos[3:6]}.{digitos[6:9]}-**"


def issue_access_token(usuario, autenticado_via: str | None = None) -> str:
    claims = {"perfil": usuario.tipo_perfil}
    if autenticado_via:
        claims["autenticado_via"] = autenticado_via
    return create_access_token(identity=str(usuario.id), additional_claims=claims)


def require_roles(*roles: str):
    """Exige JWT válido e verifica se o perfil na claim pertence aos perfis autorizados."""

    def decorator(fn):
        @wraps(fn)
        @jwt_required()
        def wrapper(*args, **kwargs):
            claims = get_jwt()
            if claims.get("perfil") not in roles:
                return jsonify({"erro": "Acesso negado. Permissão insuficiente."}), 403
            return fn(*args, **kwargs)

        return wrapper

    return decorator


def register_jwt_handlers(jwt_manager: JWTManager) -> None:
    @jwt_manager.unauthorized_loader
    def _missing_token(_reason: str):
        return jsonify({"erro": "Autenticação obrigatória. Token ausente."}), 401

    @jwt_manager.invalid_token_loader
    def _invalid_token(_reason: str):
        return jsonify({"erro": "Token de autenticação inválido."}), 401

    @jwt_manager.expired_token_loader
    def _expired_token(_jwt_header, _jwt_payload):
        return jsonify({"erro": "Sessão expirada. Faça login novamente."}), 401

    @jwt_manager.revoked_token_loader
    def _revoked_token(_jwt_header, _jwt_payload):
        return jsonify({"erro": "Sessão revogada. Faça login novamente."}), 401
