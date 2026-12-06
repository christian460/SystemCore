from django.db import models


class SectorEmpresarial(models.Model):
    """
    Estructura de los tres sectores empresariales definidos de SystemCore:
    01 Tecnología, 02 Arquitectura e Ingeniería, 03 Gestión Empresarial.
    """

    slug = models.SlugField(max_length=60, unique=True)
    numero = models.CharField(max_length=10)
    titulo = models.CharField(max_length=120)
    resumen = models.CharField(max_length=255)
    descripcion = models.TextField()
    capacidades = models.JSONField(default=list, blank=True)
    activo = models.BooleanField(default=True)
    fecha_actualizacion = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = 'Sector Empresarial'
        verbose_name_plural = 'Sectores Empresariales'
        ordering = ['numero']

    def __str__(self):
        return f'{self.numero} - {self.titulo}'
