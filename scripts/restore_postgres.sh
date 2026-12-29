#!/usr/bin/env bash
# Restauração controlada de backup lógico (.dump) em banco de destino
# Uso: ./scripts/restore_postgres.sh <arquivo.dump> [banco_destino]
set -euo pipefail

BACKUP_FILE="${1:?Informe o caminho do arquivo .dump}"
TARGET_DB="${2:-repareaqui_restore_test}"
CONTAINER_NAME="${POSTGRES_CONTAINER:-repareaqui_db}"
DB_USER="${POSTGRES_USER:?Defina POSTGRES_USER}"

if [ ! -f "${BACKUP_FILE}" ]; then
  echo "[ERRO] Arquivo não encontrado: ${BACKUP_FILE}" >&2
  exit 1
fi

echo "[RESTORE] Preparando banco de destino '${TARGET_DB}' no container '${CONTAINER_NAME}'..."
docker exec -i "${CONTAINER_NAME}" psql -U "${DB_USER}" -d postgres -c "DROP DATABASE IF EXISTS \"${TARGET_DB}\";"
docker exec -i "${CONTAINER_NAME}" psql -U "${DB_USER}" -d postgres -c "CREATE DATABASE \"${TARGET_DB}\";"

echo "[RESTORE] Restaurando '${BACKUP_FILE}' em '${TARGET_DB}'..."
cat "${BACKUP_FILE}" | docker exec -i "${CONTAINER_NAME}" pg_restore -U "${DB_USER}" -d "${TARGET_DB}" --no-owner --clean --if-exists

echo "[RESTORE] Verificando contagem de ocorrências restauradas..."
docker exec -i "${CONTAINER_NAME}" psql -U "${DB_USER}" -d "${TARGET_DB}" -c "SELECT COUNT(*) AS total_ocorrencias FROM ocorrencias;"
echo "[RESTORE] Concluído com sucesso."
