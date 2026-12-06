from django.urls import path

from .views import (
    AreaListCreateView,
    DepartamentoListCreateView,
    EmpleadoDatosPersonalesView,
    EmpleadoDetailView,
    EmpleadoListCreateView,
)

app_name = 'employees'

urlpatterns = [
    path('areas/', AreaListCreateView.as_view(), name='area-list'),
    path('departamentos/', DepartamentoListCreateView.as_view(), name='departamento-list'),
    path('empleados/', EmpleadoListCreateView.as_view(), name='empleado-list'),
    path('empleados/<int:pk>/', EmpleadoDetailView.as_view(), name='empleado-detail'),
    path(
        'empleados/<int:pk>/datos-personales/',
        EmpleadoDatosPersonalesView.as_view(),
        name='empleado-datos-personales',
    ),
]
