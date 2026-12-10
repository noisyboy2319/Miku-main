from django import forms
from django.contrib.auth.forms import AuthenticationForm
from django.contrib.auth.forms import PasswordResetForm, SetPasswordForm
from django.contrib.auth.password_validation import (
    password_validators_help_texts,
    validate_password,
)
from django.core.exceptions import ValidationError

from .models import Usuario


# Opciones de rol disponibles en el registro público (nunca ADMIN).
ROL_REGISTRO_CHOICES = [
    (Usuario.Rol.CLIENTE, "Cliente"),
    (Usuario.Rol.RESTAURANTE, "Restaurante"),
]


# Opciones que ve la persona al registrarse. La primera (vacía) obliga a elegir
# el tipo de cuenta de forma consciente y evita que un dueño de restaurante
# cree por error una cuenta de cliente (hallazgo HU-01 de la matriz de fricción).
ROL_REGISTRO_OPCIONES = [
    ("", "Selecciona el tipo de cuenta"),
    (Usuario.Rol.CLIENTE, "Cliente: quiero descubrir restaurantes y platos"),
    (Usuario.Rol.RESTAURANTE, "Restaurante: quiero registrar mi local y publicar mis platos"),
]


class RegistroForm(forms.Form):
    """Formulario de registro público de MIKU.

    Campos: username, email, contraseña, confirmación y rol.
    Validaciones (design.md § Components and Interfaces):
    - username: obligatorio y único.
    - email: formato válido y único.
    - password: mínimo 8 caracteres + 4 validadores de Django (via validate_password).
    - password2: debe coincidir con password.
    - rol: solo CLIENTE o RESTAURANTE; nunca ADMIN.
    """

    username = forms.CharField(
        label="Nombre de usuario",
        max_length=150,
        widget=forms.TextInput(attrs={"class": "form-control", "autofocus": True}),
        error_messages={"required": "El nombre de usuario es obligatorio."},
    )
    email = forms.EmailField(
        label="Correo electrónico",
        max_length=254,
        widget=forms.EmailInput(attrs={"class": "form-control"}),
        error_messages={
            "required": "El correo electrónico es obligatorio.",
            "invalid": "Ingrese un correo válido.",
        },
    )
    password = forms.CharField(
        label="Contraseña",
        widget=forms.PasswordInput(attrs={"class": "form-control"}),
        error_messages={"required": "La contraseña es obligatoria."},
    )
    password2 = forms.CharField(
        label="Confirmar contraseña",
        widget=forms.PasswordInput(attrs={"class": "form-control"}),
        error_messages={"required": "La confirmación de contraseña es obligatoria."},
    )
    rol = forms.CharField(
        label="Rol",
        widget=forms.Select(
            choices=ROL_REGISTRO_OPCIONES,
            attrs={"class": "form-select"},
        ),
        error_messages={"required": "El rol es obligatorio."},
    )

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # Requisitos de contraseña visibles ANTES de enviar el formulario.
        self.requisitos_password = password_validators_help_texts()

    # ------------------------------------------------------------------
    # Validaciones de campo
    # ------------------------------------------------------------------

    def clean_username(self):
        username = self.cleaned_data.get("username", "").strip()
        if Usuario.objects.filter(username=username).exists():
            raise ValidationError("El nombre de usuario ya está en uso.")
        return username

    def clean_email(self):
        email = self.cleaned_data.get("email", "").strip().lower()
        if Usuario.objects.filter(email=email).exists():
            raise ValidationError("El correo ya está registrado.")
        return email

    def clean_password(self):
        """Aplica los AUTH_PASSWORD_VALIDATORS de Django (mín. 8, similitud,
        común, numérico). El usuario temporal se usa para UserAttributeSimilarity."""
        password = self.cleaned_data.get("password")
        if password:
            # Construimos un usuario temporal (sin guardar) para que
            # UserAttributeSimilarityValidator pueda comparar con username/email.
            username = self.data.get("username", "")
            email = self.data.get("email", "")
            user = Usuario(username=username, email=email)
            validate_password(password, user=user)
        return password

    def clean_rol(self):
        """Valida que el rol sea CLIENTE o RESTAURANTE.

        Usando CharField en lugar de ChoiceField, el campo pasa la validación
        interna de Django sin importar el valor enviado, y este método es quien
        aplica las dos reglas:
        1. El valor debe ser un rol conocido (ADMIN, RESTAURANTE o CLIENTE).
        2. El registro público nunca puede crear un ADMIN; devuelve el mensaje
           personalizado en ese caso.
        """
        rol = self.cleaned_data.get("rol", "").strip()
        roles_validos = {r.value for r in Usuario.Rol}
        if not rol:
            raise ValidationError("Selecciona el tipo de cuenta: Cliente o Restaurante.")
        if rol not in roles_validos:
            raise ValidationError("Rol no válido.")
        if rol == Usuario.Rol.ADMIN:
            raise ValidationError("No es posible registrarse con ese rol.")
        return rol

    def clean(self):
        cleaned = super().clean()
        password = cleaned.get("password")
        password2 = cleaned.get("password2")
        if password and password2 and password != password2:
            self.add_error("password2", "Las contraseñas no coinciden.")
        return cleaned


# ---------------------------------------------------------------------------
# Formulario de inicio de sesión
# ---------------------------------------------------------------------------

class LoginForm(AuthenticationForm):
    """Extiende AuthenticationForm para mostrar el mensaje de error en español.

    Sustituye el mensaje genérico de Django por "Credenciales inválidas."
    (design.md § Error Handling). El identificador de acceso es username
    (decisión aprobada).
    """

    error_messages = {
        **AuthenticationForm.error_messages,
        "invalid_login": "Credenciales inválidas.",
    }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["username"].label = "Nombre de usuario"
        self.fields["username"].widget.attrs.update({"class": "form-control"})
        self.fields["password"].widget.attrs.update({"class": "form-control"})


class RecuperarPasswordForm(PasswordResetForm):
    """Pide el correo de la cuenta. No revela si el correo existe o no."""

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["email"].label = "Correo electrónico de tu cuenta"
        self.fields["email"].widget.attrs.update(
            {"class": "form-control", "autocomplete": "email", "placeholder": "tucorreo@ejemplo.com"}
        )


class NuevaPasswordForm(SetPasswordForm):
    """Nueva contraseña con los mismos validadores del registro."""

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["new_password1"].label = "Nueva contraseña"
        self.fields["new_password2"].label = "Confirmar nueva contraseña"
        for campo in self.fields.values():
            campo.widget.attrs.update({"class": "form-control"})
        self.requisitos_password = password_validators_help_texts()
