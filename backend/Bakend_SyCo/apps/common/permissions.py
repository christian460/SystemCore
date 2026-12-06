from rest_framework.permissions import BasePermission


def _usuario_activo(user) -> bool:
    return bool(
        user
        and user.is_authenticated
        and getattr(user, 'is_active', False)
        and getattr(user, 'esta_activo', True)
    )


class EsAdmin(BasePermission):
    """Permite acceso a administradores por rol ('admin') o flags de Django (is_staff/is_superuser)."""

    message = 'Se requieren privilegios de administrador.'

    def has_permission(self, request, view):
        user = request.user
        if not _usuario_activo(user):
            return False
        return bool(
            getattr(user, 'rol', None) == 'admin'
            or user.is_staff
            or user.is_superuser
        )


class EsGestor(BasePermission):
    """Permite acceso a gestores y administradores activos."""

    message = 'Se requieren privilegios de gestor o administrador.'

    def has_permission(self, request, view):
        user = request.user
        if not _usuario_activo(user):
            return False
        return bool(
            getattr(user, 'rol', None) in ('admin', 'gestor')
            or user.is_staff
            or user.is_superuser
        )


class EsUsuarioActivo(BasePermission):
    """Exige usuario autenticado y activo tanto en is_active como en esta_activo."""

    message = 'La cuenta de usuario está desactivada.'

    def has_permission(self, request, view):
        return _usuario_activo(request.user)

