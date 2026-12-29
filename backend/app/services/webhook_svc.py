"""Dispatcher assinalado (HMAC-SHA256) para interoperabilidade com Central 156 e sistemas de OS."""
from datetime import datetime, timezone
import hashlib
import hmac
import json
import logging
import os

logger = logging.getLogger(__name__)


def assinar_payload_webhook(payload_bytes: bytes, secret: str) -> str:
    digest = hmac.new(secret.encode("utf-8"), payload_bytes, hashlib.sha256).hexdigest()
    return f"sha256={digest}"


def construir_envelope_evento(evento: str, dados: dict) -> tuple[bytes, dict[str, str]]:
    """Cria envelope JSON padrão (sem PII) e cabeçalhos assinados com HMAC-SHA256."""
    envelope = {
        "evento": evento,
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "versao": "1.0",
        "dados": dados,
    }
    corpo_bytes = json.dumps(envelope, ensure_ascii=False, sort_keys=True).encode("utf-8")
    secret = os.getenv("WEBHOOK_SIGNING_SECRET", "").strip()
    headers = {
        "Content-Type": "application/json; charset=utf-8",
        "X-RepareAqui-Event": evento,
    }
    if secret:
        headers["X-RepareAqui-Signature"] = assinar_payload_webhook(corpo_bytes, secret)
    return corpo_bytes, headers
