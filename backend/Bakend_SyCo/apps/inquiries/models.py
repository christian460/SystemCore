from django.conf import settings
from django.db import models

from apps.audit.models import ClasificacionDato
from apps.catalog.models import Producto, Servicio


class SolicitudInformacion(models.Model):
    class TipoSolicitud(models.TextChoices):
        INFORMACION = 'informacion', 'Información general'
        COTIZACION = 'cotizacion', 'Cotización'
        SOPORTE = 'soporte', 'Soporte técnico'
        LICITACION = 'licitacion', 'Licitación / Proyecto'
        OTRO = 'otro', 'Otro'

    class Estado(models.TextChoices):
        PENDIENTE = 'pendiente', 'Pendiente'
        EN_ATENCION = 'en_atencion', 'En atención'
        ATENDIDA = 'atendida', 'Atendida'
        CERRADA = 'cerrada', 'Cerrada'

    nombre_solicitante = models.CharField(max_length=150)
    correo_solicitante = models.EmailField()
    telefono = models.CharField(max_length=30, blank=True)
    asunto = models.CharField(max_length=200)
    mensaje = models.TextField()
    tipo_solicitud = models.CharField(
        max_length=20,
        choices=TipoSolicitud.choices,
        default=TipoSolicitud.INFORMACION,
        db_index=True,
    )
    sector_slug = models.CharField(max_length=60, blank=True, db_index=True)
    producto = models.ForeignKey(Producto, on_delete=models.SET_NULL, null=True, blank=True)
    servicio = models.ForeignKey(Servicio, on_delete=models.SET_NULL, null=True, blank=True)
    estado = models.CharField(
        max_length=20,
        choices=Estado.choices,
        default=Estado.PENDIENTE,
        db_index=True,
    )
    responsable = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='solicitudes_asignadas',
    )
    observaciones = models.TextField(blank=True)
    clasificacion_dato = models.CharField(
        max_length=20,
        choices=ClasificacionDato.choices,
        default=ClasificacionDato.CONFIDENCIAL,
    )
    fecha_creacion = models.DateTimeField(auto_now_add=True, db_index=True)
    fecha_actualizacion = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = 'Solicitud de Información'
        verbose_name_plural = 'Solicitudes de Información'
        ordering = ['-fecha_creacion']

    def __str__(self):
        return f'#{self.pk} - {self.asunto} ({self.estado})'


class SolicitudHistorial(models.Model):
    solicitud = models.ForeignKey(SolicitudInformacion, on_delete=models.CASCADE, related_name='historial')
    usuario = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True)
    accion = models.CharField(max_length=40)
    estado_anterior = models.CharField(max_length=20, blank=True)
    estado_nuevo = models.CharField(max_length=20, blank=True)
    observacion = models.TextField(blank=True)
    fecha = models.DateTimeField(auto_now_add=True, db_index=True)

    class Meta:
        verbose_name = 'Historial de Solicitud'
        verbose_name_plural = 'Historial de Solicitudes'
        ordering = ['-fecha']
