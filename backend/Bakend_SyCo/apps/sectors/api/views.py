from rest_framework import generics

from apps.audit.services import registrar_auditoria
from apps.common.permissions import EsAdmin, EsEmpleadoIntranet
from apps.sectors.models import SectorEmpresarial

from .serializers import SectorEmpresarialSerializer


class SectorListView(generics.ListAPIView):
    permission_classes = [EsEmpleadoIntranet]
    serializer_class = SectorEmpresarialSerializer
    queryset = SectorEmpresarial.objects.all()


class SectorDetailView(generics.RetrieveUpdateAPIView):
    serializer_class = SectorEmpresarialSerializer
    queryset = SectorEmpresarial.objects.all()
    lookup_field = 'slug'

    def get_permissions(self):
        return [EsEmpleadoIntranet()] if self.request.method == 'GET' else [EsAdmin()]

    def perform_update(self, serializer):
        sector = serializer.save()
        registrar_auditoria(
            request=self.request,
            accion='UPDATE',
            recurso='sector',
            recurso_id=sector.slug,
            detalle={'campos': list(serializer.validated_data.keys())},
        )
