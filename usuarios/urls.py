from django.urls import path

from . import views

app_name = "usuarios"

urlpatterns = [
    path("", views.inicio, name="inicio"),
    path("registro/", views.registro, name="registro"),
    path("login/", views.LoginRolView.as_view(), name="login"),
    path("logout/", views.CerrarSesionView.as_view(), name="logout"),
    # Rutas de ejemplo para pruebas del decorador rol_requerido (T08).
    path("ejemplo/admin/", views.vista_ejemplo_admin, name="ejemplo_admin"),
    path("ejemplo/restaurante/", views.vista_ejemplo_restaurante, name="ejemplo_restaurante"),
]
