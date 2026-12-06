from django.db import connections
from django.db.utils import OperationalError
from django.utils import timezone
from rest_framework import status
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.accounts.models import Usuario
from apps.audit.models import AuditLog
from apps.catalog.models import Producto, Servicio
from apps.clients.models import Cliente
from apps.common.permissions import EsEmpleadoIntranet
from apps.employees.models import Empleado
from apps.sectors.models import SectorEmpresarial


class HealthCheckView(APIView):
    """Endpoint ligero de salud para balanceadores, Nginx y Docker healthcheck."""

    permission_classes = [AllowAny]
    authentication_classes = []
    throttle_classes = []

    def get(self, request):
        try:
            with connections['default'].cursor() as cursor:
                cursor.execute('SELECT 1')
                cursor.fetchone()
        except OperationalError:
            return Response(
                {'status': 'error', 'database': 'unavailable'},
                status=status.HTTP_503_SERVICE_UNAVAILABLE,
            )

        return Response(
            {'status': 'ok', 'database': 'ok'},
            status=status.HTTP_200_OK,
        )


class DashboardSummaryView(APIView):
    """
    GET /api/dashboard/ -> Indicadores reales de la intranet filtrados por rol.
    No devuelve datos ficticios.
    """

    permission_classes = [EsEmpleadoIntranet]

    def get(self, request):
        user = request.user
        es_admin = bool(getattr(user, 'rol', None) in ('superadmin', 'admin') or user.is_staff or user.is_superuser)

        indicadores = {
            'productos_total': Producto.objects.count(),
            'productos_activos': Producto.objects.filter(estado=Producto.Estado.ACTIVO).count(),
            'servicios_total': Servicio.objects.count(),
            'servicios_activos': Servicio.objects.filter(estado=Servicio.Estado.ACTIVO).count(),
            'empleados_total': Empleado.objects.count(),
            'empleados_activos': Empleado.objects.filter(estado_laboral=Empleado.EstadoLaboral.ACTIVO).count(),
            'clientes_total': Cliente.objects.count(),
            'clientes_activos': Cliente.objects.filter(estado=Cliente.Estado.ACTIVO).count(),
            'sectores_activos': SectorEmpresarial.objects.filter(activo=True).count(),
        }
        if es_admin:
            indicadores['usuarios_activos'] = Usuario.objects.filter(is_active=True, esta_activo=True).count()
            indicadores['cuentas_bloqueadas'] = Usuario.objects.filter(locked_until__gt=timezone.now()).count()

        logs_qs = AuditLog.objects.all() if es_admin else AuditLog.objects.filter(usuario=user)
        actividades_recientes = [
            {
                'id': log.id,
                'actor_email': log.actor_email or 'sistema',
                'accion': log.accion,
                'recurso': log.recurso,
                'recurso_id': log.recurso_id,
                'resultado': log.resultado,
                'fecha': log.fecha.isoformat(),
            }
            for log in logs_qs[:10]
        ]

        notificaciones = []
        if not user.email_verificado:
            notificaciones.append({
                'id': 'email-pendiente',
                'nivel': 'advertencia',
                'titulo': 'Correo pendiente de verificación',
                'mensaje': 'Tu correo corporativo aún figura como pendiente de verificación.',
            })
        if es_admin and not user.mfa_habilitado:
            notificaciones.append({
                'id': 'mfa-recomendado',
                'nivel': 'seguridad',
                'titulo': 'MFA recomendado para administradores',
                'mensaje': 'Se recomienda habilitar autenticación multifactor en cuentas administrativas.',
            })
        if es_admin and indicadores.get('cuentas_bloqueadas', 0) > 0:
            notificaciones.append({
                'id': 'cuentas-bloqueadas',
                'nivel': 'alerta',
                'titulo': 'Cuentas bloqueadas temporalmente',
                'mensaje': f"Hay {indicadores['cuentas_bloqueadas']} cuenta(s) bloqueada(s) por intentos fallidos.",
            })
        productos_borrador = Producto.objects.filter(estado=Producto.Estado.BORRADOR).count()
        if productos_borrador > 0:
            notificaciones.append({
                'id': 'productos-borrador',
                'nivel': 'info',
                'titulo': 'Productos en borrador',
                'mensaje': f'Existen {productos_borrador} producto(s) en estado borrador pendientes de revisión.',
            })

        return Response(
            {
                'indicadores': indicadores,
                'actividades_recientes': actividades_recientes,
                'notificaciones': notificaciones,
            },
            status=status.HTTP_200_OK,
        )
