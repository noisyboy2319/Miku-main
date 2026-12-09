from django.contrib import admin
from django.contrib.auth.admin import UserAdmin

from .models import Usuario


@admin.register(Usuario)
class UsuarioAdmin(UserAdmin):
    """Administración del modelo de usuario de MIKU.

    El acceso al panel administrativo de Django se controla con `is_staff` /
    `is_superuser` (comportamiento por defecto de Django, heredado de
    `AbstractUser`), y es independiente del campo `rol`. El `rol` se muestra y
    se edita aquí únicamente como dato del usuario.
    """

    # Añade el campo `rol` al formulario de edición (no al de alta, donde toma
    # el valor por defecto CLIENTE del modelo).
    fieldsets = UserAdmin.fieldsets + (
        ("MIKU", {"fields": ("rol",)}),
    )
    list_display = ("username", "email", "rol", "is_staff", "is_active")
    list_filter = ("rol", "is_staff", "is_superuser", "is_active")
    search_fields = ("username", "email")
