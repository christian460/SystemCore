from datetime import timedelta

from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError as DjangoValidationError
from django.db import transaction
from django.utils import timezone
from rest_framework.exceptions import PermissionDenied, ValidationError
from rest_framework_simplejwt.token_blacklist.models import BlacklistedToken, OutstandingToken
from rest_framework_simplejwt.tokens import RefreshToken

from .models import Usuario

MAX_FAILED_LOGIN_ATTEMPTS = 5
LOCKOUT_MINUTES = 15


def es_superadmin(usuario: Usuario) -> bool:
    return bool(usuario and (usuario.rol == Usuario.Rol.SUPERADMIN or usuario.is_superuser))


def registrar_ultimo_acceso(usuario: Usuario) -> None:
    """Actualiza la marca temporal del último inicio de sesión y reinicia intentos fallidos."""
    usuario.ultimo_acceso = timezone.now()
    usuario.failed_login_attempts = 0
    usuario.locked_until = None
    usuario.save(update_fields=['ultimo_acceso', 'failed_login_attempts', 'locked_until'])


def registrar_intento_fallido_login(email: str) -> None:
    """Incrementa el contador de intentos fallidos y bloquea temporalmente tras 5 fallos."""
    if not email:
        return
    usuario = Usuario.objects.filter(email__iexact=email.strip()).first()
    if not usuario:
        return
    intentos = (usuario.failed_login_attempts or 0) + 1
    usuario.failed_login_attempts = intentos
    if intentos >= MAX_FAILED_LOGIN_ATTEMPTS:
        usuario.locked_until = timezone.now() + timedelta(minutes=LOCKOUT_MINUTES)
    usuario.save(update_fields=['failed_login_attempts', 'locked_until'])


def _revocar_tokens_usuario(usuario: Usuario) -> int:
    """Coloca en blacklist todos los refresh tokens pendientes del usuario y retorna la cantidad."""
    tokens = OutstandingToken.objects.filter(user=usuario)
    revocados = 0
    for token in tokens:
        _, created = BlacklistedToken.objects.get_or_create(token=token)
        if created:
            revocados += 1
    return revocados


def revocar_sesiones_usuario(usuario: Usuario) -> int:
    """Revoca todas las sesiones activas (refresh tokens) de un usuario."""
    return _revocar_tokens_usuario(usuario)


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
def crear_usuario_admin(actor: Usuario, validated_data: dict, password: str) -> Usuario:
    """Crea una nueva cuenta de usuario aplicando controles contra elevación de privilegios."""
    rol_solicitado = validated_data.get('rol', Usuario.Rol.EMPLEADO)
    if rol_solicitado == Usuario.Rol.SUPERADMIN and not es_superadmin(actor):
        raise PermissionDenied('Solo un Superadministrador puede crear otro Superadministrador.')

    usuario = Usuario(**validated_data)
    try:
        validate_password(password, user=usuario)
    except DjangoValidationError as exc:
        raise ValidationError({'password': list(exc.messages)}) from exc

    usuario.set_password(password)
    if rol_solicitado == Usuario.Rol.SUPERADMIN:
        usuario.is_staff = True
    usuario.save()
    return usuario


@transaction.atomic
def actualizar_usuario_admin(
    usuario: Usuario,
    validated_data: dict,
    actor: Usuario | None = None,
) -> Usuario:
    """Actualiza datos de usuario desde administración con control anti-elevación."""
    if actor is not None and not es_superadmin(actor):
        if usuario.rol == Usuario.Rol.SUPERADMIN or usuario.is_superuser:
            raise PermissionDenied('Solo un Superadministrador puede modificar a un Superadministrador.')
        if validated_data.get('rol') == Usuario.Rol.SUPERADMIN:
            raise PermissionDenied('No tienes privilegios para asignar el rol de Superadministrador.')

    if actor is not None and actor.pk == usuario.pk:
        if validated_data.get('is_active') is False or validated_data.get('esta_activo') is False:
            raise ValidationError({'esta_activo': 'No puedes desactivar tu propia cuenta.'})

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
def desactivar_usuario(usuario: Usuario, actor: Usuario | None = None) -> Usuario:
    """Desactiva de forma segura la cuenta (soft delete) y revoca sus tokens."""
    if actor is not None:
        if actor.pk == usuario.pk:
            raise ValidationError({'detail': 'No puedes desactivar tu propia cuenta.'})
        if (usuario.rol == Usuario.Rol.SUPERADMIN or usuario.is_superuser) and not es_superadmin(actor):
            raise PermissionDenied('Solo un Superadministrador puede desactivar a un Superadministrador.')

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
