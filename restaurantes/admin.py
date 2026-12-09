from django.contrib import admin

from .models import Establecimiento


@admin.register(Establecimiento)
class EstablecimientoAdmin(admin.ModelAdmin):
    list_display = ("nombre", "propietario", "estado", "creado_en")
    list_filter = ("estado",)
    search_fields = ("nombre", "propietario__username")
    readonly_fields = ("creado_en", "actualizado_en")
