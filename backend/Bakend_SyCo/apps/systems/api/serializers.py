from rest_framework import serializers

from apps.systems.models import SistemaEmpresarial


class SistemaEmpresarialSerializer(serializers.ModelSerializer):
    class Meta:
        model = SistemaEmpresarial
        fields = [
            'id',
            'codigo',
            'nombre',
            'descripcion',
            'icono',
            'url',
            'categoria',
            'roles_autorizados',
            'usuarios_autorizados',
            'activo',
            'orden',
            'fecha_creacion',
            'fecha_actualizacion',
        ]
        read_only_fields = ['id', 'fecha_creacion', 'fecha_actualizacion']

    def validate_url(self, value: str) -> str:
        val = (value or '').strip()
        if not (val.startswith('https://') or val.startswith('http://') or val.startswith('/')):
            raise serializers.ValidationError('La URL debe iniciar con https://, http:// o /.')
        return val
