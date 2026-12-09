from django.contrib.auth.models import AbstractUser
from django.db import models


class Usuario(AbstractUser):
    """
    Modelo de usuario centralizado del sistema.
    Mantiene `is_active` (Django) y `esta_activo` sincronizados para
    preservar compatibilidad con la API existente sin comprometer la seguridad.
    """

    class Rol(models.TextChoices):
        SUPERADMIN = 'superadmin', 'Superadministrador'
        ADMIN = 'admin', 'Administrador'
        GERENCIA = 'gerencia', 'Gerencia'
        GESTOR = 'gestor', 'Gestor'
        EMPLEADO = 'empleado', 'Empleado'
        CLIENTE = 'cliente', 'Cliente'

    # Datos personales
    email = models.EmailField(unique=True)  # Requerido por USERNAME_FIELD
    telefono = models.CharField(max_length=20, blank=True)
    foto_perfil = models.ImageField(upload_to='usuarios/fotos/', blank=True, null=True)

    # Control de acceso y seguridad
    rol = models.CharField(max_length=20, choices=Rol.choices, default=Rol.CLIENTE)
    esta_activo = models.BooleanField(default=True)
    email_verificado = models.BooleanField(default=False)
    mfa_habilitado = models.BooleanField(default=False)
    failed_login_attempts = models.PositiveSmallIntegerField(default=0)
    locked_until = models.DateTimeField(blank=True, null=True)

    # Auditoría
    fecha_creacion = models.DateTimeField(auto_now_add=True)
    fecha_actualizacion = models.DateTimeField(auto_now=True)
    ultimo_acceso = models.DateTimeField(blank=True, null=True)

    # Configuración de autenticación
    USERNAME_FIELD = 'email'
    REQUIRED_FIELDS = ['username']

    class Meta:
        verbose_name = 'Usuario'
        verbose_name_plural = 'Usuarios'
        ordering = ['-fecha_creacion']

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._initial_is_active = self.is_active
        self._initial_esta_activo = self.esta_activo

    def save(self, *args, **kwargs):
        if self.pk is None:
            activo = bool(self.is_active and self.esta_activo)
            self.is_active = activo
            self.esta_activo = activo
        elif self.is_active != self._initial_is_active:
            self.esta_activo = self.is_active
        elif self.esta_activo != self._initial_esta_activo:
            self.is_active = self.esta_activo
        else:
            self.esta_activo = self.is_active

        update_fields = kwargs.get('update_fields')
        if update_fields is not None:
            fields = set(update_fields)
            if 'is_active' in fields or 'esta_activo' in fields:
                fields.update(['is_active', 'esta_activo'])
                kwargs['update_fields'] = list(fields)

        super().save(*args, **kwargs)
        self._initial_is_active = self.is_active
        self._initial_esta_activo = self.esta_activo

    def __str__(self):
        return f'{self.get_full_name()} ({self.email})'

