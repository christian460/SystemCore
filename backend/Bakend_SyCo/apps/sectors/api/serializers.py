from rest_framework import serializers

from apps.catalog.models import Producto, Servicio
from apps.clients.models import Cliente
from apps.sectors.models import SectorEmpresarial


class SectorEmpresarialSerializer(serializers.ModelSerializer):
    productos_count = serializers.SerializerMethodField()
    servicios_count = serializers.SerializerMethodField()
    clientes_count = serializers.SerializerMethodField()

    class Meta:
        model = SectorEmpresarial
        fields = [
            'id',
            'slug',
            'numero',
            'titulo',
            'resumen',
            'descripcion',
            'capacidades',
            'activo',
            'productos_count',
            'servicios_count',
            'clientes_count',
            'fecha_actualizacion',
        ]
        read_only_fields = ['id', 'slug', 'numero', 'fecha_actualizacion']

    def get_productos_count(self, obj: SectorEmpresarial) -> int:
        return Producto.objects.filter(sector_slug=obj.slug).count()

    def get_servicios_count(self, obj: SectorEmpresarial) -> int:
        return Servicio.objects.filter(sector_slug=obj.slug).count()

    def get_clientes_count(self, obj: SectorEmpresarial) -> int:
        return Cliente.objects.filter(sector_principal=obj.slug).count()
