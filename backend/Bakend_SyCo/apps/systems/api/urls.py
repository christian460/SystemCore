from django.urls import path

from .views import SistemaAccederView, SistemaDetailView, SistemaListCreateView

app_name = 'systems'

urlpatterns = [
    path('sistemas/', SistemaListCreateView.as_view(), name='sistema-list'),
    path('sistemas/<int:pk>/', SistemaDetailView.as_view(), name='sistema-detail'),
    path('sistemas/<int:pk>/acceder/', SistemaAccederView.as_view(), name='sistema-acceder'),
]
