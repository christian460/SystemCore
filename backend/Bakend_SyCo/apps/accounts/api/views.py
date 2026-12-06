from rest_framework import generics, status
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework_simplejwt.exceptions import TokenError
from rest_framework_simplejwt.views import TokenObtainPairView

from apps.accounts.selectors import listar_usuarios_activos, obtener_usuario_por_id
from apps.accounts.services import (
    actualizar_perfil,
    actualizar_usuario_admin,
    cambiar_password,
    cerrar_sesion,
    desactivar_usuario,
)
from apps.common.pagination import StandardResultsSetPagination
from apps.common.permissions import EsAdmin, EsUsuarioActivo

from .serializers import (
    CambiarPasswordSerializer,
    LoginSerializer,
    PerfilUpdateSerializer,
    UsuarioAdminUpdateSerializer,
    UsuarioResumenSerializer,
    UsuarioSerializer,
)


class PerfilUsuarioView(APIView):
    """
    GET /api/auth/perfil/ -> Retorna el perfil del usuario autenticado
    PUT /api/auth/perfil/ -> Actualiza los datos del usuario autenticado
    """

    permission_classes = [IsAuthenticated, EsUsuarioActivo]

    def get(self, request):
        serializer = UsuarioSerializer(request.user)
        return Response(serializer.data, status=status.HTTP_200_OK)

    def put(self, request):
        serializer = PerfilUpdateSerializer(
            request.user,
            data=request.data,
            partial=True,
        )
        serializer.is_valid(raise_exception=True)
        usuario = actualizar_perfil(request.user, serializer.validated_data)
        return Response(UsuarioSerializer(usuario).data, status=status.HTTP_200_OK)


class CambiarPasswordView(APIView):
    """
    POST /api/auth/cambiar-password/ -> Cambia la contraseña y revoca sesiones activas
    """

    permission_classes = [IsAuthenticated, EsUsuarioActivo]

    def post(self, request):
        serializer = CambiarPasswordSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        cambiar_password(
            usuario=request.user,
            password_actual=serializer.validated_data['password_actual'],
            password_nuevo=serializer.validated_data['password_nuevo'],
        )
        return Response(
            {'mensaje': 'Contraseña actualizada correctamente.'},
            status=status.HTTP_200_OK,
        )


class UsuarioListView(generics.ListAPIView):
    """
    GET /api/auth/usuarios/ -> Lista paginada de usuarios activos (solo administradores)
    """

    permission_classes = [EsAdmin]
    serializer_class = UsuarioResumenSerializer
    pagination_class = StandardResultsSetPagination

    def get_queryset(self):
        return listar_usuarios_activos()


class UsuarioDetailView(APIView):
    """
    GET    /api/auth/usuarios/<id>/ -> Detalle de un usuario (solo admin)
    PUT    /api/auth/usuarios/<id>/ -> Actualiza un usuario (solo admin)
    DELETE /api/auth/usuarios/<id>/ -> Desactiva un usuario (soft delete, solo admin)
    """

    permission_classes = [EsAdmin]

    def _get_or_404(self, pk: int):
        return obtener_usuario_por_id(pk)

    def get(self, request, pk: int):
        usuario = self._get_or_404(pk)
        if not usuario:
            return Response(
                {'error': 'Usuario no encontrado.'},
                status=status.HTTP_404_NOT_FOUND,
            )
        return Response(UsuarioSerializer(usuario).data, status=status.HTTP_200_OK)

    def put(self, request, pk: int):
        usuario = self._get_or_404(pk)
        if not usuario:
            return Response(
                {'error': 'Usuario no encontrado.'},
                status=status.HTTP_404_NOT_FOUND,
            )
        serializer = UsuarioAdminUpdateSerializer(
            usuario,
            data=request.data,
            partial=True,
        )
        serializer.is_valid(raise_exception=True)
        actualizado = actualizar_usuario_admin(usuario, serializer.validated_data)
        return Response(UsuarioSerializer(actualizado).data, status=status.HTTP_200_OK)

    def delete(self, request, pk: int):
        usuario = self._get_or_404(pk)
        if not usuario:
            return Response(
                {'error': 'Usuario no encontrado.'},
                status=status.HTTP_404_NOT_FOUND,
            )
        desactivar_usuario(usuario)
        return Response(status=status.HTTP_204_NO_CONTENT)


class LoginView(TokenObtainPairView):
    """
    POST /api/auth/login/ -> Retorna access y refresh token + perfil del usuario
    """

    serializer_class = LoginSerializer


class LogoutView(APIView):
    """
    POST /api/auth/logout/ -> Invalida el refresh token (cierre de sesión)
    """

    permission_classes = [IsAuthenticated]

    def post(self, request):
        refresh_token = request.data.get('refresh')
        try:
            cerrar_sesion(refresh_token)
            return Response(
                {'mensaje': 'Sesión cerrada correctamente.'},
                status=status.HTTP_200_OK,
            )
        except TokenError:
            return Response(
                {'error': 'Token inválido o expirado.'},
                status=status.HTTP_400_BAD_REQUEST,
            )

