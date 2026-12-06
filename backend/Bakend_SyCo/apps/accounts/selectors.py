from django.db.models import QuerySet
from .models import Usuario


def listar_usuarios_activos() -> QuerySet[Usuario]:
    """Retorna usuarios activos ordenados del más reciente al más antiguo."""
    return Usuario.objects.filter(is_active=True, esta_activo=True).order_by('-fecha_creacion')


def obtener_usuario_por_id(pk: int) -> Usuario | None:
    """Busca un usuario por clave primaria sin filtrar por estado activo."""
    return Usuario.objects.filter(pk=pk).first()

