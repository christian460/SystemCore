from django.contrib import admin

from .models import SolicitudHistorial, SolicitudInformacion

admin.site.register(SolicitudInformacion)
admin.site.register(SolicitudHistorial)
