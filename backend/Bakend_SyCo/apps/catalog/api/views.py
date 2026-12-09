from django.db.models import Q
from rest_framework import generics
from rest_framework.parsers import FormParser, JSONParser, MultiPartParser
from rest_framework.permissions import AllowAny

from apps.audit.services import registrar_auditoria
from apps.catalog.models import (
    CategoriaProducto,
    CategoriaServicio,
    Producto,
    ProductoHistorial,
    Servicio,
    ServicioHistorial,
)
from apps.common.pagination import StandardResultsSetPagination
from apps.common.permissions import EsEmpleadoIntranet, EsGestor

from .serializers import (
    CategoriaProductoSerializer,
    CategoriaServicioSerializer,
    ProductoHistorialSerializer,
    ProductoPublicoSerializer,
    ProductoSerializer,
    ServicioHistorialSerializer,
    ServicioPublicoSerializer,
    ServicioSerializer,
)


def _calcular_cambios(instance, validated_data: dict) -> dict:
    cambios = {}
    for campo, nuevo in validated_data.items():
        actual = getattr(instance, campo, None)
        if actual != nuevo:
            cambios[campo] = {'antes': str(actual), 'despues': str(nuevo)}
    return cambios


class CategoriaProductoListCreateView(generics.ListCreateAPIView):
    queryset = CategoriaProducto.objects.all()
    serializer_class = CategoriaProductoSerializer
    pagination_class = StandardResultsSetPagination

    def get_permissions(self):
        return [EsEmpleadoIntranet()] if self.request.method == 'GET' else [EsGestor()]


class CategoriaServicioListCreateView(generics.ListCreateAPIView):
    queryset = CategoriaServicio.objects.all()
    serializer_class = CategoriaServicioSerializer
    pagination_class = StandardResultsSetPagination

    def get_permissions(self):
        return [EsEmpleadoIntranet()] if self.request.method == 'GET' else [EsGestor()]


class ProductoListCreateView(generics.ListCreateAPIView):
    serializer_class = ProductoSerializer
    pagination_class = StandardResultsSetPagination
    parser_classes = [MultiPartParser, FormParser, JSONParser]

    def get_permissions(self):
        return [EsEmpleadoIntranet()] if self.request.method == 'GET' else [EsGestor()]

    def get_queryset(self):
        qs = Producto.objects.select_related('categoria').all()
        estado = self.request.query_params.get('estado')
        publicado = self.request.query_params.get('publicado')
        categoria = self.request.query_params.get('categoria')
        sector = self.request.query_params.get('sector')
        q = self.request.query_params.get('q')
        if estado:
            qs = qs.filter(estado=estado.strip())
        if publicado in ('true', '1'):
            qs = qs.filter(publicado=True)
        elif publicado in ('false', '0'):
            qs = qs.filter(publicado=False)
        if categoria and categoria.isdigit():
            qs = qs.filter(categoria_id=int(categoria))
        if sector:
            qs = qs.filter(sector_slug=sector.strip())
        if q:
            term = q.strip()
            qs = qs.filter(Q(sku__icontains=term) | Q(nombre__icontains=term) | Q(descripcion__icontains=term))
        return qs

    def perform_create(self, serializer):
        producto = serializer.save(actualizado_por=self.request.user)
        ProductoHistorial.objects.create(
            producto=producto,
            usuario=self.request.user,
            accion='CREACION',
            cambios={'sku': producto.sku, 'estado': producto.estado, 'precio': str(producto.precio)},
        )
        registrar_auditoria(
            request=self.request,
            accion='CREATE',
            recurso='producto',
            recurso_id=producto.pk,
            detalle={'sku': producto.sku},
        )


class ProductoDetailView(generics.RetrieveUpdateDestroyAPIView):
    queryset = Producto.objects.select_related('categoria').all()
    serializer_class = ProductoSerializer
    parser_classes = [MultiPartParser, FormParser, JSONParser]

    def get_permissions(self):
        return [EsEmpleadoIntranet()] if self.request.method == 'GET' else [EsGestor()]

    def perform_update(self, serializer):
        cambios = _calcular_cambios(serializer.instance, serializer.validated_data)
        producto = serializer.save(actualizado_por=self.request.user)
        if cambios:
            ProductoHistorial.objects.create(
                producto=producto,
                usuario=self.request.user,
                accion='ACTUALIZACION',
                cambios=cambios,
            )
            registrar_auditoria(
                request=self.request,
                accion='UPDATE',
                recurso='producto',
                recurso_id=producto.pk,
                detalle={'campos': list(cambios.keys())},
            )

    def perform_destroy(self, instance):
        estado_anterior = instance.estado
        instance.estado = Producto.Estado.DESCONTINUADO
        instance.actualizado_por = self.request.user
        instance.save(update_fields=['estado', 'actualizado_por'])
        ProductoHistorial.objects.create(
            producto=instance,
            usuario=self.request.user,
            accion='DESCONTINUACION',
            cambios={'estado': {'antes': estado_anterior, 'despues': instance.estado}},
        )
        registrar_auditoria(
            request=self.request,
            accion='DELETE',
            recurso='producto',
            recurso_id=instance.pk,
            detalle={'sku': instance.sku, 'estado': instance.estado},
        )


