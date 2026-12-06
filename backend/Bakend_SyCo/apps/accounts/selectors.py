from django.db.models import Q, QuerySet
from .models import Usuario


def listar_usuarios_activos() -> QuerySet[Usuario]:
    """Retorna usuarios activos ordenados del más reciente al más antiguo."""
    return Usuario.objects.filter(is_active=True, esta_activo=True).order_by('-fecha_creacion')


def listar_usuarios_admin(
    *,
    rol: str | None = None,
    activo: str | None = None,
    q: str | None = None,
) -> QuerySet[Usuario]:
    """Listado administrativo con filtros opcionales por rol, estado o búsqueda."""
    qs = Usuario.objects.all().order_by('-fecha_creacion')
    if rol:
        qs = qs.filter(rol=rol.strip())
    if activo in ('true', '1', 'si'):
        qs = qs.filter(is_active=True, esta_activo=True)
    elif activo in ('false', '0', 'no'):
        qs = qs.filter(is_active=False)
    if q:
        term = q.strip()
        qs = qs.filter(
            Q(email__icontains=term)
            | Q(username__icontains=term)
            | Q(first_name__icontains=term)
            | Q(last_name__icontains=term)
        )
    return qs


def obtener_usuario_por_id(pk: int) -> Usuario | None:
    """Busca un usuario por clave primaria sin filtrar por estado activo."""
    return Usuario.objects.filter(pk=pk).first()
