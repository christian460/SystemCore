from django.urls import path

from .views import SectorDetailView, SectorListView

app_name = 'sectors'

urlpatterns = [
    path('sectores/', SectorListView.as_view(), name='sector-list'),
    path('sectores/<slug:slug>/', SectorDetailView.as_view(), name='sector-detail'),
]
