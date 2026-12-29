"""Adaptador OAuth 2.0 / OpenID Connect (OIDC) com PKCE para Keycloak (homologação) e gov.br (produção)."""
import base64
import hashlib
import os
import secrets
from urllib.parse import urlencode


def obter_config_oidc() -> dict:
    issuer = os.getenv("OIDC_ISSUER_URL", "").strip().rstrip("/")
    client_id = os.getenv("OIDC_CLIENT_ID", "").strip()
    redirect_uri = os.getenv("OIDC_REDIRECT_URI", "").strip()
    scopes = os.getenv("OIDC_SCOPES", "openid profile email").strip()
    habilitado = bool(issuer and client_id and redirect_uri)
    return {
        "habilitado": habilitado,
        "issuer": issuer or None,
        "client_id": client_id or None,
        "redirect_uri": redirect_uri or None,
        "scopes": scopes,
    }


def gerar_par_pkce() -> tuple[str, str]:
    """Gera code_verifier e code_challenge S256 (RFC 7636)."""
    verifier = secrets.token_urlsafe(48)
    digest = hashlib.sha256(verifier.encode("ascii")).digest()
    challenge = base64.urlsafe_b64encode(digest).rstrip(b"=").decode("ascii")
    return verifier, challenge


def construir_url_autorizacao_oidc(state: str | None = None) -> dict:
    cfg = obter_config_oidc()
    if not cfg["habilitado"]:
        raise RuntimeError(
            "OIDC não configurado neste ambiente. Defina OIDC_ISSUER_URL, "
            "OIDC_CLIENT_ID e OIDC_REDIRECT_URI (Keycloak ou gov.br)."
        )

    state_val = state or secrets.token_urlsafe(24)
    nonce_val = secrets.token_urlsafe(24)
    verifier, challenge = gerar_par_pkce()

    params = {
        "response_type": "code",
        "client_id": cfg["client_id"],
        "redirect_uri": cfg["redirect_uri"],
        "scope": cfg["scopes"],
        "state": state_val,
        "nonce": nonce_val,
        "code_challenge": challenge,
        "code_challenge_method": "S256",
    }
    auth_endpoint = f"{cfg['issuer']}/authorize"
    return {
        "authorization_url": f"{auth_endpoint}?{urlencode(params)}",
        "state": state_val,
        "nonce": nonce_val,
        "code_verifier": verifier,
    }
