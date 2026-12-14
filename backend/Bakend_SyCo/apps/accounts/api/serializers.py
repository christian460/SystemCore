from django.utils import timezone
from rest_framework import serializers
from rest_framework.exceptions import AuthenticationFailed
from rest_framework_simplejwt.serializers import TokenObtainPairSerializer

from apps.accounts.models import Usuario
from apps.accounts.services import registrar_intento_fallido_login, registrar_ultimo_acceso
from apps.audit.models import AuditLog, ClasificacionDato
from apps.audit.services import registrar_auditoria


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
            'mfa_habilitado',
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


class UsuarioAdminCreateSerializer(serializers.ModelSerializer):
    """Serializer para creación administrativa de cuentas de usuario."""

    password = serializers.CharField(write_only=True, min_length=8)

    class Meta:
        model = Usuario
        fields = [
            'username',
            'email',
            'password',
            'first_name',
            'last_name',
            'telefono',
            'rol',
            'is_active',
            'esta_activo',
            'email_verificado',
            'mfa_habilitado',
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
            'mfa_habilitado',
        ]


class UsuarioResumenSerializer(serializers.ModelSerializer):
    """Serializer reducido para listados administrativos."""

    nombre_completo = serializers.SerializerMethodField()

    class Meta:
        model = Usuario
        fields = [
            'id',
            'username',
            'nombre_completo',
            'email',
            'rol',
            'is_active',
            'esta_activo',
            'mfa_habilitado',
            'ultimo_acceso',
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


class SolicitarRecuperacionPasswordSerializer(serializers.Serializer):
    """Serializer para solicitar recuperación de contraseña por correo."""

    email = serializers.EmailField()


class ConfirmarRestablecimientoPasswordSerializer(serializers.Serializer):
    """Serializer para confirmar el restablecimiento con token de un solo uso."""

    uid = serializers.CharField(write_only=True)
    token = serializers.CharField(write_only=True)
    password_nuevo = serializers.CharField(write_only=True, min_length=8)
    password_confirmar = serializers.CharField(write_only=True, min_length=8)

    def validate(self, data):
        if data['password_nuevo'] != data['password_confirmar']:
            raise serializers.ValidationError(
                {'password_confirmar': 'Las contraseñas no coinciden.'}
            )
        return data


class LoginSerializer(TokenObtainPairSerializer):
    """Serializer personalizado de login con protección anti fuerza bruta y auditoría."""

    def validate(self, attrs):
        request = self.context.get('request')
        email_intento = (attrs.get('email') or '').strip().lower()

        usuario_existente = Usuario.objects.filter(email__iexact=email_intento).first()
        if usuario_existente and usuario_existente.locked_until:
            if usuario_existente.locked_until > timezone.now():
                registrar_auditoria(
                    request=request,
                    usuario=usuario_existente,
                    actor_email=email_intento,
                    accion='LOGIN_FAIL',
                    recurso='auth',
                    recurso_id=usuario_existente.pk,
                    resultado=AuditLog.Resultado.DENEGADO,
                    clasificacion=ClasificacionDato.RESTRINGIDO,
                    detalle={'motivo': 'cuenta_bloqueada_temporalmente'},
                )
                raise AuthenticationFailed(
                    'Cuenta bloqueada temporalmente por múltiples intentos fallidos. Intente más tarde.'
                )

        try:
            data = super().validate(attrs)
        except Exception:
            registrar_intento_fallido_login(email_intento)
            registrar_auditoria(
                request=request,
                usuario=usuario_existente,
                actor_email=email_intento,
                accion='LOGIN_FAIL',
                recurso='auth',
                recurso_id=usuario_existente.pk if usuario_existente else '',
                resultado=AuditLog.Resultado.DENEGADO,
                clasificacion=ClasificacionDato.RESTRINGIDO,
                detalle={'motivo': 'credenciales_invalidas'},
            )
            raise

        if not self.user.is_active or not self.user.esta_activo:
            registrar_auditoria(
                request=request,
                usuario=self.user,
                accion='LOGIN_FAIL',
                recurso='auth',
                recurso_id=self.user.pk,
                resultado=AuditLog.Resultado.DENEGADO,
                clasificacion=ClasificacionDato.RESTRINGIDO,
                detalle={'motivo': 'cuenta_desactivada'},
            )
            raise AuthenticationFailed('Esta cuenta de usuario está desactivada.')

        registrar_ultimo_acceso(self.user)
        registrar_auditoria(
            request=request,
            usuario=self.user,
            accion='LOGIN_OK',
            recurso='auth',
            recurso_id=self.user.pk,
            resultado=AuditLog.Resultado.EXITO,
            clasificacion=ClasificacionDato.RESTRINGIDO,
            detalle={'rol': self.user.rol},
        )
        data['usuario'] = UsuarioSerializer(self.user).data
        return data
