from django.urls import path

from .views import MoodleResumenView

app_name = 'integrations'

urlpatterns = [
    path('moodle/', MoodleResumenView.as_view(), name='moodle-resumen'),
]
