from django.db.models import Q
from django.utils import timezone
from rest_framework import generics, status
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.audit.models import ClasificacionDato
from apps.audit.services import registrar_auditoria
from apps.common.pagination import StandardResultsSetPagination
from apps.common.permissions import EsAdmin, EsEmpleadoIntranet, EsGestor
from apps.employees.models import Area, Departamento, Empleado

from .serializers import (
    AreaSerializer,
    DepartamentoSerializer,
    EmpleadoLaboralSerializer,
    EmpleadoPersonalSerializer,
)


class AreaListCreateView(generics.ListCreateAPIView):
    queryset = Area.objects.all()
    serializer_class = AreaSerializer
    pagination_class = StandardResultsSetPagination

    def get_permissions(self):
        if self.request.method == 'GET':
            return [EsEmpleadoIntranet()]
        return [EsAdmin()]

    def perform_create(self, serializer):
        area = serializer.save()
        registrar_auditoria(
            request=self.request,
            accion='CREATE',
            recurso='area',
            recurso_id=area.pk,
            detalle={'nombre': area.nombre},
        )


class DepartamentoListCreateView(generics.ListCreateAPIView):
    serializer_class = DepartamentoSerializer
    pagination_class = StandardResultsSetPagination

    def get_permissions(self):
        if self.request.method == 'GET':
            return [EsEmpleadoIntranet()]
        return [EsAdmin()]

    def get_queryset(self):
        qs = Departamento.objects.select_related('area').all()
        area_id = self.request.query_params.get('area')
        if area_id and area_id.isdigit():
            qs = qs.filter(area_id=int(area_id))
        return qs

    def perform_create(self, serializer):
        dept = serializer.save()
        registrar_auditoria(
            request=self.request,
            accion='CREATE',
            recurso='departamento',
            recurso_id=dept.pk,
            detalle={'nombre': dept.nombre},
        )


class EmpleadoListCreateView(generics.ListCreateAPIView):
    serializer_class = EmpleadoLaboralSerializer
    pagination_class = StandardResultsSetPagination

    def get_permissions(self):
        if self.request.method == 'GET':
            return [EsEmpleadoIntranet()]
        return [EsGestor()]

    def get_queryset(self):
        qs = Empleado.objects.select_related('area', 'departamento', 'usuario').all()
        estado = self.request.query_params.get('estado')
        area_id = self.request.query_params.get('area')
        q = self.request.query_params.get('q')
        if estado:
            qs = qs.filter(estado_laboral=estado.strip())
        if area_id and area_id.isdigit():
            qs = qs.filter(area_id=int(area_id))
        if q:
            term = q.strip()
            qs = qs.filter(
                Q(codigo_empleado__icontains=term)
                | Q(nombres__icontains=term)
                | Q(apellidos__icontains=term)
                | Q(cargo__icontains=term)
            )
        return qs

    def perform_create(self, serializer):
        emp = serializer.save()
        registrar_auditoria(
            request=self.request,
            accion='CREATE',
            recurso='empleado',
            recurso_id=emp.pk,
            clasificacion=ClasificacionDato.CONFIDENCIAL,
            detalle={'codigo': emp.codigo_empleado},
        )


class EmpleadoDetailView(generics.RetrieveUpdateDestroyAPIView):
    queryset = Empleado.objects.select_related('area', 'departamento', 'usuario').all()
    serializer_class = EmpleadoLaboralSerializer

    def get_permissions(self):
        if self.request.method == 'GET':
            return [EsEmpleadoIntranet()]
        if self.request.method == 'DELETE':
            return [EsAdmin()]
        return [EsGestor()]

    def perform_update(self, serializer):
        emp = serializer.save()
        registrar_auditoria(
            request=self.request,
            accion='UPDATE',
            recurso='empleado',
            recurso_id=emp.pk,
            clasificacion=ClasificacionDato.CONFIDENCIAL,
            detalle={'campos': list(serializer.validated_data.keys())},
        )

    def perform_destroy(self, instance):
        instance.estado_laboral = Empleado.EstadoLaboral.CESADO
        if not instance.fecha_cese:
            instance.fecha_cese = timezone.now().date()
        instance.save(update_fields=['estado_laboral', 'fecha_cese'])
        registrar_auditoria(
            request=self.request,
            accion='DELETE',
            recurso='empleado',
            recurso_id=instance.pk,
            clasificacion=ClasificacionDato.CONFIDENCIAL,
            detalle={'codigo': instance.codigo_empleado, 'motivo': 'cese_logico'},
        )


class EmpleadoDatosPersonalesView(APIView):
    """
    GET / PUT /api/employees/empleados/<id>/datos-personales/
    Acceso estrictamente restringido a Administración con auditoría obligatoria.
    """

    permission_classes = [EsAdmin]

    def get(self, request, pk: int):
        emp = Empleado.objects.filter(pk=pk).first()
        if not emp:
            return Response({'error': 'Empleado no encontrado.'}, status=status.HTTP_404_NOT_FOUND)
        registrar_auditoria(
            request=request,
            accion='READ_RESTRICTED',
            recurso='empleado_datos_personales',
            recurso_id=emp.pk,
            clasificacion=ClasificacionDato.RESTRINGIDO,
        )
        return Response(EmpleadoPersonalSerializer(emp).data, status=status.HTTP_200_OK)

    def put(self, request, pk: int):
        emp = Empleado.objects.filter(pk=pk).first()
        if not emp:
            return Response({'error': 'Empleado no encontrado.'}, status=status.HTTP_404_NOT_FOUND)
        serializer = EmpleadoPersonalSerializer(emp, data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        serializer.save()
        registrar_auditoria(
            request=request,
            accion='UPDATE_RESTRICTED',
            recurso='empleado_datos_personales',
            recurso_id=emp.pk,
            clasificacion=ClasificacionDato.RESTRINGIDO,
            detalle={'campos': list(serializer.validated_data.keys())},
        )
        return Response(serializer.data, status=status.HTTP_200_OK)
