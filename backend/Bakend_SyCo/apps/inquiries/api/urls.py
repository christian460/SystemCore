from django.urls import path

from .views import (
    SolicitudDetailView,
    SolicitudHistorialListView,
    SolicitudListView,
    SolicitudPublicaCreateView,
)

app_name = 'inquiries'

urlpatterns = [
    path('public/', SolicitudPublicaCreateView.as_view(), name='solicitud-publica'),
    path('solicitudes/', SolicitudListView.as_view(), name='solicitud-list'),
    path('solicitudes/<int:pk>/', SolicitudDetailView.as_view(), name='solicitud-detail'),
    path('solicitudes/<int:pk>/historial/', SolicitudHistorialListView.as_view(), name='solicitud-historial'),
]
