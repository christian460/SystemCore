from rest_framework.permissions import BasePermission


def _usuario_activo(user) -> bool:
    return bool(
        user
        and user.is_authenticated
        and getattr(user, 'is_active', False)
        and getattr(user, 'esta_activo', True)
    )


class EsSuperAdmin(BasePermission):
    """Permite acceso exclusivo al Superadministrador."""

    message = 'Se requieren privilegios de superadministrador.'

    def has_permission(self, request, view):
        user = request.user
        if not _usuario_activo(user):
            return False
        return bool(getattr(user, 'rol', None) == 'superadmin' or user.is_superuser)


class EsAdmin(BasePermission):
    """Permite acceso a administradores ('superadmin', 'admin') o flags de Django (is_staff/is_superuser)."""

    message = 'Se requieren privilegios de administrador.'

    def has_permission(self, request, view):
        user = request.user
        if not _usuario_activo(user):
            return False
        return bool(
            getattr(user, 'rol', None) in ('superadmin', 'admin')
            or user.is_staff
            or user.is_superuser
        )


class EsGerencia(BasePermission):
    """Permite acceso a Gerencia, Administradores y Superadministradores activos."""

    message = 'Se requieren privilegios de gerencia o administración.'

    def has_permission(self, request, view):
        user = request.user
        if not _usuario_activo(user):
            return False
        return bool(
            getattr(user, 'rol', None) in ('superadmin', 'admin', 'gerencia')
            or user.is_staff
            or user.is_superuser
        )


class EsGestor(BasePermission):
    """Permite acceso a gestores, gerencia y administradores activos."""

    message = 'Se requieren privilegios de gestor, gerencia o administrador.'

    def has_permission(self, request, view):
        user = request.user
        if not _usuario_activo(user):
            return False
        return bool(
            getattr(user, 'rol', None) in ('superadmin', 'admin', 'gerencia', 'gestor')
            or user.is_staff
            or user.is_superuser
        )


class EsEmpleadoIntranet(BasePermission):
    """Permite acceso a personal interno autorizado en la intranet (excluye rol cliente)."""

    message = 'El acceso está restringido al personal interno autorizado.'

    def has_permission(self, request, view):
        user = request.user
        if not _usuario_activo(user):
            return False
        return bool(
            getattr(user, 'rol', None) in ('superadmin', 'admin', 'gerencia', 'gestor', 'empleado')
            or user.is_staff
            or user.is_superuser
        )


class EsUsuarioActivo(BasePermission):
    """Exige usuario autenticado y activo tanto en is_active como en esta_activo."""

    message = 'La cuenta de usuario está desactivada.'

    def has_permission(self, request, view):
        return _usuario_activo(request.user)

