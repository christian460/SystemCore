from django.urls import path

from .views import AuditLogExportCsvView, AuditLogListView

app_name = 'audit'

urlpatterns = [
    path('logs/', AuditLogListView.as_view(), name='audit-log-list'),
    path('logs/export/', AuditLogExportCsvView.as_view(), name='audit-log-export'),
]
