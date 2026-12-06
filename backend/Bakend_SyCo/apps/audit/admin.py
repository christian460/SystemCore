from django.contrib import admin

from .models import AuditLog


@admin.register(AuditLog)
class AuditLogAdmin(admin.ModelAdmin):
    list_display = ('fecha', 'actor_email', 'accion', 'recurso', 'recurso_id', 'resultado', 'ip_origen')
    list_filter = ('resultado', 'accion', 'recurso', 'clasificacion_dato')
    search_fields = ('actor_email', 'accion', 'recurso', 'recurso_id', 'ip_origen')
    readonly_fields = [f.name for f in AuditLog._meta.fields]
    ordering = ('-fecha',)

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False
