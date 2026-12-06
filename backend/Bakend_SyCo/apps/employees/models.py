from django.conf import settings
from django.db import models

from apps.audit.models import ClasificacionDato


class Area(models.Model):
    nombre = models.CharField(max_length=100, unique=True)
    codigo = models.CharField(max_length=20, unique=True)
    descripcion = models.TextField(blank=True)
    activa = models.BooleanField(default=True)
    fecha_creacion = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = 'Área'
        verbose_name_plural = 'Áreas'
        ordering = ['nombre']

    def __str__(self):
        return f'{self.codigo} - {self.nombre}'


class Departamento(models.Model):
    area = models.ForeignKey(Area, on_delete=models.PROTECT, related_name='departamentos')
    nombre = models.CharField(max_length=100)
    codigo = models.CharField(max_length=20, unique=True)
    activo = models.BooleanField(default=True)
    fecha_creacion = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = 'Departamento'
        verbose_name_plural = 'Departamentos'
        ordering = ['area__nombre', 'nombre']
        unique_together = [('area', 'nombre')]

    def __str__(self):
        return f'{self.nombre} ({self.area.nombre})'


class Empleado(models.Model):
    """
    Ficha laboral de empleado separada de la cuenta de autenticación (Usuario).
    No todo empleado requiere acceso a la intranet.
    """

    class EstadoLaboral(models.TextChoices):
        ACTIVO = 'activo', 'Activo'
        LICENCIA = 'licencia', 'Con licencia'
        SUSPENDIDO = 'suspendido', 'Suspendido'
        CESADO = 'cesado', 'Cesado'

    class TipoContrato(models.TextChoices):
        INDEFINIDO = 'indefinido', 'Plazo indeterminado'
        PLAZO_FIJO = 'plazo_fijo', 'Plazo fijo'
        LOCACION = 'locacion', 'Locación de servicios'
        PRACTICAS = 'practicas', 'Modalidad formativa'

    usuario = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='ficha_empleado',
    )

    # Información laboral (Interna)
    codigo_empleado = models.CharField(max_length=20, unique=True)
    nombres = models.CharField(max_length=120)
    apellidos = models.CharField(max_length=120)
    correo_corporativo = models.EmailField(blank=True)
    area = models.ForeignKey(Area, on_delete=models.PROTECT, related_name='empleados')
    departamento = models.ForeignKey(
        Departamento,
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name='empleados',
    )
    cargo = models.CharField(max_length=120)
    tipo_contrato = models.CharField(
        max_length=20,
        choices=TipoContrato.choices,
        default=TipoContrato.INDEFINIDO,
    )
    estado_laboral = models.CharField(
        max_length=20,
        choices=EstadoLaboral.choices,
        default=EstadoLaboral.ACTIVO,
        db_index=True,
    )
    fecha_ingreso = models.DateField()
    fecha_cese = models.DateField(null=True, blank=True)

    # Información personal restringida (Solo Admin/Superadmin)
    documento_identidad = models.CharField(max_length=20, blank=True)
    telefono_personal = models.CharField(max_length=25, blank=True)
    direccion_personal = models.CharField(max_length=255, blank=True)
    contacto_emergencia = models.CharField(max_length=150, blank=True)

    clasificacion_dato = models.CharField(
        max_length=20,
        choices=ClasificacionDato.choices,
        default=ClasificacionDato.CONFIDENCIAL,
    )
    fecha_creacion = models.DateTimeField(auto_now_add=True)
    fecha_actualizacion = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = 'Empleado'
        verbose_name_plural = 'Empleados'
        ordering = ['apellidos', 'nombres']

    def __str__(self):
        return f'{self.codigo_empleado} - {self.nombres} {self.apellidos}'
