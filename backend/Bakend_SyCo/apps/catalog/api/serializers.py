from rest_framework import serializers

from apps.catalog.models import (
    CategoriaProducto,
    CategoriaServicio,
    Producto,
    ProductoHistorial,
    Servicio,
    ServicioHistorial,
)
from apps.common.security import validate_uploaded_file


class CategoriaProductoSerializer(serializers.ModelSerializer):
    class Meta:
        model = CategoriaProducto
        fields = ['id', 'nombre', 'slug', 'descripcion', 'activa']


class CategoriaServicioSerializer(serializers.ModelSerializer):
    class Meta:
        model = CategoriaServicio
        fields = ['id', 'nombre', 'slug', 'descripcion', 'activa']


class ProductoHistorialSerializer(serializers.ModelSerializer):
    usuario_email = serializers.CharField(source='usuario.email', read_only=True, default='sistema')

    class Meta:
        model = ProductoHistorial
        fields = ['id', 'accion', 'usuario_email', 'cambios', 'fecha']


class ProductoSerializer(serializers.ModelSerializer):
    categoria_nombre = serializers.CharField(source='categoria.nombre', read_only=True)

    class Meta:
        model = Producto
        fields = [
            'id',
            'sku',
            'nombre',
            'categoria',
            'categoria_nombre',
            'sector_slug',
            'descripcion',
            'imagen',
            'precio',
            'moneda',
            'caracteristicas',
            'estado',
            'publicado',
            'clasificacion_dato',
            'fecha_creacion',
            'fecha_actualizacion',
        ]
        read_only_fields = ['id', 'fecha_creacion', 'fecha_actualizacion']

    def validate_precio(self, value):
        if value < 0:
            raise serializers.ValidationError('El precio no puede ser negativo.')
        return value

    def validate_imagen(self, value):
        return validate_uploaded_file(value, images_only=True)


class ProductoPublicoSerializer(serializers.ModelSerializer):
    categoria_nombre = serializers.CharField(source='categoria.nombre', read_only=True)

    class Meta:
        model = Producto
        fields = [
            'id',
            'sku',
            'nombre',
            'categoria_nombre',
            'sector_slug',
            'descripcion',
            'imagen',
            'precio',
            'moneda',
            'caracteristicas',
        ]


class ServicioHistorialSerializer(serializers.ModelSerializer):
    usuario_email = serializers.CharField(source='usuario.email', read_only=True, default='sistema')

    class Meta:
        model = ServicioHistorial
        fields = ['id', 'accion', 'usuario_email', 'cambios', 'fecha']


class ServicioSerializer(serializers.ModelSerializer):
    categoria_nombre = serializers.CharField(source='categoria.nombre', read_only=True)

    class Meta:
        model = Servicio
        fields = [
            'id',
            'codigo',
            'nombre',
            'categoria',
            'categoria_nombre',
            'sector_slug',
            'descripcion',
            'imagen',
            'modalidad',
            'precio_referencial',
            'moneda',
            'estado',
            'publicado',
            'clasificacion_dato',
            'fecha_creacion',
            'fecha_actualizacion',
        ]
        read_only_fields = ['id', 'fecha_creacion', 'fecha_actualizacion']

    def validate_precio_referencial(self, value):
        if value is not None and value < 0:
            raise serializers.ValidationError('El precio referencial no puede ser negativo.')
        return value

    def validate_imagen(self, value):
        return validate_uploaded_file(value, images_only=True)


class ServicioPublicoSerializer(serializers.ModelSerializer):
    categoria_nombre = serializers.CharField(source='categoria.nombre', read_only=True)

    class Meta:
        model = Servicio
        fields = [
            'id',
            'codigo',
            'nombre',
            'categoria_nombre',
            'sector_slug',
            'descripcion',
            'imagen',
            'modalidad',
            'precio_referencial',
            'moneda',
        ]
