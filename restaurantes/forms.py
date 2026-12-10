import re

from django import forms
from django.core.exceptions import ValidationError

from .models import Establecimiento

MAX_FOTOGRAFIA_BYTES = 5 * 1024 * 1024
FORMATOS_FOTOGRAFIA = {"JPEG", "PNG"}


def normalizar_telefono(valor):
    """Quita espacios, guiones y paréntesis, y el prefijo +51 / 0051 de Perú."""
    digitos = re.sub(r"[\s\-\(\)\.]", "", valor or "")
    for prefijo in ("+51", "0051"):
        if digitos.startswith(prefijo):
            digitos = digitos[len(prefijo):]
    return digitos


def _es_numero_falso(digitos):
    """Detecta números evidentemente inventados: 999999999, 123456789, 987654321."""
    if len(set(digitos)) == 1:
        return True
    pasos = {int(b) - int(a) for a, b in zip(digitos, digitos[1:])}
    return pasos in ({1}, {-1})


class ContactoEstablecimientoMixin:
    """Validaciones de teléfono, dirección y correo de contacto del local.

    Corrige el hallazgo HU-04 de la matriz de fricción: se aceptaban teléfonos
    inventados («123456789»), direcciones sin numeración y el correo de otro local.
    """

    AYUDAS = {
        "telefono": "Celular de 9 dígitos (ej. 966 123 456) o fijo de Ayacucho (ej. 066 312345).",
        "direccion": "Calle o avenida y número (ej. Jr. 28 de Julio 345). Si no tiene número, escribe S/N.",
        "correo_contacto": "Los clientes verán este correo para contactarte.",
    }

    def _aplicar_ayudas(self):
        for campo, texto in self.AYUDAS.items():
            if campo in self.fields:
                self.fields[campo].help_text = texto
        self.fields["telefono"].widget.attrs.update(
            {"inputmode": "tel", "placeholder": "966 123 456"}
        )

    def _otros_establecimientos(self):
        consulta = Establecimiento.objects.all()
        if self.instance and self.instance.pk:
            consulta = consulta.exclude(pk=self.instance.pk)
        return consulta

    def clean_telefono(self):
        digitos = normalizar_telefono(self.cleaned_data.get("telefono", ""))
        if not digitos.isdigit():
            raise ValidationError("El teléfono solo puede tener números (ej. 966 123 456).")
        if _es_numero_falso(digitos):
            raise ValidationError("Ingresa un teléfono real; ese número parece inventado.")
        if re.fullmatch(r"9\d{8}", digitos):
            formateado = f"{digitos[:3]} {digitos[3:6]} {digitos[6:]}"
        elif re.fullmatch(r"0?66\d{6}", digitos):
            formateado = f"066 {digitos[-6:]}"
        else:
            raise ValidationError(
                "Teléfono no válido. Usa un celular de 9 dígitos que empiece con 9 "
                "o un fijo de Ayacucho (066 y 6 dígitos)."
            )
        if self._otros_establecimientos().filter(telefono=formateado).exists():
            raise ValidationError("Ese teléfono ya está registrado por otro establecimiento.")
        return formateado

    def clean_direccion(self):
        direccion = re.sub(r"\s+", " ", self.cleaned_data.get("direccion", "")).strip()
        if len(direccion) < 8 or not re.search(r"[A-Za-zÁÉÍÓÚáéíóúÑñ]{3}", direccion):
            raise ValidationError("Escribe una dirección completa (calle o avenida y número).")
        if not re.search(r"\d|s/n|sin n[uú]mero", direccion, flags=re.IGNORECASE):
            raise ValidationError(
                "Falta el número del local. Agrégalo (ej. Jr. Cusco 123) o escribe S/N si no tiene."
            )
        return direccion

    def clean_correo_contacto(self):
        correo = (self.cleaned_data.get("correo_contacto") or "").strip().lower()
        if self._otros_establecimientos().filter(correo_contacto__iexact=correo).exists():
            raise ValidationError("Ese correo ya está registrado por otro establecimiento.")
        return correo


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


class RegistroEstablecimientoForm(
    ContactoEstablecimientoMixin, FotografiaEstablecimientoMixin, forms.ModelForm
):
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
        self.fields["fotografia"].help_text = "Opcional. JPG o PNG, máximo 5 MB."
        self._aplicar_ayudas()

    def clean(self):
        cleaned = super().clean()
        if self.usuario and Establecimiento.objects.filter(propietario=self.usuario).exists():
            raise ValidationError("Ya tienes un establecimiento registrado en tu cuenta.")
        return cleaned


class EdicionEstablecimientoForm(
    ContactoEstablecimientoMixin, FotografiaEstablecimientoMixin, forms.ModelForm
):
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
        self.fields["fotografia"].help_text = "Opcional. JPG o PNG, máximo 5 MB."
        self._aplicar_ayudas()
