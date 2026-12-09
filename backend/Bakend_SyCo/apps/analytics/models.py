from django.db import models


class EventoWeb(models.Model):
    """
    Telemetría web respetuosa con la privacidad (Ley 29733).
    No almacena IP en texto plano, ni cookies de rastreo personal, ni datos personales.
    `visitor_hash` es un hash SHA-256 anónimo rotado diariamente.
    """

    class TipoEvento(models.TextChoices):
        PAGEVIEW = 'pageview', 'Visita a página'
        SOCIAL_CLICK = 'social_click', 'Clic en red social'
        FORM_SUBMIT = 'form_submit', 'Envío de formulario'
        INTERACTION = 'interaction', 'Interacción en página'

    tipo_evento = models.CharField(max_length=25, choices=TipoEvento.choices, db_index=True)
    ruta = models.CharField(max_length=180, db_index=True)
    detalle = models.CharField(max_length=120, blank=True)
    visitor_hash = models.CharField(max_length=64, db_index=True)
    fecha = models.DateTimeField(auto_now_add=True, db_index=True)

    class Meta:
        verbose_name = 'Evento Web'
        verbose_name_plural = 'Eventos Web'
        ordering = ['-fecha']
        indexes = [
            models.Index(fields=['tipo_evento', 'fecha']),
        ]