class ProductoHistorialListView(generics.ListAPIView):
    permission_classes = [EsEmpleadoIntranet]
    serializer_class = ProductoHistorialSerializer
    pagination_class = StandardResultsSetPagination

    def get_queryset(self):
        return ProductoHistorial.objects.select_related('usuario').filter(producto_id=self.kwargs['pk'])


class ServicioListCreateView(generics.ListCreateAPIView):
    serializer_class = ServicioSerializer
    pagination_class = StandardResultsSetPagination
    parser_classes = [MultiPartParser, FormParser, JSONParser]

    def get_permissions(self):
        return [EsEmpleadoIntranet()] if self.request.method == 'GET' else [EsGestor()]

    def get_queryset(self):
        qs = Servicio.objects.select_related('categoria').all()
        estado = self.request.query_params.get('estado')
        categoria = self.request.query_params.get('categoria')
        sector = self.request.query_params.get('sector')
        q = self.request.query_params.get('q')
        if estado:
            qs = qs.filter(estado=estado.strip())
        if categoria and categoria.isdigit():
            qs = qs.filter(categoria_id=int(categoria))
        if sector:
            qs = qs.filter(sector_slug=sector.strip())
        if q:
            term = q.strip()
            qs = qs.filter(Q(codigo__icontains=term) | Q(nombre__icontains=term) | Q(descripcion__icontains=term))
        return qs

    def perform_create(self, serializer):
        servicio = serializer.save(actualizado_por=self.request.user)
        ServicioHistorial.objects.create(
            servicio=servicio,
            usuario=self.request.user,
            accion='CREACION',
            cambios={'codigo': servicio.codigo, 'estado': servicio.estado, 'modalidad': servicio.modalidad},
        )
        registrar_auditoria(
            request=self.request,
            accion='CREATE',
            recurso='servicio',
            recurso_id=servicio.pk,
            detalle={'codigo': servicio.codigo},
        )


class ServicioDetailView(generics.RetrieveUpdateDestroyAPIView):
    queryset = Servicio.objects.select_related('categoria').all()
    serializer_class = ServicioSerializer
    parser_classes = [MultiPartParser, FormParser, JSONParser]

    def get_permissions(self):
        return [EsEmpleadoIntranet()] if self.request.method == 'GET' else [EsGestor()]

    def perform_update(self, serializer):
        cambios = _calcular_cambios(serializer.instance, serializer.validated_data)
        servicio = serializer.save(actualizado_por=self.request.user)
        if cambios:
            ServicioHistorial.objects.create(
                servicio=servicio,
                usuario=self.request.user,
                accion='ACTUALIZACION',
                cambios=cambios,
            )
            registrar_auditoria(
                request=self.request,
                accion='UPDATE',
                recurso='servicio',
                recurso_id=servicio.pk,
                detalle={'campos': list(cambios.keys())},
            )

    def perform_destroy(self, instance):
        estado_anterior = instance.estado
        instance.estado = Servicio.Estado.ARCHIVADO
        instance.actualizado_por = self.request.user
        instance.save(update_fields=['estado', 'actualizado_por'])
        ServicioHistorial.objects.create(
            servicio=instance,
            usuario=self.request.user,
            accion='ARCHIVADO',
            cambios={'estado': {'antes': estado_anterior, 'despues': instance.estado}},
        )
        registrar_auditoria(
            request=self.request,
            accion='DELETE',
            recurso='servicio',
            recurso_id=instance.pk,
            detalle={'codigo': instance.codigo, 'estado': instance.estado},
        )


class ServicioHistorialListView(generics.ListAPIView):
    permission_classes = [EsEmpleadoIntranet]
    serializer_class = ServicioHistorialSerializer
    pagination_class = StandardResultsSetPagination

    def get_queryset(self):
        return ServicioHistorial.objects.select_related('usuario').filter(servicio_id=self.kwargs['pk'])


class ProductoPublicoListView(generics.ListAPIView):
    """GET /api/catalog/public/productos/ -> Solo productos activos y publicados."""

    permission_classes = [AllowAny]
    authentication_classes = []
    serializer_class = ProductoPublicoSerializer
    pagination_class = StandardResultsSetPagination

    def get_queryset(self):
        qs = Producto.objects.select_related('categoria').filter(
            estado=Producto.Estado.ACTIVO,
            publicado=True,
        )
        sector = self.request.query_params.get('sector')
        if sector:
            qs = qs.filter(sector_slug=sector.strip())
        return qs


class ServicioPublicoListView(generics.ListAPIView):
    """GET /api/catalog/public/servicios/ -> Solo servicios activos y publicados."""

    permission_classes = [AllowAny]
    authentication_classes = []
    serializer_class = ServicioPublicoSerializer
    pagination_class = StandardResultsSetPagination

    def get_queryset(self):
        qs = Servicio.objects.select_related('categoria').filter(
            estado=Servicio.Estado.ACTIVO,
            publicado=True,
        )
        sector = self.request.query_params.get('sector')
        if sector:
            qs = qs.filter(sector_slug=sector.strip())
        return qs
