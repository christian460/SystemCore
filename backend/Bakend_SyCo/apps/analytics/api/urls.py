from django.urls import path

from .views import AnalyticsResumenView, TrackEventoWebView

app_name = 'analytics'

urlpatterns = [
    path('track/', TrackEventoWebView.as_view(), name='track-evento'),
    path('resumen/', AnalyticsResumenView.as_view(), name='analytics-resumen'),
]
