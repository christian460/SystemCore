from rest_framework import serializers

from apps.clients.models import Cliente, ClienteHistorialComercial


class ClienteSerializer(serializers.ModelSerializer):
    responsable_email = serializers.CharField(source='responsable.email', read_only=True, default='')

    class Meta:
        model = Cliente
        fields = [
            'id',
            'codigo',
            'razon_social',
            'tipo_cliente',
            'ruc_dni',
            'correo_contacto',
            'telefono_contacto',
            'direccion',
            'sector_principal',
            'estado',
            'responsable',
            'responsable_email',
            'clasificacion_dato',
            'fecha_registro',
            'fecha_actualizacion',
        ]
        read_only_fields = ['id', 'fecha_registro', 'fecha_actualizacion']


class ClienteHistorialComercialSerializer(serializers.ModelSerializer):
    registrado_por_email = serializers.CharField(source='registrado_por.email', read_only=True, default='sistema')

    class Meta:
        model = ClienteHistorialComercial
        fields = [
            'id',
            'cliente',
            'tipo_evento',
            'resumen',
            'detalle',
            'monto_referencial',
            'registrado_por_email',
            'fecha_evento',
        ]
        read_only_fields = ['id', 'cliente', 'registrado_por_email', 'fecha_evento']
