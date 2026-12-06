from django.urls import path
from rest_framework_simplejwt.views import TokenRefreshView

from .views import (
    CambiarPasswordView,
    LoginView,
    LogoutView,
    PerfilUsuarioView,
    UsuarioActividadView,
    UsuarioDetailView,
    UsuarioListView,
    UsuarioRevocarSesionesView,
)

app_name = 'accounts'

urlpatterns = [
    # Autenticación JWT
    path('login/', LoginView.as_view(), name='login'),
    path('logout/', LogoutView.as_view(), name='logout'),
    path('token/refresh/', TokenRefreshView.as_view(), name='token-refresh'),

    # Perfil del usuario autenticado
    path('perfil/', PerfilUsuarioView.as_view(), name='perfil-usuario'),
    path('cambiar-password/', CambiarPasswordView.as_view(), name='cambiar-password'),

    # Gestión de usuarios (solo administradores)
    path('usuarios/', UsuarioListView.as_view(), name='usuario-list'),
    path('usuarios/<int:pk>/', UsuarioDetailView.as_view(), name='usuario-detail'),
    path('usuarios/<int:pk>/revocar-sesiones/', UsuarioRevocarSesionesView.as_view(), name='usuario-revocar-sesiones'),
    path('usuarios/<int:pk>/actividad/', UsuarioActividadView.as_view(), name='usuario-actividad'),
]
