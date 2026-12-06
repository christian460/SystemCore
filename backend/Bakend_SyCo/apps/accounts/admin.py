from django.contrib import admin
from django.contrib.auth.admin import UserAdmin
from .models import Usuario


@admin.register(Usuario)
class UsuarioAdmin(UserAdmin):
    list_display = ('email', 'first_name', 'last_name', 'rol', 'is_active', 'esta_activo')
    list_filter = ('rol', 'is_active', 'esta_activo', 'email_verificado')
    search_fields = ('email', 'first_name', 'last_name')
    ordering = ('-fecha_creacion',)

    fieldsets = UserAdmin.fieldsets + (
        (
            'Información Adicional',
            {'fields': ('telefono', 'foto_perfil', 'rol', 'esta_activo', 'email_verificado')},
        ),
    )

