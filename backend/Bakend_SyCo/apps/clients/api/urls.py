from django.urls import path

from .views import (
    ClienteDetailView,
    ClienteHistorialListCreateView,
    ClienteListCreateView,
)

app_name = 'clients'

urlpatterns = [
    path('clientes/', ClienteListCreateView.as_view(), name='cliente-list'),
    path('clientes/<int:pk>/', ClienteDetailView.as_view(), name='cliente-detail'),
    path(
        'clientes/<int:pk>/historial/',
        ClienteHistorialListCreateView.as_view(),
        name='cliente-historial',
    ),
]
