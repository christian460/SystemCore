from rest_framework import serializers

from apps.inquiries.models import SolicitudHistorial, SolicitudInformacion


class SolicitudPublicaCreateSerializer(serializers.ModelSerializer):
    class Meta:
        model = SolicitudInformacion
        fields = [
            'id',
            'nombre_solicitante',
            'correo_solicitante',
            'telefono',
            'asunto',
            'mensaje',
            'tipo_solicitud',
            'sector_slug',
            'producto',
            'servicio',
        ]
        read_only_fields = ['id']


class SolicitudAdminSerializer(serializers.ModelSerializer):
    responsable_email = serializers.CharField(source='responsable.email', read_only=True, default='')
    producto_nombre = serializers.CharField(source='producto.nombre', read_only=True, default='')
    servicio_nombre = serializers.CharField(source='servicio.nombre', read_only=True, default='')

    class Meta:
        model = SolicitudInformacion
        fields = [
            'id',
            'nombre_solicitante',
            'correo_solicitante',
            'telefono',
            'asunto',
            'mensaje',
            'tipo_solicitud',
            'sector_slug',
            'producto',
            'producto_nombre',
            'servicio',
            'servicio_nombre',
            'estado',
            'responsable',
            'responsable_email',
            'observaciones',
            'clasificacion_dato',
            'fecha_creacion',
            'fecha_actualizacion',
        ]
        read_only_fields = ['id', 'fecha_creacion', 'fecha_actualizacion']


class SolicitudHistorialSerializer(serializers.ModelSerializer):
    usuario_email = serializers.CharField(source='usuario.email', read_only=True, default='sistema')

    class Meta:
        model = SolicitudHistorial
        fields = ['id', 'accion', 'usuario_email', 'estado_anterior', 'estado_nuevo', 'observacion', 'fecha']
