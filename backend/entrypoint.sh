#!/bin/sh
set -e

echo "Aplicando migrações Alembic..."
flask --app wsgi:app db upgrade

echo "Sincronizando catálogos, territórios e município (idempotente)..."
flask --app wsgi:app seed-catalogos
flask --app wsgi:app seed-territorios
flask --app wsgi:app seed-municipio

echo "Iniciando Gunicorn..."
exec gunicorn \
    --bind 0.0.0.0:5000 \
    --workers "${GUNICORN_WORKERS:-2}" \
    --threads "${GUNICORN_THREADS:-4}" \
    --timeout "${GUNICORN_TIMEOUT:-60}" \
    --access-logfile - \
    --error-logfile - \
    wsgi:app
