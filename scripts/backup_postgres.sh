#!/usr/bin/env bash
# Backup lógico automatizado do PostgreSQL/PostGIS (RepareAqui)
# Uso: ./scripts/backup_postgres.sh [diretorio_destino] [dias_retencao]
set -euo pipefail

DEST_DIR="${1:-./backups}"
RETENTION_DAYS="${2:-7}"
CONTAINER_NAME="${POSTGRES_CONTAINER:-repareaqui_db}"
DB_USER="${POSTGRES_USER:?Defina POSTGRES_USER}"
DB_NAME="${POSTGRES_DB:-repareaqui}"
TIMESTAMP="$(date -u +%Y%m%dT%H%M%SZ)"
BACKUP_FILE="${DEST_DIR}/${DB_NAME}_${TIMESTAMP}.dump"

mkdir -p "${DEST_DIR}"

echo "[BACKUP] Iniciando dump de '${DB_NAME}' do container '${CONTAINER_NAME}'..."
docker exec -t "${CONTAINER_NAME}" pg_dump -U "${DB_USER}" -d "${DB_NAME}" -Fc --no-owner > "${BACKUP_FILE}"

if [ ! -s "${BACKUP_FILE}" ]; then
  echo "[ERRO] Arquivo de backup vazio: ${BACKUP_FILE}" >&2
  rm -f "${BACKUP_FILE}"
  exit 1
fi

echo "[BACKUP] Gerado com sucesso: ${BACKUP_FILE} ($(du -h "${BACKUP_FILE}" | cut -f1))"

# Retenção local
find "${DEST_DIR}" -type f -name "${DB_NAME}_*.dump" -mtime "+${RETENTION_DAYS}" -delete
echo "[BACKUP] Limpeza de arquivos com mais de ${RETENTION_DAYS} dias concluída."
