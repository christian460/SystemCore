from django.conf import settings
from django.db import models


class SistemaEmpresarial(models.Model):
    class Categoria(models.TextChoices):
        CONTABLE = 'contable', 'Sistema Contable'
        LICITACIONES = 'licitaciones', 'Licitaciones'
        INGRESOS_EGRESOS = 'ingresos_egresos', 'Ingresos y Egresos'
        OPERATIVO = 'operativo', 'Operativo Interno'
        OTRO = 'otro', 'Otro'

    codigo = models.CharField(max_length=30, unique=True)
    nombre = models.CharField(max_length=120)
    descripcion = models.TextField(blank=True)
    icono = models.CharField(max_length=40, default='🔗')
    url = models.CharField(max_length=500)
    categoria = models.CharField(max_length=25, choices=Categoria.choices, default=Categoria.OPERATIVO)
    roles_autorizados = models.JSONField(default=list, blank=True)
    usuarios_autorizados = models.ManyToManyField(
        settings.AUTH_USER_MODEL,
        blank=True,
        related_name='sistemas_autorizados',
    )
    activo = models.BooleanField(default=True, db_index=True)
    orden = models.PositiveIntegerField(default=0)
    fecha_creacion = models.DateTimeField(auto_now_add=True)
    fecha_actualizacion = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = 'Sistema Empresarial'
        verbose_name_plural = 'Sistemas Empresariales'
        ordering = ['orden', 'nombre']

    def __str__(self):
        return f'{self.codigo} - {self.nombre}'
