from rest_framework import serializers

from apps.audit.models import AuditLog


class AuditLogSerializer(serializers.ModelSerializer):
    class Meta:
        model = AuditLog
        fields = [
            'id',
            'usuario',
            'actor_email',
            'accion',
            'recurso',
            'recurso_id',
            'resultado',
            'clasificacion_dato',
            'ip_origen',
            'detalle',
            'fecha',
        ]
        read_only_fields = fields
