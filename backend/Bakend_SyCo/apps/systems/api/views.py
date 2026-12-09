from rest_framework import generics, status
from rest_framework.exceptions import PermissionDenied
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.audit.models import AuditLog, ClasificacionDato
from apps.audit.services import registrar_auditoria
from apps.common.pagination import StandardResultsSetPagination
from apps.common.permissions import EsEmpleadoIntranet, EsGerencia
from apps.systems.models import SistemaEmpresarial

from .serializers import SistemaEmpresarialSerializer


def _usuario_autorizado_en_sistema(user, sistema: SistemaEmpresarial) -> bool:
    if not sistema.activo:
        return False
    if getattr(user, 'rol', None) in ('superadmin', 'admin') or user.is_superuser:
        return True
    if getattr(user, 'rol', None) in (sistema.roles_autorizados or []):
        return True
    return sistema.usuarios_autorizados.filter(pk=user.pk).exists()


class SistemaListCreateView(generics.ListCreateAPIView):
    serializer_class = SistemaEmpresarialSerializer
    pagination_class = StandardResultsSetPagination

    def get_permissions(self):
        return [EsEmpleadoIntranet()] if self.request.method == 'GET' else [EsGerencia()]

    def get_queryset(self):
        user = self.request.user
        es_gerencia = bool(
            getattr(user, 'rol', None) in ('superadmin', 'admin', 'gerencia')
            or user.is_staff
            or user.is_superuser
        )
        if es_gerencia and self.request.query_params.get('modo') == 'admin':
            return SistemaEmpresarial.objects.prefetch_related('usuarios_autorizados').all()

        activos = SistemaEmpresarial.objects.prefetch_related('usuarios_autorizados').filter(activo=True)
        autorizados_ids = [s.pk for s in activos if _usuario_autorizado_en_sistema(user, s)]
        return activos.filter(pk__in=autorizados_ids)

    def perform_create(self, serializer):
        sistema = serializer.save()
        registrar_auditoria(
            request=self.request,
            accion='CREATE',
            recurso='sistema_empresarial',
            recurso_id=sistema.pk,
            detalle={'codigo': sistema.codigo, 'categoria': sistema.categoria},
        )


class SistemaDetailView(generics.RetrieveUpdateDestroyAPIView):
    queryset = SistemaEmpresarial.objects.prefetch_related('usuarios_autorizados').all()
    serializer_class = SistemaEmpresarialSerializer

    def get_permissions(self):
        return [EsEmpleadoIntranet()] if self.request.method == 'GET' else [EsGerencia()]

    def get_object(self):
        obj = super().get_object()
        if self.request.method == 'GET' and not _usuario_autorizado_en_sistema(self.request.user, obj):
            raise PermissionDenied('No tienes autorización para consultar este sistema.')
        return obj

    def perform_update(self, serializer):
        sistema = serializer.save()
        registrar_auditoria(
            request=self.request,
            accion='UPDATE',
            recurso='sistema_empresarial',
            recurso_id=sistema.pk,
            detalle={'campos': list(serializer.validated_data.keys())},
        )

    def perform_destroy(self, instance):
        instance.activo = False
        instance.save(update_fields=['activo'])
        registrar_auditoria(
            request=self.request,
            accion='DELETE',
            recurso='sistema_empresarial',
            recurso_id=instance.pk,
            detalle={'codigo': instance.codigo},
        )


class SistemaAccederView(APIView):
    """POST /api/systems/sistemas/<id>/acceder/ -> Verifica permiso y registra el acceso."""

    permission_classes = [EsEmpleadoIntranet]

    def post(self, request, pk: int):
        sistema = SistemaEmpresarial.objects.filter(pk=pk).first()
        if not sistema:
            return Response({'error': 'Sistema no encontrado.'}, status=status.HTTP_404_NOT_FOUND)
        if not _usuario_autorizado_en_sistema(request.user, sistema):
            registrar_auditoria(
                request=request,
                accion='SYSTEM_ACCESS',
                recurso='sistema_empresarial',
                recurso_id=sistema.pk,
                resultado=AuditLog.Resultado.DENEGADO,
                clasificacion=ClasificacionDato.RESTRINGIDO,
            )
            return Response(
                {'error': 'No tienes permiso para acceder a este sistema.'},
                status=status.HTTP_403_FORBIDDEN,
            )

        registrar_auditoria(
            request=request,
            accion='SYSTEM_ACCESS',
            recurso='sistema_empresarial',
            recurso_id=sistema.pk,
            clasificacion=ClasificacionDato.INTERNO,
            detalle={'codigo': sistema.codigo, 'nombre': sistema.nombre},
        )
        return Response({'url': sistema.url, 'nombre': sistema.nombre}, status=status.HTTP_200_OK)
