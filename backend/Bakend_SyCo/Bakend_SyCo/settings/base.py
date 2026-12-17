from pathlib import Path
from datetime import timedelta
from urllib.parse import parse_qs, unquote, urlparse
from decouple import Csv, config

# BASE_DIR apunta a backend/Bakend_SyCo/
BASE_DIR = Path(__file__).resolve().parent.parent.parent

SECRET_KEY = config('SECRET_KEY', default='django-insecure-local-dev-only')
DEBUG = config('DEBUG', default=False, cast=bool)
ALLOWED_HOSTS = config('ALLOWED_HOSTS', default='localhost,127.0.0.1', cast=Csv())
_render_hostname = config('RENDER_EXTERNAL_HOSTNAME', default='').strip()
if _render_hostname and _render_hostname not in ALLOWED_HOSTS:
    ALLOWED_HOSTS.append(_render_hostname)

# Seguridad base
X_FRAME_OPTIONS = 'DENY'
SECURE_CONTENT_TYPE_NOSNIFF = True

INSTALLED_APPS = [
    'django.contrib.admin',
    'django.contrib.auth',
    'django.contrib.contenttypes',
    'django.contrib.sessions',
    'django.contrib.messages',
    'django.contrib.staticfiles',
    'rest_framework',
    'corsheaders',
    'rest_framework_simplejwt.token_blacklist',
    # Módulos del monolito modular
    'apps.common',
    'apps.accounts.apps.AccountsConfig',
    'apps.audit.apps.AuditConfig',
    'apps.employees.apps.EmployeesConfig',
    'apps.catalog.apps.CatalogConfig',
    'apps.clients.apps.ClientsConfig',
    'apps.sectors.apps.SectorsConfig',
    'apps.integrations.apps.IntegrationsConfig',
    'apps.inquiries.apps.InquiriesConfig',
    'apps.systems.apps.SystemsConfig',
    'apps.analytics.apps.AnalyticsConfig',
]

MIDDLEWARE = [
    'corsheaders.middleware.CorsMiddleware',
    'django.middleware.security.SecurityMiddleware',
    'whitenoise.middleware.WhiteNoiseMiddleware',
    'django.contrib.sessions.middleware.SessionMiddleware',
    'django.middleware.common.CommonMiddleware',
    'django.middleware.csrf.CsrfViewMiddleware',
    'django.contrib.auth.middleware.AuthenticationMiddleware',
    'django.contrib.messages.middleware.MessageMiddleware',
    'django.middleware.clickjacking.XFrameOptionsMiddleware',
]

CORS_ALLOWED_ORIGINS = config(
    'CORS_ALLOWED_ORIGINS',
    default='http://localhost:3000',
    cast=Csv(),
)
CSRF_TRUSTED_ORIGINS = config(
    'CSRF_TRUSTED_ORIGINS',
    default='http://localhost:3000',
    cast=Csv(),
)

REST_FRAMEWORK = {
    'DEFAULT_PERMISSION_CLASSES': [
        'rest_framework.permissions.IsAuthenticated',
    ],
    'DEFAULT_AUTHENTICATION_CLASSES': [
        'rest_framework_simplejwt.authentication.JWTAuthentication',
        'rest_framework.authentication.SessionAuthentication',
    ],
    'DEFAULT_PAGINATION_CLASS': 'apps.common.pagination.StandardResultsSetPagination',
    'PAGE_SIZE': 20,
    'DEFAULT_THROTTLE_CLASSES': [
        'rest_framework.throttling.AnonRateThrottle',
        'rest_framework.throttling.UserRateThrottle',
    ],
    'DEFAULT_THROTTLE_RATES': {
        'anon': config('THROTTLE_ANON_RATE', default='20/minute'),
        'user': config('THROTTLE_USER_RATE', default='60/minute'),
        'login': config('THROTTLE_LOGIN_RATE', default='10/minute'),
        'password_reset': config('THROTTLE_PASSWORD_RESET_RATE', default='5/minute'),
    },
}

SIMPLE_JWT = {
    'ACCESS_TOKEN_LIFETIME': timedelta(minutes=config('JWT_ACCESS_MINUTES', default=30, cast=int)),
    'REFRESH_TOKEN_LIFETIME': timedelta(days=config('JWT_REFRESH_DAYS', default=7, cast=int)),
    'ROTATE_REFRESH_TOKENS': True,
    'BLACKLIST_AFTER_ROTATION': True,
    'AUTH_HEADER_TYPES': ('Bearer',),
    'AUTH_TOKEN_CLASSES': ('rest_framework_simplejwt.tokens.AccessToken',),
}

ROOT_URLCONF = 'Bakend_SyCo.urls'

TEMPLATES = [
    {
        'BACKEND': 'django.template.backends.django.DjangoTemplates',
        'DIRS': [],
        'APP_DIRS': True,
        'OPTIONS': {
            'context_processors': [
                'django.template.context_processors.request',
                'django.contrib.auth.context_processors.auth',
                'django.contrib.messages.context_processors.messages',
            ],
        },
    },
]

