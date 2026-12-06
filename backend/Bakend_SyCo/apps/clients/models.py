from django.conf import settings
from django.db import models

from apps.audit.models import ClasificacionDato


class Cliente(models.Model):
    class TipoCliente(models.TextChoices):
        EMPRESA = 'empresa', 'Empresa / Persona Jurídica'
        PERSONA = 'persona', 'Persona Natural'
        ENTIDAD_PUBLICA = 'entidad_publica', 'Entidad Pública'

    class Estado(models.TextChoices):
        PROSPECTO = 'prospecto', 'Prospecto'
        ACTIVO = 'activo', 'Activo'
        EN_PAUSA = 'en_pausa', 'En pausa'
        INACTIVO = 'inactivo', 'Inactivo'

    codigo = models.CharField(max_length=30, unique=True)
    razon_social = models.CharField(max_length=180, db_index=True)
    tipo_cliente = models.CharField(max_length=20, choices=TipoCliente.choices, default=TipoCliente.EMPRESA)
    ruc_dni = models.CharField(max_length=20, unique=True)
    correo_contacto = models.EmailField()
    telefono_contacto = models.CharField(max_length=30, blank=True)
    direccion = models.CharField(max_length=255, blank=True)
    sector_principal = models.CharField(max_length=60, blank=True, db_index=True)
    estado = models.CharField(max_length=20, choices=Estado.choices, default=Estado.PROSPECTO, db_index=True)
    responsable = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='clientes_asignados',
    )
    clasificacion_dato = models.CharField(
        max_length=20,
        choices=ClasificacionDato.choices,
        default=ClasificacionDato.CONFIDENCIAL,
    )
    fecha_registro = models.DateTimeField(auto_now_add=True)
    fecha_actualizacion = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = 'Cliente'
        verbose_name_plural = 'Clientes'
        ordering = ['-fecha_actualizacion']

    def __str__(self):
        return f'{self.codigo} - {self.razon_social}'


class ClienteHistorialComercial(models.Model):
    class TipoEvento(models.TextChoices):
        CONTACTO = 'contacto', 'Contacto inicial'
        COTIZACION = 'cotizacion', 'Cotización enviada'
        CONTRATO = 'contrato', 'Contrato / Orden'
        SEGUIMIENTO = 'seguimiento', 'Seguimiento'
        CIERRE = 'cierre', 'Cierre / Renovación'

    cliente = models.ForeignKey(Cliente, on_delete=models.CASCADE, related_name='historial_comercial')
    tipo_evento = models.CharField(max_length=20, choices=TipoEvento.choices, default=TipoEvento.SEGUIMIENTO)
    resumen = models.CharField(max_length=200)
    detalle = models.TextField(blank=True)
    monto_referencial = models.DecimalField(max_digits=12, decimal_places=2, null=True, blank=True)
    registrado_por = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
    )
    fecha_evento = models.DateTimeField(auto_now_add=True, db_index=True)

    class Meta:
        verbose_name = 'Historial Comercial de Cliente'
        verbose_name_plural = 'Historial Comercial de Clientes'
        ordering = ['-fecha_evento']
