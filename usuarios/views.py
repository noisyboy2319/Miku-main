from django.contrib.auth.decorators import login_required
from django.contrib.auth.views import LoginView, LogoutView
from django.http import HttpResponse
from django.shortcuts import render, redirect
from django.utils.http import url_has_allowed_host_and_scheme
from django.utils.decorators import method_decorator
from django.urls import reverse

from .decorators import rol_requerido
from .forms import LoginForm, RegistroForm
from .models import Usuario


def registro(request):
    """Vista de registro público (GET muestra formulario; POST lo procesa).

    Flujo (design.md § Architecture):
      formulario → validar → crear Usuario (nunca ADMIN) → redirigir a /login/.
    No inicia sesión automáticamente tras el registro.
    """
    if request.method == "POST":
        form = RegistroForm(request.POST)
        if form.is_valid():
            Usuario.objects.create_user(
                username=form.cleaned_data["username"],
                email=form.cleaned_data["email"],
                password=form.cleaned_data["password"],
                rol=form.cleaned_data["rol"],
            )
            return redirect("/login/")
    else:
        form = RegistroForm()

    return render(request, "usuarios/registro.html", {"form": form})


class LoginRolView(LoginView):
    """LoginView que redirige al destino correcto según el rol del usuario.

    Respeta el parámetro `next` cuando existe y es seguro.
    Si no hay `next`, redirige por rol:
      ADMIN       → panel de administración de MIKU
      RESTAURANTE → /restaurantes/mi-establecimiento/
      CLIENTE     → / (página de inicio)
    """

    template_name = "usuarios/login.html"
    authentication_form = LoginForm

    def get_success_url(self):
        # Respeta `next` si es seguro.
        next_url = self.request.POST.get(
            "next", self.request.GET.get("next", "")
        )
        if next_url and url_has_allowed_host_and_scheme(
            url=next_url,
            allowed_hosts={self.request.get_host()},
            require_https=self.request.is_secure(),
        ):
            return next_url

        rol = getattr(self.request.user, "rol", None)
        if rol == Usuario.Rol.ADMIN:
            # El rol ADMIN de MIKU usa el panel propio protegido por rol, no
            # el Django Admin interno (que requiere is_staff/is_superuser).
            return reverse("restaurantes:panel_administracion")
        if rol == Usuario.Rol.RESTAURANTE:
            return "/restaurantes/mi-establecimiento/"
        return "/"  # CLIENTE y cualquier otro caso


def inicio(request):
    """Página de bienvenida de MIKU (destino de CLIENTE tras el login)."""
    return render(request, "usuarios/inicio.html")


@method_decorator(login_required(login_url="/login/"), name="dispatch")
class CerrarSesionView(LogoutView):
    """Cierre de sesión: solo POST, solo usuarios autenticados.

    - GET → 405 Method Not Allowed (design.md: logout por POST, anti-CSRF).
    - POST sin sesión activa → login_required redirige a /login/.
    - POST con sesión activa → cierra sesión y redirige a LOGOUT_REDIRECT_URL ("/").
    """

    http_method_names = ["post"]  # GET devuelve 405 en todas las versiones de Django.


# ---------------------------------------------------------------------------
# Vistas de ejemplo para pruebas del decorador rol_requerido (T08).
# No forman parte de la interfaz de usuario de MIKU.
# ---------------------------------------------------------------------------

@rol_requerido("ADMIN")
def vista_ejemplo_admin(request):
    """Ruta de ejemplo accesible solo por rol ADMIN. Usada en TC-14..TC-17."""
    return HttpResponse("ok-admin")


@rol_requerido("RESTAURANTE")
def vista_ejemplo_restaurante(request):
    """Ruta de ejemplo accesible solo por rol RESTAURANTE. Usada en TC-14..TC-15."""
    return HttpResponse("ok-restaurante")