WSGI_APPLICATION = 'Bakend_SyCo.wsgi.application'
ASGI_APPLICATION = 'Bakend_SyCo.asgi.application'

_database_url = config('DATABASE_URL', default='').strip()
if _database_url:
    _parsed_db = urlparse(_database_url)
    _scheme = _parsed_db.scheme.lower()
    if _scheme in ('postgres', 'postgresql'):
        _query = parse_qs(_parsed_db.query)
        _options = {}
        if 'sslmode' in _query and _query['sslmode']:
            _options['sslmode'] = _query['sslmode'][0]
        DATABASES = {
            'default': {
                'ENGINE': 'django.db.backends.postgresql',
                'NAME': unquote(_parsed_db.path.lstrip('/')),
                'USER': unquote(_parsed_db.username or ''),
                'PASSWORD': unquote(_parsed_db.password or ''),
                'HOST': _parsed_db.hostname or 'localhost',
                'PORT': str(_parsed_db.port or 5432),
                'CONN_MAX_AGE': config('DB_CONN_MAX_AGE', default=60, cast=int),
                'CONN_HEALTH_CHECKS': True,
                **({'OPTIONS': _options} if _options else {}),
            }
        }
    else:
        raise ValueError(f'Esquema DATABASE_URL no soportado: {_scheme}')
else:
    _db_engine = config('DB_ENGINE', default='django.db.backends.sqlite3')
    _db_name = config('DB_NAME', default=str(BASE_DIR / 'db.sqlite3'))
    if _db_engine == 'django.db.backends.sqlite3' and _db_name != ':memory:' and not Path(_db_name).is_absolute():
        _db_name = str(BASE_DIR / _db_name)

    DATABASES = {
        'default': {
            'ENGINE': _db_engine,
            'NAME': _db_name,
            'USER': config('DB_USER', default=''),
            'PASSWORD': config('DB_PASSWORD', default=''),
            'HOST': config('DB_HOST', default=''),
            'PORT': config('DB_PORT', default=''),
            'CONN_MAX_AGE': config('DB_CONN_MAX_AGE', default=0, cast=int),
        }
    }

AUTH_PASSWORD_VALIDATORS = [
    {'NAME': 'django.contrib.auth.password_validation.UserAttributeSimilarityValidator'},
    {'NAME': 'django.contrib.auth.password_validation.MinimumLengthValidator'},
    {'NAME': 'django.contrib.auth.password_validation.CommonPasswordValidator'},
    {'NAME': 'django.contrib.auth.password_validation.NumericPasswordValidator'},
]

LANGUAGE_CODE = config('LANGUAGE_CODE', default='es-pe')
TIME_ZONE = config('TIME_ZONE', default='America/Lima')
USE_I18N = True
USE_TZ = True

STATIC_URL = '/static/'
STATIC_ROOT = BASE_DIR / 'staticfiles'

STORAGES = {
    'default': {
        'BACKEND': 'django.core.files.storage.FileSystemStorage',
    },
    'staticfiles': {
        'BACKEND': 'whitenoise.storage.CompressedManifestStaticFilesStorage',
    },
}

MEDIA_URL = 'media/'
MEDIA_ROOT = BASE_DIR / 'media'

AUTH_USER_MODEL = 'Core.Usuario'
DEFAULT_AUTO_FIELD = 'django.db.models.BigAutoField'

# Correo y restablecimiento seguro de contraseñas (ISO/IEC 27002)
EMAIL_BACKEND = config('EMAIL_BACKEND', default='django.core.mail.backends.console.EmailBackend')
EMAIL_HOST = config('EMAIL_HOST', default='localhost')
EMAIL_PORT = config('EMAIL_PORT', default=25, cast=int)
EMAIL_USE_TLS = config('EMAIL_USE_TLS', default=False, cast=bool)
EMAIL_HOST_USER = config('EMAIL_HOST_USER', default='')
EMAIL_HOST_PASSWORD = config('EMAIL_HOST_PASSWORD', default='')
DEFAULT_FROM_EMAIL = config('DEFAULT_FROM_EMAIL', default='no-reply@systemcore.pe')
FRONTEND_URL = config('FRONTEND_URL', default='http://localhost:3000').rstrip('/')
PASSWORD_RESET_TIMEOUT = config('PASSWORD_RESET_TIMEOUT', default=1800, cast=int)

LOGGING = {
    'version': 1,
    'disable_existing_loggers': False,
    'formatters': {
        'verbose': {
            'format': '{levelname} {asctime} {module} {process:d} {thread:d} {message}',
            'style': '{',
        },
    },
    'handlers': {
        'console': {
            'class': 'logging.StreamHandler',
            'formatter': 'verbose',
        },
    },
    'root': {
        'handlers': ['console'],
        'level': config('LOG_LEVEL', default='INFO'),
    },
    'loggers': {
        'django': {
            'handlers': ['console'],
            'level': config('LOG_LEVEL', default='INFO'),
            'propagate': False,
        },
    },
}

