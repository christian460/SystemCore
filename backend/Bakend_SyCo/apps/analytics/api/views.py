import hashlib
from datetime import datetime, timedelta

from django.conf import settings
from django.db.models import Count
from django.db.models.functions import TruncDate
from django.utils import timezone
from rest_framework import serializers, status
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.throttling import AnonRateThrottle
from rest_framework.views import APIView

from apps.analytics.models import EventoWeb
from apps.common.permissions import EsGerencia
from apps.inquiries.models import SolicitudInformacion


class EventoWebTrackSerializer(serializers.Serializer):
    tipo_evento = serializers.ChoiceField(choices=EventoWeb.TipoEvento.choices)
    ruta = serializers.CharField(max_length=180)
    detalle = serializers.CharField(max_length=120, required=False, allow_blank=True, default='')


def _generar_visitor_hash(request) -> str:
    """Hash anónimo diario (no reversible) para estimar visitantes únicos sin almacenar IP."""
    xff = request.META.get('HTTP_X_FORWARDED_FOR', '')
    ip = xff.split(',')[0].strip() if xff else (request.META.get('REMOTE_ADDR') or 'unknown')
    ua = request.META.get('HTTP_USER_AGENT', '')[:120]
    day_salt = timezone.localdate().isoformat()
    raw = f'{ip}|{ua}|{day_salt}|{settings.SECRET_KEY[:16]}'
    return hashlib.sha256(raw.encode('utf-8')).hexdigest()


class TrackEventoWebView(APIView):
    """POST /api/analytics/track/ -> Registra un evento web anónimo."""

    permission_classes = [AllowAny]
    authentication_classes = []
    throttle_classes = [AnonRateThrottle]

    def post(self, request):
        serializer = EventoWebTrackSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        EventoWeb.objects.create(
            tipo_evento=serializer.validated_data['tipo_evento'],
            ruta=serializer.validated_data['ruta'].strip()[:180],
            detalle=serializer.validated_data.get('detalle', '').strip()[:120],
            visitor_hash=_generar_visitor_hash(request),
        )
        return Response({'ok': True}, status=status.HTTP_201_CREATED)


class AnalyticsResumenView(APIView):
    """
    GET /api/analytics/resumen/?fecha_inicio=YYYY-MM-DD&fecha_fin=YYYY-MM-DD
    Retorna métricas reales, estimaciones anónimas y aclaración de métricas no disponibles.
    """

    permission_classes = [EsGerencia]

    def get(self, request):
        hoy = timezone.localdate()
        fecha_fin_str = request.query_params.get('fecha_fin')
        fecha_inicio_str = request.query_params.get('fecha_inicio')

        try:
            fecha_fin = datetime.strptime(fecha_fin_str, '%Y-%m-%d').date() if fecha_fin_str else hoy
        except ValueError:
            fecha_fin = hoy
        try:
            fecha_inicio = (
                datetime.strptime(fecha_inicio_str, '%Y-%m-%d').date()
                if fecha_inicio_str
                else (fecha_fin - timedelta(days=13))
            )
        except ValueError:
            fecha_inicio = fecha_fin - timedelta(days=13)

        eventos = EventoWeb.objects.filter(fecha__date__gte=fecha_inicio, fecha__date__lte=fecha_fin)
        visitas_qs = eventos.filter(tipo_evento=EventoWeb.TipoEvento.PAGEVIEW)

        total_visitas = visitas_qs.count()
        hashes_visita = visitas_qs.values('visitor_hash').annotate(c=Count('id'))
        visitantes_unicos_estimados = hashes_visita.count()
        visitantes_recurrentes_estimados = sum(1 for h in hashes_visita if h['c'] > 1)

        interacciones = eventos.filter(tipo_evento=EventoWeb.TipoEvento.INTERACTION).count()
        clics_redes = eventos.filter(tipo_evento=EventoWeb.TipoEvento.SOCIAL_CLICK).count()
        formularios_enviados = eventos.filter(tipo_evento=EventoWeb.TipoEvento.FORM_SUBMIT).count()
        solicitudes_recibidas = SolicitudInformacion.objects.filter(
            fecha_creacion__date__gte=fecha_inicio,
            fecha_creacion__date__lte=fecha_fin,
        ).count()

        paginas_mas_visitadas = list(
            visitas_qs.values('ruta').annotate(visitas=Count('id')).order_by('-visitas')[:6]
        )
        redes_detalle = list(
            eventos.filter(tipo_evento=EventoWeb.TipoEvento.SOCIAL_CLICK)
            .values('detalle')
            .annotate(clics=Count('id'))
            .order_by('-clics')
        )
        evolucion_raw = (
            visitas_qs.annotate(dia=TruncDate('fecha'))
            .values('dia')
            .annotate(visitas=Count('id'))
            .order_by('dia')
        )
        evolucion_diaria = [
            {'fecha': row['dia'].isoformat(), 'visitas': row['visitas']} for row in evolucion_raw
        ]

        return Response(
            {
                'periodo': {'fecha_inicio': fecha_inicio.isoformat(), 'fecha_fin': fecha_fin.isoformat()},
                'metricas_reales': {
                    'total_visitas': total_visitas,
                    'interacciones': interacciones,
                    'clics_redes': clics_redes,
                    'formularios_enviados': formularios_enviados,
                    'solicitudes_recibidas': solicitudes_recibidas,
                },
                'estimaciones': {
                    'visitantes_unicos_estimados': visitantes_unicos_estimados,
                    'visitantes_recurrentes_estimados': visitantes_recurrentes_estimados,
                    'criterio': 'Calculado mediante hash anónimo diario (sin cookies ni IP almacenada).',
                },
                'no_disponibles': [
                    'Tiempo promedio de permanencia por sesión (requiere heartbeat continuo).',
                    'Identidad individual de visitantes (excluido por privacidad - Ley 29733).',
                ],
                'paginas_mas_visitadas': paginas_mas_visitadas,
                'redes_detalle': redes_detalle,
                'evolucion_diaria': evolucion_diaria,
            },
            status=status.HTTP_200_OK,
        )
