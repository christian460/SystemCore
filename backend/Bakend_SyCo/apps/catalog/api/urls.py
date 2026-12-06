from django.urls import path

from .views import (
    CategoriaProductoListCreateView,
    CategoriaServicioListCreateView,
    ProductoDetailView,
    ProductoHistorialListView,
    ProductoListCreateView,
    ServicioDetailView,
    ServicioHistorialListView,
    ServicioListCreateView,
)

app_name = 'catalog'

urlpatterns = [
    path('categorias-productos/', CategoriaProductoListCreateView.as_view(), name='cat-producto-list'),
    path('categorias-servicios/', CategoriaServicioListCreateView.as_view(), name='cat-servicio-list'),
    path('productos/', ProductoListCreateView.as_view(), name='producto-list'),
    path('productos/<int:pk>/', ProductoDetailView.as_view(), name='producto-detail'),
    path('productos/<int:pk>/historial/', ProductoHistorialListView.as_view(), name='producto-historial'),
    path('servicios/', ServicioListCreateView.as_view(), name='servicio-list'),
    path('servicios/<int:pk>/', ServicioDetailView.as_view(), name='servicio-detail'),
    path('servicios/<int:pk>/historial/', ServicioHistorialListView.as_view(), name='servicio-historial'),
]
