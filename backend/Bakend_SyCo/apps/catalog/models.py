from django.conf import settings
from django.db import models

from apps.audit.models import ClasificacionDato


class CategoriaProducto(models.Model):
    nombre = models.CharField(max_length=100, unique=True)
    slug = models.SlugField(max_length=110, unique=True)
    descripcion = models.TextField(blank=True)
    activa = models.BooleanField(default=True)

    class Meta:
        verbose_name = 'Categoría de Producto'
        verbose_name_plural = 'Categorías de Productos'
        ordering = ['nombre']

    def __str__(self):
        return self.nombre


class Producto(models.Model):
    class Estado(models.TextChoices):
        BORRADOR = 'borrador', 'Borrador'
        ACTIVO = 'activo', 'Activo'
        INACTIVO = 'inactivo', 'Inactivo'
        DESCONTINUADO = 'descontinuado', 'Descontinuado'

    sku = models.CharField(max_length=40, unique=True)
    nombre = models.CharField(max_length=160, db_index=True)
    categoria = models.ForeignKey(
        CategoriaProducto,
        on_delete=models.PROTECT,
        related_name='productos',
    )
    sector_slug = models.CharField(max_length=60, blank=True, db_index=True)
    descripcion = models.TextField(blank=True)
    imagen = models.ImageField(upload_to='catalog/productos/', blank=True, null=True)
    precio = models.DecimalField(max_digits=12, decimal_places=2)
    moneda = models.CharField(max_length=3, default='PEN')
    caracteristicas = models.JSONField(default=dict, blank=True)
    estado = models.CharField(
        max_length=20,
        choices=Estado.choices,
        default=Estado.BORRADOR,
        db_index=True,
    )
    publicado = models.BooleanField(default=False, db_index=True)
    clasificacion_dato = models.CharField(
        max_length=20,
        choices=ClasificacionDato.choices,
        default=ClasificacionDato.INTERNO,
    )
    actualizado_por = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='productos_actualizados',
    )
    fecha_creacion = models.DateTimeField(auto_now_add=True)
    fecha_actualizacion = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = 'Producto'
        verbose_name_plural = 'Productos'
        ordering = ['-fecha_actualizacion']

    def __str__(self):
        return f'{self.sku} - {self.nombre}'


class ProductoHistorial(models.Model):
    producto = models.ForeignKey(Producto, on_delete=models.CASCADE, related_name='historial')
    usuario = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
    )
    accion = models.CharField(max_length=30)
    cambios = models.JSONField(default=dict)
    fecha = models.DateTimeField(auto_now_add=True, db_index=True)

    class Meta:
        verbose_name = 'Historial de Producto'
        verbose_name_plural = 'Historial de Productos'
        ordering = ['-fecha']


class CategoriaServicio(models.Model):
    nombre = models.CharField(max_length=100, unique=True)
    slug = models.SlugField(max_length=110, unique=True)
    descripcion = models.TextField(blank=True)
    activa = models.BooleanField(default=True)

    class Meta:
        verbose_name = 'Categoría de Servicio'
        verbose_name_plural = 'Categorías de Servicios'
        ordering = ['nombre']

    def __str__(self):
        return self.nombre


class Servicio(models.Model):
    class Modalidad(models.TextChoices):
        TARIFA_FIJA = 'tarifa_fija', 'Tarifa fija'
        POR_HORA = 'por_hora', 'Por hora'
        MENSUAL = 'mensual', 'Suscripción mensual'
        PROYECTO = 'proyecto', 'Por proyecto'
        A_COTIZAR = 'a_cotizar', 'A cotizar'

    class Estado(models.TextChoices):
        BORRADOR = 'borrador', 'Borrador'
        ACTIVO = 'activo', 'Activo'
        INACTIVO = 'inactivo', 'Inactivo'
        ARCHIVADO = 'archivado', 'Archivado'

    codigo = models.CharField(max_length=40, unique=True)
    nombre = models.CharField(max_length=160, db_index=True)
    categoria = models.ForeignKey(
        CategoriaServicio,
        on_delete=models.PROTECT,
        related_name='servicios',
    )
    sector_slug = models.CharField(max_length=60, blank=True, db_index=True)
    descripcion = models.TextField()
    imagen = models.ImageField(upload_to='catalog/servicios/', blank=True, null=True)
    modalidad = models.CharField(
        max_length=20,
        choices=Modalidad.choices,
        default=Modalidad.PROYECTO,
    )
    precio_referencial = models.DecimalField(max_digits=12, decimal_places=2, null=True, blank=True)
    moneda = models.CharField(max_length=3, default='PEN')
    estado = models.CharField(
        max_length=20,
        choices=Estado.choices,
        default=Estado.BORRADOR,
        db_index=True,
    )
    publicado = models.BooleanField(default=False, db_index=True)
    clasificacion_dato = models.CharField(
        max_length=20,
        choices=ClasificacionDato.choices,
        default=ClasificacionDato.INTERNO,
    )
    actualizado_por = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='servicios_actualizados',
    )
    fecha_creacion = models.DateTimeField(auto_now_add=True)
    fecha_actualizacion = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = 'Servicio'
        verbose_name_plural = 'Servicios'
        ordering = ['-fecha_actualizacion']

    def __str__(self):
        return f'{self.codigo} - {self.nombre}'


class ServicioHistorial(models.Model):
    servicio = models.ForeignKey(Servicio, on_delete=models.CASCADE, related_name='historial')
    usuario = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
    )
    accion = models.CharField(max_length=30)
    cambios = models.JSONField(default=dict)
    fecha = models.DateTimeField(auto_now_add=True, db_index=True)

    class Meta:
        verbose_name = 'Historial de Servicio'
        verbose_name_plural = 'Historial de Servicios'
        ordering = ['-fecha']
