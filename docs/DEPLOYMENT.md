# Guía de Despliegue e Infraestructura — SystemCore

## 1. Requisitos Pendientes del Proveedor Cloud
La configuración actual es completamente parametrizable y **no asume** especificaciones fijas de CPU, RAM, disco ni proveedor:
- **Recursos**: Dimensionar CPU, RAM y disco según el tráfico esperado para PostgreSQL, Gunicorn (Django), Next.js (Node) y Nginx.
- **Dominios DNS**: Apuntar los registros A/CNAME hacia el servidor para `PUBLIC_DOMAIN`, `APP_DOMAIN` y `API_DOMAIN`.
- **TLS / HTTPS**: Terminar SSL/TLS en Nginx (por ejemplo con Certbot/Let's Encrypt en el host o certificado montado) o en el balanceador del proveedor cloud antes de activar `DJANGO_SECURE_SSL_REDIRECT=true`, `DJANGO_SESSION_COOKIE_SECURE=true` y `DJANGO_CSRF_COOKIE_SECURE=true`.

## 2. Pasos de Arranque con Docker Compose
1. Copiar `.env.docker.example` a `.env.docker` y completar contraseñas fuertes, `DJANGO_SECRET_KEY` y dominios reales.
2. Validar la configuración:
   ```bash
   docker compose --env-file .env.docker config
   ```
3. Construir y levantar los servicios:
   ```bash
   docker compose --env-file .env.docker up -d --build
   ```
4. Ejecutar migraciones iniciales y recolección de estáticos en Django:
   ```bash
   docker compose --env-file .env.docker exec backend python manage.py migrate
   docker compose --env-file .env.docker exec backend python manage.py collectstatic --noinput
   ```

## 3. Política Básica de Copias de Seguridad
- Ejecutar periódicamente `./infra/scripts/backup.sh .env.docker` mediante `cron` del sistema anfitrión.
- Exporta el volcado de `systemcore_db` (`systemcore.dump`) y el archivo comprimido de `django_media` (`django_media.tar.gz`).
- Se recomienda sincronizar la carpeta `backups/` hacia almacenamiento externo/objeto fuera del servidor cloud.
