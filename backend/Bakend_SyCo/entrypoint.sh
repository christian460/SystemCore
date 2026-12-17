#!/bin/sh
set -e

echo "Aplicando migraciones de base de datos..."
python manage.py migrate --noinput

echo "Iniciando servidor Gunicorn en puerto ${PORT:-8000}..."
exec gunicorn Bakend_SyCo.wsgi:application \
  --bind "0.0.0.0:${PORT:-8000}" \
  --workers "${GUNICORN_WORKERS:-2}" \
  --timeout "${GUNICORN_TIMEOUT:-60}" \
  --access-logfile - \
  --error-logfile -
