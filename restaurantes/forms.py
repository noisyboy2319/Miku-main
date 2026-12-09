from django import forms
from django.core.exceptions import ValidationError

from .models import Establecimiento

MAX_FOTOGRAFIA_BYTES = 5 * 1024 * 1024
FORMATOS_FOTOGRAFIA = {"JPEG", "PNG"}


class FotografiaEstablecimientoMixin:
    """Valida la imagen opcional que identifica visualmente al local."""

    def clean_fotografia(self):
        fotografia = self.cleaned_data.get("fotografia")
        if not fotografia or not hasattr(fotografia, "content_type"):
            # Al editar sin subir una imagen nueva, se conserva el archivo actual.
            return fotografia

        if fotografia.size > MAX_FOTOGRAFIA_BYTES:
            raise ValidationError("La fotografía no puede superar los 5 MB.")

        imagen = getattr(fotografia, "image", None)
        formato = getattr(imagen, "format", None)
        if formato not in FORMATOS_FOTOGRAFIA:
            raise ValidationError("La fotografía debe estar en formato JPG o PNG.")
        return fotografia


class RegistroEstablecimientoForm(FotografiaEstablecimientoMixin, forms.ModelForm):
    """Registra los datos públicos del establecimiento y su fotografía opcional."""

    class Meta:
        model = Establecimiento
        fields = [
            "nombre", "descripcion", "direccion", "telefono",
            "correo_contacto", "fotografia",
        ]
        widgets = {
            "nombre": forms.TextInput(attrs={"class": "form-control"}),
            "descripcion": forms.Textarea(attrs={"class": "form-control", "rows": 3}),
            "direccion": forms.TextInput(attrs={"class": "form-control"}),
            "telefono": forms.TextInput(attrs={"class": "form-control"}),
            "correo_contacto": forms.EmailInput(attrs={"class": "form-control"}),
            "fotografia": forms.ClearableFileInput(
                attrs={"class": "form-control", "accept": "image/jpeg,image/png"}
            ),
        }
        error_messages = {
            "nombre": {"required": "El nombre comercial es obligatorio."},
            "descripcion": {"required": "La descripción es obligatoria."},
            "direccion": {"required": "La dirección es obligatoria."},
            "telefono": {"required": "El teléfono de contacto es obligatorio."},
            "correo_contacto": {
                "required": "El correo de contacto es obligatorio.",
                "invalid": "Ingrese un correo de contacto válido.",
            },
        }

    def __init__(self, *args, usuario=None, **kwargs):
        self.usuario = usuario
        super().__init__(*args, **kwargs)
        self.fields["fotografia"].required = False
        self.fields["fotografia"].label = "Fotografía del restaurante (opcional)"

    def clean(self):
        cleaned = super().clean()
        if self.usuario and Establecimiento.objects.filter(propietario=self.usuario).exists():
            raise ValidationError("Ya tienes un establecimiento registrado en tu cuenta.")
        return cleaned


class EdicionEstablecimientoForm(FotografiaEstablecimientoMixin, forms.ModelForm):
    """Edita datos del local sin modificar el propietario ni el estado."""

    class Meta:
        model = Establecimiento
        fields = [
            "nombre", "descripcion", "direccion", "telefono",
            "correo_contacto", "fotografia",
        ]
        widgets = {
            "nombre": forms.TextInput(attrs={"class": "form-control"}),
            "descripcion": forms.Textarea(attrs={"class": "form-control", "rows": 3}),
            "direccion": forms.TextInput(attrs={"class": "form-control"}),
            "telefono": forms.TextInput(attrs={"class": "form-control"}),
            "correo_contacto": forms.EmailInput(attrs={"class": "form-control"}),
            "fotografia": forms.ClearableFileInput(
                attrs={"class": "form-control", "accept": "image/jpeg,image/png"}
            ),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["fotografia"].required = False
        self.fields["fotografia"].label = "Fotografía del restaurante (opcional)"
