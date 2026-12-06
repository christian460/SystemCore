from django.conf import settings
from django.db import models


class ClasificacionDato(models.TextChoices):
    PUBLICO = 'publico', 'Público'
    INTERNO = 'interno', 'Interno'
    CONFIDENCIAL = 'confidencial', 'Confidencial'
    RESTRINGIDO = 'restringido', 'Restringido'


class AuditLog(models.Model):
    """
    Registro inmutable de auditoría de seguridad y operaciones críticas.
    Solo permite inserción (append-only); bloquea modificaciones y eliminaciones.
    """

    class Resultado(models.TextChoices):
        EXITO = 'exito', 'Éxito'
        DENEGADO = 'denegado', 'Denegado'
        ERROR = 'error', 'Error'

    usuario = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='registros_auditoria',
    )
    actor_email = models.EmailField(blank=True)
    accion = models.CharField(max_length=60, db_index=True)
    recurso = models.CharField(max_length=60, db_index=True)
    recurso_id = models.CharField(max_length=64, blank=True)
    resultado = models.CharField(
        max_length=20,
        choices=Resultado.choices,
        default=Resultado.EXITO,
        db_index=True,
    )
    clasificacion_dato = models.CharField(
        max_length=20,
        choices=ClasificacionDato.choices,
        default=ClasificacionDato.INTERNO,
    )
    ip_origen = models.GenericIPAddressField(null=True, blank=True)
    user_agent = models.CharField(max_length=255, blank=True)
    detalle = models.JSONField(default=dict, blank=True)
    fecha = models.DateTimeField(auto_now_add=True, db_index=True)

    class Meta:
        verbose_name = 'Registro de Auditoría'
        verbose_name_plural = 'Registros de Auditoría'
        ordering = ['-fecha']
        indexes = [
            models.Index(fields=['recurso', 'accion']),
            models.Index(fields=['usuario', '-fecha']),
        ]

    def save(self, *args, **kwargs):
        if self.pk is not None:
            raise PermissionError('Los registros de auditoría son inmutables y no pueden modificarse.')
        super().save(*args, **kwargs)

    def delete(self, *args, **kwargs):
        raise PermissionError('Los registros de auditoría no pueden eliminarse.')

    def __str__(self):
        actor = self.actor_email or 'sistema'
        return f'[{self.fecha:%Y-%m-%d %H:%M}] {actor} -> {self.accion} ({self.recurso}:{self.recurso_id}) [{self.resultado}]'
