from django.urls import path
from .views import DashboardSummaryView, HealthCheckView

app_name = 'common'

urlpatterns = [
    path('health/', HealthCheckView.as_view(), name='health-check'),
    path('dashboard/', DashboardSummaryView.as_view(), name='dashboard-summary'),
]
