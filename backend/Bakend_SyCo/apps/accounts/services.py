from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError as DjangoValidationError
from django.db import transaction
from django.utils import timezone
from rest_framework.exceptions import ValidationError
from rest_framework_simplejwt.token_blacklist.models import BlacklistedToken, OutstandingToken
from rest_framework_simplejwt.tokens import RefreshToken

from .models import Usuario


def registrar_ultimo_acceso(usuario: Usuario) -> None:
    """Actualiza la marca temporal del último inicio de sesión."""
    usuario.ultimo_acceso = timezone.now()
    usuario.save(update_fields=['ultimo_acceso'])


def _revocar_tokens_usuario(usuario: Usuario) -> None:
    """Coloca en blacklist todos los refresh tokens pendientes del usuario."""
    tokens = OutstandingToken.objects.filter(user=usuario)
    for token in tokens:
        BlacklistedToken.objects.get_or_create(token=token)


@transaction.atomic
def actualizar_perfil(usuario: Usuario, validated_data: dict) -> Usuario:
    """
    Actualiza los datos del perfil propio.
    Si el usuario modifica su correo, reinicia `email_verificado` a False.
    """
    nuevo_email = validated_data.get('email')
    email_cambiado = (
        nuevo_email is not None
        and nuevo_email.strip().lower() != usuario.email.strip().lower()
    )

    for campo, valor in validated_data.items():
        setattr(usuario, campo, valor)

    if email_cambiado:
        usuario.email_verificado = False

    usuario.save()
    return usuario


@transaction.atomic
def cambiar_password(usuario: Usuario, password_actual: str, password_nuevo: str) -> None:
    """
    Valida y actualiza la contraseña del usuario, revocando sesiones activas.
    """
    if not usuario.check_password(password_actual):
        raise ValidationError({'password_actual': 'La contraseña actual es incorrecta.'})

    try:
        validate_password(password_nuevo, user=usuario)
    except DjangoValidationError as exc:
        raise ValidationError({'password_nuevo': list(exc.messages)}) from exc

    usuario.set_password(password_nuevo)
    usuario.save(update_fields=['password'])
    _revocar_tokens_usuario(usuario)


@transaction.atomic
def actualizar_usuario_admin(usuario: Usuario, validated_data: dict) -> Usuario:
    """Actualiza datos de usuario desde administración (incluyendo rol y estado)."""
    nuevo_email = validated_data.get('email')
    email_cambiado = (
        nuevo_email is not None
        and nuevo_email.strip().lower() != usuario.email.strip().lower()
        and 'email_verificado' not in validated_data
    )

    for campo, valor in validated_data.items():
        setattr(usuario, campo, valor)

    if email_cambiado:
        usuario.email_verificado = False

    usuario.save()
    if not usuario.is_active:
        _revocar_tokens_usuario(usuario)
    return usuario


@transaction.atomic
def desactivar_usuario(usuario: Usuario) -> Usuario:
    """Desactiva de forma segura la cuenta (soft delete) y revoca sus tokens."""
    usuario.is_active = False
    usuario.esta_activo = False
    usuario.save(update_fields=['is_active', 'esta_activo'])
    _revocar_tokens_usuario(usuario)
    return usuario


def cerrar_sesion(refresh_token: str) -> None:
    """Invalida un refresh token agregándolo a la blacklist."""
    if not refresh_token:
        raise ValidationError({'refresh': 'Se requiere el refresh token.'})
    token = RefreshToken(refresh_token)
    token.blacklist()

