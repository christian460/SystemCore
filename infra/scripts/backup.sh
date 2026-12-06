#!/bin/sh
# Script básico de respaldo para SystemCore (PostgreSQL + volumen media).
# Uso: ./infra/scripts/backup.sh [.env.docker]
set -eu

ENV_FILE="${1:-.env.docker}"
if [ -f "$ENV_FILE" ]; then
  # shellcheck disable=SC1090
  . "./$ENV_FILE"
fi

BACKUP_ROOT="${BACKUP_ROOT:-./backups}"
RETENTION_DAYS="${RETENTION_DAYS:-7}"
TIMESTAMP="$(date +%Y%m%d_%H%M%S)"
TARGET_DIR="${BACKUP_ROOT}/${TIMESTAMP}"

mkdir -p "$TARGET_DIR"

echo "[1/2] Respaldando base de datos SystemCore..."
docker compose --env-file "$ENV_FILE" exec -T postgres \
  pg_dump -U "${POSTGRES_SUPERUSER}" -Fc "${SYSTEMCORE_DB_NAME}" > "${TARGET_DIR}/systemcore.dump"

echo "[2/2] Respaldando archivos media de Django..."
docker compose --env-file "$ENV_FILE" exec -T backend \
  tar -czf - -C /app/media . > "${TARGET_DIR}/django_media.tar.gz"

echo "Limpiando respaldos mayores a ${RETENTION_DAYS} días..."
find "$BACKUP_ROOT" -mindepth 1 -maxdepth 1 -type d -mtime "+${RETENTION_DAYS}" -exec rm -rf {} +

echo "Respaldo completado en: ${TARGET_DIR}"
