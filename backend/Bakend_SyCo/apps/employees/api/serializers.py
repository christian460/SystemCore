from rest_framework import serializers

from apps.employees.models import Area, Departamento, Empleado


class AreaSerializer(serializers.ModelSerializer):
    class Meta:
        model = Area
        fields = ['id', 'codigo', 'nombre', 'descripcion', 'activa', 'fecha_creacion']
        read_only_fields = ['id', 'fecha_creacion']


class DepartamentoSerializer(serializers.ModelSerializer):
    area_nombre = serializers.CharField(source='area.nombre', read_only=True)

    class Meta:
        model = Departamento
        fields = ['id', 'area', 'area_nombre', 'codigo', 'nombre', 'activo', 'fecha_creacion']
        read_only_fields = ['id', 'fecha_creacion']


class EmpleadoLaboralSerializer(serializers.ModelSerializer):
    """Información laboral interna (excluye datos personales restringidos)."""

    area_nombre = serializers.CharField(source='area.nombre', read_only=True)
    departamento_nombre = serializers.CharField(source='departamento.nombre', read_only=True)
    tiene_cuenta_intranet = serializers.SerializerMethodField()

    class Meta:
        model = Empleado
        fields = [
            'id',
            'codigo_empleado',
            'nombres',
            'apellidos',
            'correo_corporativo',
            'area',
            'area_nombre',
            'departamento',
            'departamento_nombre',
            'cargo',
            'tipo_contrato',
            'estado_laboral',
            'fecha_ingreso',
            'fecha_cese',
            'usuario',
            'tiene_cuenta_intranet',
            'fecha_creacion',
            'fecha_actualizacion',
        ]
        read_only_fields = ['id', 'fecha_creacion', 'fecha_actualizacion']

    def get_tiene_cuenta_intranet(self, obj: Empleado) -> bool:
        return obj.usuario_id is not None


class EmpleadoPersonalSerializer(serializers.ModelSerializer):
    """Datos personales restringidos de acceso exclusivo para Administración."""

    nombre_completo = serializers.SerializerMethodField()

    class Meta:
        model = Empleado
        fields = [
            'id',
            'codigo_empleado',
            'nombre_completo',
            'documento_identidad',
            'telefono_personal',
            'direccion_personal',
            'contacto_emergencia',
            'clasificacion_dato',
        ]
        read_only_fields = ['id', 'codigo_empleado', 'nombre_completo', 'clasificacion_dato']

    def get_nombre_completo(self, obj: Empleado) -> str:
        return f'{obj.nombres} {obj.apellidos}'.strip()
