from django.core.exceptions import ImproperlyConfigured
from decouple import config
from .base import *  # noqa: F401, F403

DEBUG = False

SECRET_KEY = config('SECRET_KEY')
if not SECRET_KEY or SECRET_KEY.startswith('django-insecure-') or 'cambiar-por-' in SECRET_KEY:
    raise ImproperlyConfigured(
        'SECRET_KEY debe configurarse con un valor seguro en producción.'
    )

# Seguridad detrás de Render / Nginx / Proxy inverso HTTPS
SECURE_SSL_REDIRECT = config('SECURE_SSL_REDIRECT', default=True, cast=bool)
SECURE_REDIRECT_EXEMPT = [r'^api/health/$']
SECURE_PROXY_SSL_HEADER = ('HTTP_X_FORWARDED_PROTO', 'https')
SESSION_COOKIE_SECURE = config('SESSION_COOKIE_SECURE', default=True, cast=bool)
SESSION_COOKIE_HTTPONLY = True
SESSION_COOKIE_SAMESITE = 'Lax'
CSRF_COOKIE_SECURE = config('CSRF_COOKIE_SECURE', default=True, cast=bool)
CSRF_COOKIE_SAMESITE = 'Lax'
SECURE_HSTS_SECONDS = config('SECURE_HSTS_SECONDS', default=31536000, cast=int)
SECURE_HSTS_INCLUDE_SUBDOMAINS = config('SECURE_HSTS_INCLUDE_SUBDOMAINS', default=True, cast=bool)
SECURE_REFERRER_POLICY = 'strict-origin-when-cross-origin'

CORS_ALLOW_CREDENTIALS = config('CORS_ALLOW_CREDENTIALS', default=True, cast=bool)

# En producción se recomienda PostgreSQL con conexiones persistentes
DATABASES['default']['CONN_MAX_AGE'] = config('DB_CONN_MAX_AGE', default=60, cast=int)  # noqa: F405
DATABASES['default']['CONN_HEALTH_CHECKS'] = True  # noqa: F405
