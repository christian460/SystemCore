from django.apps import AppConfig


class AccountsConfig(AppConfig):
    name = 'apps.accounts'
    label = 'Core'  # Mantiene compatibilidad no destructiva con AUTH_USER_MODEL='Core.Usuario' y migraciones existentes
    default_auto_field = 'django.db.models.BigAutoField'
    verbose_name = 'Cuentas y Autenticación'

