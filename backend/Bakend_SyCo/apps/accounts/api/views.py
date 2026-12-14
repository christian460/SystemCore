from rest_framework import generics, status
from rest_framework.exceptions import PermissionDenied
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.throttling import ScopedRateThrottle
from rest_framework.views import APIView
from rest_framework_simplejwt.exceptions import TokenError
from rest_framework_simplejwt.views import TokenObtainPairView

from apps.accounts.selectors import listar_usuarios_admin, obtener_usuario_por_id
from apps.accounts.services import (
    actualizar_perfil,
    actualizar_usuario_admin,
    cambiar_password,
    cerrar_sesion,
    confirmar_restablecimiento_password,
    crear_usuario_admin,
    desactivar_usuario,
    revocar_sesiones_usuario,
    solicitar_recuperacion_password,
    solicitar_restablecimiento_password_admin,
)
from apps.audit.api.serializers import AuditLogSerializer
from apps.audit.models import AuditLog, ClasificacionDato
from apps.audit.services import registrar_auditoria
from apps.common.pagination import StandardResultsSetPagination
from apps.common.permissions import EsAdmin, EsUsuarioActivo

from .serializers import (
    CambiarPasswordSerializer,
    ConfirmarRestablecimientoPasswordSerializer,
    LoginSerializer,
    PerfilUpdateSerializer,
    SolicitarRecuperacionPasswordSerializer,
    UsuarioAdminCreateSerializer,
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
        registrar_auditoria(
            request=request,
            accion='UPDATE',
            recurso='perfil',
            recurso_id=usuario.pk,
            clasificacion=ClasificacionDato.CONFIDENCIAL,
            detalle={'campos': list(serializer.validated_data.keys())},
        )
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
        registrar_auditoria(
            request=request,
            accion='PASSWORD_CHANGE',
            recurso='usuario',
            recurso_id=request.user.pk,
            clasificacion=ClasificacionDato.RESTRINGIDO,
        )
        return Response(
            {'mensaje': 'Contraseña actualizada correctamente.'},
            status=status.HTTP_200_OK,
        )


class UsuarioListView(generics.ListCreateAPIView):
    """
    GET  /api/auth/usuarios/ -> Lista paginada de usuarios (solo administradores)
    POST /api/auth/usuarios/ -> Crea una nueva cuenta de usuario (solo administradores)
    """

    permission_classes = [EsAdmin]
    pagination_class = StandardResultsSetPagination

    def get_serializer_class(self):
        if self.request.method == 'POST':
            return UsuarioAdminCreateSerializer
        return UsuarioResumenSerializer

    def get_queryset(self):
        return listar_usuarios_admin(
            rol=self.request.query_params.get('rol'),
            activo=self.request.query_params.get('activo'),
            q=self.request.query_params.get('q'),
        )

    def create(self, request, *args, **kwargs):
        serializer = UsuarioAdminCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = dict(serializer.validated_data)
        password = data.pop('password')
        usuario = crear_usuario_admin(request.user, data, password)
        registrar_auditoria(
            request=request,
            accion='USER_CREATE',
            recurso='usuario',
            recurso_id=usuario.pk,
            clasificacion=ClasificacionDato.CONFIDENCIAL,
            detalle={'email_creado': usuario.email, 'rol': usuario.rol},
        )
        return Response(UsuarioSerializer(usuario).data, status=status.HTTP_201_CREATED)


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
        rol_anterior = usuario.rol
        serializer = UsuarioAdminUpdateSerializer(
            usuario,
            data=request.data,
            partial=True,
        )
        serializer.is_valid(raise_exception=True)
        actualizado = actualizar_usuario_admin(
            usuario,
            serializer.validated_data,
            actor=request.user,
        )
        accion = 'ROLE_CHANGE' if 'rol' in serializer.validated_data and actualizado.rol != rol_anterior else 'USER_UPDATE'
        registrar_auditoria(
            request=request,
            accion=accion,
            recurso='usuario',
            recurso_id=actualizado.pk,
            clasificacion=ClasificacionDato.RESTRINGIDO,
            detalle={
                'campos': list(serializer.validated_data.keys()),
                'rol_anterior': rol_anterior,
                'rol_nuevo': actualizado.rol,
            },
        )
        return Response(UsuarioSerializer(actualizado).data, status=status.HTTP_200_OK)

    def delete(self, request, pk: int):
        usuario = self._get_or_404(pk)
        if not usuario:
            return Response(
                {'error': 'Usuario no encontrado.'},
                status=status.HTTP_404_NOT_FOUND,
            )
        desactivar_usuario(usuario, actor=request.user)
        registrar_auditoria(
            request=request,
            accion='USER_DEACTIVATE',
            recurso='usuario',
            recurso_id=usuario.pk,
            clasificacion=ClasificacionDato.RESTRINGIDO,
            detalle={'email_desactivado': usuario.email},
        )
        return Response(status=status.HTTP_204_NO_CONTENT)


class UsuarioRevocarSesionesView(APIView):
    """POST /api/auth/usuarios/<id>/revocar-sesiones/ -> Revoca todas las sesiones activas."""

    permission_classes = [EsAdmin]

    def post(self, request, pk: int):
        usuario = obtener_usuario_por_id(pk)
        if not usuario:
            return Response({'error': 'Usuario no encontrado.'}, status=status.HTTP_404_NOT_FOUND)
        cantidad = revocar_sesiones_usuario(usuario)
        registrar_auditoria(
            request=request,
            accion='SESSION_REVOKE',
            recurso='usuario',
            recurso_id=usuario.pk,
            clasificacion=ClasificacionDato.RESTRINGIDO,
            detalle={'tokens_revocados': cantidad},
        )
        return Response(
            {'mensaje': f'Sesiones revocadas correctamente ({cantidad} tokens).'},
            status=status.HTTP_200_OK,
        )


class UsuarioActividadView(generics.ListAPIView):
    """GET /api/auth/usuarios/<id>/actividad/ -> Consulta la actividad de auditoría de un usuario."""

    permission_classes = [EsAdmin]
    serializer_class = AuditLogSerializer
    pagination_class = StandardResultsSetPagination

    def get_queryset(self):
        return AuditLog.objects.filter(usuario_id=self.kwargs['pk']).order_by('-fecha')


class UsuarioRestablecerPasswordView(APIView):
    """
    POST /api/auth/usuarios/<id>/restablecer-password/
    Envía un enlace seguro de un solo uso al correo del empleado sin exponer tokens.
    """

    permission_classes = [EsAdmin]

    def post(self, request, pk: int):
        usuario = obtener_usuario_por_id(pk)
        if not usuario:
            return Response({'error': 'Usuario no encontrado.'}, status=status.HTTP_404_NOT_FOUND)
        try:
            solicitar_restablecimiento_password_admin(request.user, usuario)
        except PermissionDenied:
            registrar_auditoria(
                request=request,
                accion='PASSWORD_RESET_REQUEST',
                recurso='usuario',
                recurso_id=usuario.pk,
                resultado=AuditLog.Resultado.DENEGADO,
                clasificacion=ClasificacionDato.RESTRINGIDO,
                detalle={'motivo': 'alcance_insuficiente'},
            )
            raise

        registrar_auditoria(
            request=request,
            accion='PASSWORD_RESET_REQUEST',
            recurso='usuario',
            recurso_id=usuario.pk,
            resultado=AuditLog.Resultado.EXITO,
            clasificacion=ClasificacionDato.RESTRINGIDO,
            detalle={'email_destino': usuario.email},
        )
        return Response(
            {'mensaje': 'Se envió un enlace seguro de restablecimiento al correo registrado.'},
            status=status.HTTP_200_OK,
        )


class SolicitarRecuperacionPasswordView(APIView):
    """
    POST /api/auth/password-reset/request/
    Solicita recuperación por correo devolviendo siempre respuesta genérica
    para evitar enumeración de usuarios.
    """

    permission_classes = [AllowAny]
    authentication_classes = []
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = 'password_reset'

    def post(self, request):
        serializer = SolicitarRecuperacionPasswordSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        usuario = solicitar_recuperacion_password(serializer.validated_data['email'])
        if usuario:
            registrar_auditoria(
                request=request,
                usuario=usuario,
                actor_email=usuario.email,
                accion='PASSWORD_RESET_SELF_REQUEST',
                recurso='usuario',
                recurso_id=usuario.pk,
                resultado=AuditLog.Resultado.EXITO,
                clasificacion=ClasificacionDato.RESTRINGIDO,
            )
        return Response(
            {
                'mensaje': (
                    'Si el correo está registrado y activo, recibirás un enlace '
                    'para restablecer tu contraseña.'
                )
            },
            status=status.HTTP_200_OK,
        )


class ConfirmarRestablecimientoPasswordView(APIView):
    """
    POST /api/auth/password-reset/confirm/
    Valida token de un solo uso, actualiza la contraseña y revoca sesiones previas.
    """

    permission_classes = [AllowAny]
    authentication_classes = []
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = 'login'

    def post(self, request):
        serializer = ConfirmarRestablecimientoPasswordSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        usuario = confirmar_restablecimiento_password(
            uidb64=serializer.validated_data['uid'],
            token=serializer.validated_data['token'],
            password_nuevo=serializer.validated_data['password_nuevo'],
        )
        registrar_auditoria(
            request=request,
            usuario=usuario,
            actor_email=usuario.email,
            accion='PASSWORD_RESET_CONFIRM',
            recurso='usuario',
            recurso_id=usuario.pk,
            resultado=AuditLog.Resultado.EXITO,
            clasificacion=ClasificacionDato.RESTRINGIDO,
        )
        return Response(
            {'mensaje': 'Contraseña restablecida correctamente. Ya puedes iniciar sesión.'},
            status=status.HTTP_200_OK,
        )


class LoginView(TokenObtainPairView):
    """
    POST /api/auth/login/ -> Retorna access y refresh token + perfil del usuario
    """

    serializer_class = LoginSerializer
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = 'login'


class LogoutView(APIView):
    """
    POST /api/auth/logout/ -> Invalida el refresh token (cierre de sesión)
    """

    permission_classes = [IsAuthenticated]

    def post(self, request):
        refresh_token = request.data.get('refresh')
        try:
            cerrar_sesion(refresh_token)
        except TokenError:
            return Response(
                {'error': 'El refresh token es inválido o ya fue revocado.'},
                status=status.HTTP_400_BAD_REQUEST,
            )

        registrar_auditoria(
            request=request,
            accion='LOGOUT',
            recurso='auth',
            recurso_id=request.user.pk,
            clasificacion=ClasificacionDato.RESTRINGIDO,
        )
        return Response(
            {'mensaje': 'Sesión cerrada correctamente.'},
            status=status.HTTP_200_OK,
        )
