import csv
from django.http import HttpResponse
from rest_framework import generics
from rest_framework.views import APIView

from apps.audit.models import AuditLog, ClasificacionDato
from apps.audit.services import registrar_auditoria
from apps.common.pagination import StandardResultsSetPagination
from apps.common.permissions import EsAdmin
from apps.common.security import sanitize_csv_cell

from .serializers import AuditLogSerializer


def _filtrar_audit_queryset(request):
    qs = AuditLog.objects.select_related('usuario').all()
    accion = request.query_params.get('accion')
    recurso = request.query_params.get('recurso')
    resultado = request.query_params.get('resultado')
    usuario_id = request.query_params.get('usuario_id')

    if accion:
        qs = qs.filter(accion__icontains=accion.strip())
    if recurso:
        qs = qs.filter(recurso__icontains=recurso.strip())
    if resultado:
        qs = qs.filter(resultado=resultado.strip())
    if usuario_id and usuario_id.isdigit():
        qs = qs.filter(usuario_id=int(usuario_id))
    return qs


class AuditLogListView(generics.ListAPIView):
    """GET /api/audit/logs/ -> Consulta paginada de registros de auditoría (solo Admin/Superadmin)."""

    permission_classes = [EsAdmin]
    serializer_class = AuditLogSerializer
    pagination_class = StandardResultsSetPagination

    def get_queryset(self):
        return _filtrar_audit_queryset(self.request)


class AuditLogExportCsvView(APIView):
    """GET /api/audit/logs/export/ -> Exporta logs filtrados en CSV y registra la exportación."""

    permission_classes = [EsAdmin]

    def get(self, request):
        qs = _filtrar_audit_queryset(request)[:1000]
        registrar_auditoria(
            request=request,
            accion='EXPORT',
            recurso='audit_log',
            resultado=AuditLog.Resultado.EXITO,
            clasificacion=ClasificacionDato.RESTRINGIDO,
            detalle={'formato': 'csv', 'max_rows': 1000},
        )

        response = HttpResponse(content_type='text/csv; charset=utf-8')
        response['Content-Disposition'] = 'attachment; filename="auditoria_systemcore.csv"'
        response['X-Content-Type-Options'] = 'nosniff'

        writer = csv.writer(response)
        writer.writerow(['ID', 'Fecha', 'Actor', 'Acción', 'Recurso', 'ID Recurso', 'Resultado', 'Clasificación', 'IP'])
        for log in qs:
            writer.writerow([
                log.id,
                log.fecha.isoformat(),
                sanitize_csv_cell(log.actor_email or 'sistema'),
                sanitize_csv_cell(log.accion),
                sanitize_csv_cell(log.recurso),
                sanitize_csv_cell(log.recurso_id),
                sanitize_csv_cell(log.resultado),
                sanitize_csv_cell(log.clasificacion_dato),
                sanitize_csv_cell(log.ip_origen or ''),
            ])
        return response
