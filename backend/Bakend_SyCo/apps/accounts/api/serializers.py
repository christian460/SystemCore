from rest_framework import serializers
from rest_framework.exceptions import AuthenticationFailed
from rest_framework_simplejwt.serializers import TokenObtainPairSerializer

from apps.accounts.models import Usuario
from apps.accounts.services import registrar_ultimo_acceso


class UsuarioSerializer(serializers.ModelSerializer):
    """
    Serializer completo de lectura/contrato unificado del usuario.
    Usado de forma consistente tanto en login como en perfil y administración.
    """

    nombre_completo = serializers.SerializerMethodField()

    class Meta:
        model = Usuario
        fields = [
            'id',
            'username',
            'email',
            'first_name',
            'last_name',
            'nombre_completo',
            'telefono',
            'foto_perfil',
            'rol',
            'is_active',
            'esta_activo',
            'email_verificado',
            'ultimo_acceso',
            'fecha_creacion',
            'fecha_actualizacion',
        ]
        read_only_fields = fields

    def get_nombre_completo(self, obj: Usuario) -> str:
        return obj.get_full_name()


class PerfilUpdateSerializer(serializers.ModelSerializer):
    """Serializer para que el usuario autenticado actualice sus propios datos."""

    class Meta:
        model = Usuario
        fields = [
            'username',
            'email',
            'first_name',
            'last_name',
            'telefono',
            'foto_perfil',
        ]


class UsuarioAdminUpdateSerializer(serializers.ModelSerializer):
    """Serializer para edición administrativa de usuarios (incluye rol y estado)."""

    class Meta:
        model = Usuario
        fields = [
            'username',
            'email',
            'first_name',
            'last_name',
            'telefono',
            'foto_perfil',
            'rol',
            'is_active',
            'esta_activo',
            'email_verificado',
        ]


class UsuarioResumenSerializer(serializers.ModelSerializer):
    """Serializer reducido para listados administrativos."""

    nombre_completo = serializers.SerializerMethodField()

    class Meta:
        model = Usuario
        fields = [
            'id',
            'nombre_completo',
            'email',
            'rol',
            'is_active',
            'esta_activo',
            'foto_perfil',
        ]
        read_only_fields = fields

    def get_nombre_completo(self, obj: Usuario) -> str:
        return obj.get_full_name()


class CambiarPasswordSerializer(serializers.Serializer):
    """Serializer de validación de entrada para cambio de contraseña."""

    password_actual = serializers.CharField(write_only=True)
    password_nuevo = serializers.CharField(write_only=True, min_length=8)
    password_confirmar = serializers.CharField(write_only=True, min_length=8)

    def validate(self, data):
        if data['password_nuevo'] != data['password_confirmar']:
            raise serializers.ValidationError(
                {'password_confirmar': 'Las contraseñas no coinciden.'}
            )
        return data


class LoginSerializer(TokenObtainPairSerializer):
    """Serializer personalizado de login que adjunta el perfil completo del usuario."""

    def validate(self, attrs):
        data = super().validate(attrs)

        if not self.user.is_active or not self.user.esta_activo:
            raise AuthenticationFailed('Esta cuenta de usuario está desactivada.')

        registrar_ultimo_acceso(self.user)
        data['usuario'] = UsuarioSerializer(self.user).data
        return data

