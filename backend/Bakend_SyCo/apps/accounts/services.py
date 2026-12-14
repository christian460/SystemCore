from datetime import timedelta

from django.conf import settings
from django.contrib.auth.password_validation import validate_password
from django.contrib.auth.tokens import default_token_generator
from django.core.exceptions import ValidationError as DjangoValidationError
from django.core.mail import send_mail
from django.db import transaction
from django.utils import timezone
from django.utils.encoding import force_bytes, force_str
from django.utils.http import urlsafe_base64_decode, urlsafe_base64_encode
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


def validar_alcance_restablecimiento(actor: Usuario, objetivo: Usuario) -> None:
    """
    Aplica RBAC estricto y protección especial de cuentas administrativas:
    - Superadministrador: puede restablecer contraseñas de empleados, gestores, gerencia y admin.
    - Administrador: solo puede restablecer contraseñas de empleados y gestores.
    - Ningún usuario puede restablecer por esta vía su propia cuenta ni otra cuenta superadmin.
    """
    if actor.pk == objetivo.pk:
        raise ValidationError({'detail': 'Usa la opción de Mi Perfil para cambiar tu propia contraseña.'})
    if not objetivo.is_active or not objetivo.esta_activo:
        raise ValidationError({'detail': 'La cuenta destino está desactivada.'})

    if es_superadmin(actor):
        if es_superadmin(objetivo):
            raise PermissionDenied('Las cuentas de Superadministrador están protegidas contra restablecimiento por terceros.')
        return

    if getattr(actor, 'rol', None) == Usuario.Rol.ADMIN or actor.is_staff:
        if objetivo.rol not in (Usuario.Rol.EMPLEADO, Usuario.Rol.GESTOR) or objetivo.is_staff or objetivo.is_superuser:
            raise PermissionDenied('Un Administrador solo puede restablecer contraseñas de empleados o gestores.')
        return

    raise PermissionDenied('No tienes privilegios para restablecer contraseñas de otros usuarios.')


def _enviar_enlace_restablecimiento(objetivo: Usuario, contexto_texto: str) -> None:
    """Genera token de un solo uso con expiración y envía el enlace por correo."""
    uid = urlsafe_base64_encode(force_bytes(objetivo.pk))
    token = default_token_generator.make_token(objetivo)
    frontend_url = getattr(settings, 'FRONTEND_URL', 'http://localhost:3000').rstrip('/')
    enlace = f'{frontend_url}/restablecer-password?uid={uid}&token={token}'

    cuerpo = (
        f'Hola {objetivo.get_full_name() or objetivo.username},\n\n'
        f'{contexto_texto}\n'
        f'Ingresa al siguiente enlace de un solo uso (expira en {settings.PASSWORD_RESET_TIMEOUT // 60} minutos):\n\n'
        f'{enlace}\n\n'
        'Si no reconoces esta operación, ignora este mensaje o comunícate con soporte.\n'
    )
    send_mail(
        subject='Restablecimiento de contraseña - Intranet SystemCore',
        message=cuerpo,
        from_email=getattr(settings, 'DEFAULT_FROM_EMAIL', 'no-reply@systemcore.pe'),
        recipient_list=[objetivo.email],
        fail_silently=False,
    )


def solicitar_restablecimiento_password_admin(actor: Usuario, objetivo: Usuario) -> None:
    """
    Genera un token de un solo uso con expiración (PASSWORD_RESET_TIMEOUT)
    y envía el enlace seguro por correo sin exponer credenciales ni tokens.
    """
    validar_alcance_restablecimiento(actor, objetivo)
    _enviar_enlace_restablecimiento(
        objetivo,
        'Un administrador autorizado de SystemCore ha solicitado el restablecimiento de tu contraseña.',
    )


def solicitar_recuperacion_password(email: str) -> Usuario | None:
    """
    Autogestión «¿Olvidaste tu contraseña?».
    Solo envía el correo si existe un usuario activo; nunca revela si el correo existe.
    """
    correo_normalizado = (email or '').strip().lower()
    if not correo_normalizado:
        return None
    usuario = Usuario.objects.filter(
        email__iexact=correo_normalizado,
        is_active=True,
        esta_activo=True,
    ).first()
    if not usuario:
        return None

    _enviar_enlace_restablecimiento(
        usuario,
        'Recibimos una solicitud para restablecer la contraseña de tu cuenta en SystemCore.',
    )
    return usuario


@transaction.atomic
def confirmar_restablecimiento_password(
    *,
    uidb64: str,
    token: str,
    password_nuevo: str,
) -> Usuario:
    """
    Valida el token de un solo uso, actualiza la contraseña con el hasher de Django,
    revoca sesiones/tokens anteriores y notifica al usuario por correo.
    """
    try:
        uid = force_str(urlsafe_base64_decode(uidb64))
        usuario = Usuario.objects.filter(pk=uid).first()
    except (TypeError, ValueError, OverflowError):
        usuario = None

    if not usuario or not usuario.is_active or not usuario.esta_activo:
        raise ValidationError({'token': 'El enlace de restablecimiento es inválido o ha expirado.'})

    if not default_token_generator.check_token(usuario, token):
        raise ValidationError({'token': 'El enlace de restablecimiento es inválido o ya fue utilizado.'})

    try:
        validate_password(password_nuevo, user=usuario)
    except DjangoValidationError as exc:
        raise ValidationError({'password_nuevo': list(exc.messages)}) from exc

    usuario.set_password(password_nuevo)
    usuario.failed_login_attempts = 0
    usuario.locked_until = None
    usuario.save(update_fields=['password', 'failed_login_attempts', 'locked_until'])

    _revocar_tokens_usuario(usuario)

    send_mail(
        subject='Tu contraseña ha sido restablecida - Intranet SystemCore',
        message=(
            f'Hola {usuario.get_full_name() or usuario.username},\n\n'
            'Tu contraseña de acceso a la Intranet SystemCore fue restablecida correctamente '
            'y todas tus sesiones anteriores fueron cerradas por seguridad.\n'
            'Si no realizaste este cambio, contacta de inmediato con administración.\n'
        ),
        from_email=getattr(settings, 'DEFAULT_FROM_EMAIL', 'no-reply@systemcore.pe'),
        recipient_list=[usuario.email],
        fail_silently=True,
    )
    return usuario
