from rest_framework import status
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.audit.models import AuditLog, ClasificacionDato
from apps.audit.services import registrar_auditoria
from apps.common.permissions import EsEmpleadoIntranet
from apps.integrations.moodle_client import consultar_estado_y_cursos_moodle


class MoodleResumenView(APIView):
    """
    GET /api/integrations/moodle/ -> Consulta segura de estado y cursos en Moodle.
    """

    permission_classes = [EsEmpleadoIntranet]

    def get(self, request):
        data = consultar_estado_y_cursos_moodle()
        registrar_auditoria(
            request=request,
            accion='MOODLE_QUERY',
            recurso='moodle',
            resultado=AuditLog.Resultado.EXITO if data.get('conectado') else AuditLog.Resultado.ERROR,
            clasificacion=ClasificacionDato.INTERNO,
            detalle={'configurado': data.get('configurado'), 'cursos_count': len(data.get('cursos', []))},
        )
        return Response(data, status=status.HTTP_200_OK)
