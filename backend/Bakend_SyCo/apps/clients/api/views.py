from django.db.models import Q
from rest_framework import generics, status
from rest_framework.response import Response

from apps.audit.models import ClasificacionDato
from apps.audit.services import registrar_auditoria
from apps.clients.models import Cliente, ClienteHistorialComercial
from apps.common.pagination import StandardResultsSetPagination
from apps.common.permissions import EsEmpleadoIntranet, EsGestor

from .serializers import ClienteHistorialComercialSerializer, ClienteSerializer


class ClienteListCreateView(generics.ListCreateAPIView):
    serializer_class = ClienteSerializer
    pagination_class = StandardResultsSetPagination

    def get_permissions(self):
        return [EsEmpleadoIntranet()] if self.request.method == 'GET' else [EsGestor()]

    def get_queryset(self):
        qs = Cliente.objects.select_related('responsable').all()
        estado = self.request.query_params.get('estado')
        sector = self.request.query_params.get('sector')
        q = self.request.query_params.get('q')
        if estado:
            qs = qs.filter(estado=estado.strip())
        if sector:
            qs = qs.filter(sector_principal=sector.strip())
        if q:
            term = q.strip()
            qs = qs.filter(
                Q(codigo__icontains=term)
                | Q(razon_social__icontains=term)
                | Q(ruc_dni__icontains=term)
                | Q(correo_contacto__icontains=term)
            )
        return qs

    def perform_create(self, serializer):
        cliente = serializer.save(responsable=serializer.validated_data.get('responsable') or self.request.user)
        registrar_auditoria(
            request=self.request,
            accion='CREATE',
            recurso='cliente',
            recurso_id=cliente.pk,
            clasificacion=ClasificacionDato.CONFIDENCIAL,
            detalle={'codigo': cliente.codigo},
        )


class ClienteDetailView(generics.RetrieveUpdateDestroyAPIView):
    queryset = Cliente.objects.select_related('responsable').all()
    serializer_class = ClienteSerializer

    def get_permissions(self):
        return [EsEmpleadoIntranet()] if self.request.method == 'GET' else [EsGestor()]

    def perform_update(self, serializer):
        cliente = serializer.save()
        registrar_auditoria(
            request=self.request,
            accion='UPDATE',
            recurso='cliente',
            recurso_id=cliente.pk,
            clasificacion=ClasificacionDato.CONFIDENCIAL,
            detalle={'campos': list(serializer.validated_data.keys())},
        )

    def perform_destroy(self, instance):
        instance.estado = Cliente.Estado.INACTIVO
        instance.save(update_fields=['estado'])
        registrar_auditoria(
            request=self.request,
            accion='DELETE',
            recurso='cliente',
            recurso_id=instance.pk,
            clasificacion=ClasificacionDato.CONFIDENCIAL,
            detalle={'codigo': instance.codigo, 'estado': instance.estado},
        )


class ClienteHistorialListCreateView(generics.ListCreateAPIView):
    serializer_class = ClienteHistorialComercialSerializer
    pagination_class = StandardResultsSetPagination

    def get_permissions(self):
        return [EsEmpleadoIntranet()] if self.request.method == 'GET' else [EsGestor()]

    def get_queryset(self):
        return ClienteHistorialComercial.objects.select_related('registrado_por').filter(
            cliente_id=self.kwargs['pk']
        )

    def create(self, request, *args, **kwargs):
        cliente = Cliente.objects.filter(pk=self.kwargs['pk']).first()
        if not cliente:
            return Response({'error': 'Cliente no encontrado.'}, status=status.HTTP_404_NOT_FOUND)
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        evento = serializer.save(cliente=cliente, registrado_por=request.user)
        registrar_auditoria(
            request=request,
            accion='CREATE',
            recurso='cliente_historial',
            recurso_id=evento.pk,
            clasificacion=ClasificacionDato.CONFIDENCIAL,
            detalle={'cliente_id': cliente.pk, 'tipo_evento': evento.tipo_evento},
        )
        return Response(serializer.data, status=status.HTTP_201_CREATED)
