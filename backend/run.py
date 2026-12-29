import logging
import os

from app import create_app
from app.models import (  # noqa: F401
    CategoriaOcorrencia,
    HistoricoStatus,
    Ocorrencia,
    Secretaria,
    TokenAcesso,
    Usuario,
)

logger = logging.getLogger(__name__)
app = create_app()


if __name__ == "__main__":
    logger.info(
        "Iniciando servidor de desenvolvimento Flask. "
        "Para aplicar migrações use 'flask --app wsgi:app db upgrade', "
        "'flask --app wsgi:app seed-catalogos' e 'flask --app wsgi:app create-admin'."
    )
    modo_debug = os.getenv("FLASK_DEBUG", "0") == "1"
    host = os.getenv("FLASK_HOST", "127.0.0.1")
    port = int(os.getenv("FLASK_PORT", "5000"))
    app.run(debug=modo_debug, host=host, port=port)
