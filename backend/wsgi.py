"""Entrypoint WSGI para execução em produção/homologação com Gunicorn."""
from app import create_app
from app.models import (  # noqa: F401
    CategoriaOcorrencia,
    HistoricoStatus,
    Ocorrencia,
    Secretaria,
    TokenAcesso,
    Usuario,
)

app = create_app()
