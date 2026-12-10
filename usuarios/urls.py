from django.contrib.auth import views as auth_views
from django.urls import path, reverse_lazy

from . import views
from .forms import NuevaPasswordForm, RecuperarPasswordForm

app_name = "usuarios"

urlpatterns = [
    path("", views.inicio, name="inicio"),
    path("registro/", views.registro, name="registro"),
    path("login/", views.LoginRolView.as_view(), name="login"),
    path("logout/", views.CerrarSesionView.as_view(), name="logout"),
    # Recuperación de contraseña por correo (vistas de Django con plantillas de MIKU).
    path(
        "recuperar/",
        auth_views.PasswordResetView.as_view(
            template_name="usuarios/recuperar.html",
            form_class=RecuperarPasswordForm,
            email_template_name="usuarios/email_recuperar.txt",
            subject_template_name="usuarios/email_recuperar_asunto.txt",
            success_url=reverse_lazy("usuarios:recuperar_enviado"),
        ),
        name="recuperar",
    ),
    path(
        "recuperar/enviado/",
        auth_views.PasswordResetDoneView.as_view(template_name="usuarios/recuperar_enviado.html"),
        name="recuperar_enviado",
    ),
    path(
        "recuperar/<uidb64>/<token>/",
        auth_views.PasswordResetConfirmView.as_view(
            template_name="usuarios/recuperar_confirmar.html",
            form_class=NuevaPasswordForm,
            success_url=reverse_lazy("usuarios:recuperar_completo"),
        ),
        name="recuperar_confirmar",
    ),
    path(
        "recuperar/completo/",
        auth_views.PasswordResetCompleteView.as_view(template_name="usuarios/recuperar_completo.html"),
        name="recuperar_completo",
    ),
    # Rutas de ejemplo para pruebas del decorador rol_requerido (T08).
    path("ejemplo/admin/", views.vista_ejemplo_admin, name="ejemplo_admin"),
    path("ejemplo/restaurante/", views.vista_ejemplo_restaurante, name="ejemplo_restaurante"),
]
