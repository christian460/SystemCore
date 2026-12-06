from typing import Any

from .models import AuditLog, ClasificacionDato

SENSITIVE_KEYS = {
    'password',
    'password_actual',
    'password_nuevo',
    'password_confirmar',
    'token',
    'access',
    'refresh',
    'secret',
    'authorization',
    'cookie',
    'ws_token',
}


def _sanitize_detail(data: Any) -> Any:
    """Elimina recursivamente claves sensibles para nunca registrar secretos en auditoría."""
    if isinstance(data, dict):
        sanitized = {}
        for k, v in data.items():
            key_lower = str(k).lower()
            if any(sens in key_lower for sens in SENSITIVE_KEYS):
                sanitized[str(k)] = '[REDACTED]'
            else:
                sanitized[str(k)] = _sanitize_detail(v)
        return sanitized
    if isinstance(data, list):
        return [_sanitize_detail(item) for item in data[:50]]
    if isinstance(data, str) and len(data) > 500:
        return data[:500] + '...'
    return data


def _extract_client_ip(request) -> str | None:
    if not request:
        return None
    xff = request.META.get('HTTP_X_FORWARDED_FOR')
    if xff:
        return xff.split(',')[0].strip()
    return request.META.get('REMOTE_ADDR')


def registrar_auditoria(
    *,
    accion: str,
    recurso: str,
    recurso_id: str | int = '',
    resultado: str = AuditLog.Resultado.EXITO,
    clasificacion: str = ClasificacionDato.INTERNO,
    request=None,
    usuario=None,
    actor_email: str = '',
    detalle: dict | None = None,
) -> AuditLog:
    """Crea un registro de auditoría inmutable y sanitizado."""
    actor = usuario
    if actor is None and request is not None and getattr(request, 'user', None) is not None:
        if request.user.is_authenticated:
            actor = request.user

    email_final = actor_email or (getattr(actor, 'email', '') if actor else '')
    user_agent = ''
    if request is not None:
        user_agent = str(request.META.get('HTTP_USER_AGENT', ''))[:255]

    return AuditLog.objects.create(
        usuario=actor if getattr(actor, 'pk', None) else None,
        actor_email=email_final[:254],
        accion=accion[:60],
        recurso=recurso[:60],
        recurso_id=str(recurso_id)[:64] if recurso_id is not None else '',
        resultado=resultado,
        clasificacion_dato=clasificacion,
        ip_origen=_extract_client_ip(request),
        user_agent=user_agent,
        detalle=_sanitize_detail(detalle or {}),
    )
