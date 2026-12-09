from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.urls import include, path

urlpatterns = [
    path('admin/', admin.site.urls),
    path('api/', include('apps.common.urls')),
    path('api/auth/', include('apps.accounts.api.urls')),
    path('api/audit/', include('apps.audit.api.urls')),
    path('api/employees/', include('apps.employees.api.urls')),
    path('api/catalog/', include('apps.catalog.api.urls')),
    path('api/clients/', include('apps.clients.api.urls')),
    path('api/sectors/', include('apps.sectors.api.urls')),
    path('api/integrations/', include('apps.integrations.api.urls')),
    path('api/inquiries/', include('apps.inquiries.api.urls')),
    path('api/systems/', include('apps.systems.api.urls')),
    path('api/analytics/', include('apps.analytics.api.urls')),
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
    urlpatterns += static(settings.STATIC_URL, document_root=settings.STATIC_ROOT)
