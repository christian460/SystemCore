from django.db.models import Q
from rest_framework import generics, status
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.throttling import AnonRateThrottle

from apps.audit.models import ClasificacionDato
from apps.audit.services import registrar_auditoria
from apps.common.pagination import StandardResultsSetPagination
from apps.common.permissions import EsGestor
from apps.inquiries.models import SolicitudHistorial, SolicitudInformacion

from .serializers import (
    SolicitudAdminSerializer,
    SolicitudHistorialSerializer,
    SolicitudPublicaCreateSerializer,
)


class SolicitudPublicaCreateView(generics.CreateAPIView):
    """POST /api/inquiries/public/ -> Recepción pública de consultas desde el sitio web."""

    permission_classes = [AllowAny]
    authentication_classes = []
    throttle_classes = [AnonRateThrottle]
    serializer_class = SolicitudPublicaCreateSerializer

    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        sol = serializer.save()
        SolicitudHistorial.objects.create(
            solicitud=sol,
            accion='RECEPCION_WEB',
            estado_nuevo=sol.estado,
            observacion='Solicitud recibida desde formulario público.',
        )
        registrar_auditoria(
            request=request,
            actor_email=sol.correo_solicitante,
            accion='CREATE',
            recurso='solicitud_publica',
            recurso_id=sol.pk,
            clasificacion=ClasificacionDato.CONFIDENCIAL,
            detalle={'tipo': sol.tipo_solicitud},
        )
        return Response(
            {'id': sol.pk, 'mensaje': 'Solicitud registrada correctamente.'},
            status=status.HTTP_201_CREATED,
        )


class SolicitudListView(generics.ListAPIView):
    """GET /api/inquiries/solicitudes/ -> Restringido a Gestor, Gerencia y Admin."""

    permission_classes = [EsGestor]
    serializer_class = SolicitudAdminSerializer
    pagination_class = StandardResultsSetPagination

    def get_queryset(self):
        qs = SolicitudInformacion.objects.select_related('responsable', 'producto', 'servicio').all()
        estado = self.request.query_params.get('estado')
        tipo = self.request.query_params.get('tipo')
        q = self.request.query_params.get('q')
        if estado:
            qs = qs.filter(estado=estado.strip())
        if tipo:
            qs = qs.filter(tipo_solicitud=tipo.strip())
        if q:
            term = q.strip()
            qs = qs.filter(
                Q(nombre_solicitante__icontains=term)
                | Q(correo_solicitante__icontains=term)
                | Q(asunto__icontains=term)
            )
        return qs


class SolicitudDetailView(generics.RetrieveUpdateAPIView):
    permission_classes = [EsGestor]
    queryset = SolicitudInformacion.objects.select_related('responsable', 'producto', 'servicio').all()
    serializer_class = SolicitudAdminSerializer

    def perform_update(self, serializer):
        anterior = serializer.instance.estado
        sol = serializer.save()
        SolicitudHistorial.objects.create(
            solicitud=sol,
            usuario=self.request.user,
            accion='ACTUALIZACION',
            estado_anterior=anterior,
            estado_nuevo=sol.estado,
            observacion=serializer.validated_data.get('observaciones', ''),
        )
        registrar_auditoria(
            request=self.request,
            accion='UPDATE',
            recurso='solicitud',
            recurso_id=sol.pk,
            clasificacion=ClasificacionDato.CONFIDENCIAL,
            detalle={'estado_anterior': anterior, 'estado_nuevo': sol.estado},
        )


class SolicitudHistorialListView(generics.ListAPIView):
    permission_classes = [EsGestor]
    serializer_class = SolicitudHistorialSerializer
    pagination_class = StandardResultsSetPagination

    def get_queryset(self):
        return SolicitudHistorial.objects.select_related('usuario').filter(
            solicitud_id=self.kwargs['pk']
        )
