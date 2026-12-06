from django.contrib import admin

from .models import Area, Departamento, Empleado


@admin.register(Area)
class AreaAdmin(admin.ModelAdmin):
    list_display = ('codigo', 'nombre', 'activa')
    search_fields = ('codigo', 'nombre')


@admin.register(Departamento)
class DepartamentoAdmin(admin.ModelAdmin):
    list_display = ('codigo', 'nombre', 'area', 'activo')
    list_filter = ('area', 'activo')
    search_fields = ('codigo', 'nombre')


@admin.register(Empleado)
class EmpleadoAdmin(admin.ModelAdmin):
    list_display = ('codigo_empleado', 'nombres', 'apellidos', 'area', 'cargo', 'estado_laboral')
    list_filter = ('estado_laboral', 'area', 'tipo_contrato')
    search_fields = ('codigo_empleado', 'nombres', 'apellidos', 'correo_corporativo')
