from django.contrib import admin

from .models import Plato


@admin.register(Plato)
class PlatoAdmin(admin.ModelAdmin):
    """Configuración del modelo Plato en el panel administrativo de Django.

    El acceso al panel sigue controlado por is_staff/is_superuser (módulo A);
    el campo `estado` del establecimiento no afecta la gestión desde el admin.
    """

    list_display = (
        "nombre",
        "establecimiento",
        "categoria",
        "precio",
        "disponible",
        "creado_en",
    )
    list_filter = ("categoria", "disponible")
    search_fields = ("nombre", "establecimiento__nombre")
    readonly_fields = ("creado_en", "actualizado_en")
