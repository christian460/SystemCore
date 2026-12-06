from django.contrib import admin

from .models import (
    CategoriaProducto,
    CategoriaServicio,
    Producto,
    ProductoHistorial,
    Servicio,
    ServicioHistorial,
)

admin.site.register(CategoriaProducto)
admin.site.register(CategoriaServicio)
admin.site.register(Producto)
admin.site.register(ProductoHistorial)
admin.site.register(Servicio)
admin.site.register(ServicioHistorial)
