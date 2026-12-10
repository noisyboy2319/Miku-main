import os
from decimal import Decimal

from django import forms

from .models import Plato

# Límite de tamaño de fotografía: 5 MB.
FOTO_MAX_BYTES = 5 * 1024 * 1024
FOTO_CONTENT_TYPES = {"image/jpeg", "image/png"}
FOTO_EXTENSIONES = {".jpg", ".jpeg", ".png"}


class PlatoForm(forms.ModelForm):
    """Formulario de registro y edición de platos.

    Campos expuestos: nombre, descripcion, fotografia, precio, categoria.
    Excluidos (gestionados por la vista): establecimiento, disponible,
    creado_en, actualizado_en.

    Validaciones:
    - precio  ≥ 0.00  (clean_precio).
    - fotografia  opcional; si se sube: JPEG o PNG, ≤ 5 MB  (clean_fotografia).
    """

    class Meta:
        model = Plato
        fields = ["nombre", "descripcion", "fotografia", "precio", "categoria"]
        widgets = {
            "nombre": forms.TextInput(attrs={"class": "form-control"}),
            "descripcion": forms.Textarea(attrs={"class": "form-control", "rows": 3}),
            "fotografia": forms.FileInput(
                attrs={"class": "form-control", "accept": "image/jpeg,image/png"}
            ),
            "precio": forms.NumberInput(
                attrs={"class": "form-control", "step": "0.01", "min": "0", "placeholder": "12.50"}
            ),
            "categoria": forms.Select(attrs={"class": "form-select"}),
        }
        error_messages = {
            "nombre": {"required": "El nombre del plato es obligatorio."},
            "descripcion": {"required": "La descripción es obligatoria."},
            "precio": {
                "required": "El precio es obligatorio.",
                "invalid": "Ingrese un precio válido.",
            },
            "categoria": {"required": "La categoría es obligatoria."},
        }

    quitar_fotografia = forms.BooleanField(
        required=False,
        label="Quitar la foto actual",
    )
    disponible = forms.BooleanField(
        required=False,
        label="Disponible hoy (visible en el catálogo)",
    )

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        editando = bool(self.instance and self.instance.pk)
        self.fields["fotografia"].label = "Fotografía (opcional)"
        self.fields["fotografia"].help_text = "Opcional. Formatos JPEG o PNG, máximo 5 MB."
        self.fields["precio"].label = "Precio en soles (S/)"
        self.fields["precio"].help_text = "Usa punto para los decimales, por ejemplo 12.50."
        if editando:
            # Al editar, el restaurante puede cambiar la disponibilidad y quitar la foto.
            self.fields["disponible"].initial = self.instance.disponible
            if not self.instance.fotografia:
                del self.fields["quitar_fotografia"]
        else:
            # Al registrar, el plato nace disponible (regla existente de R1).
            del self.fields["disponible"]
            del self.fields["quitar_fotografia"]

    def clean(self):
        cleaned = super().clean()
        if cleaned.get("quitar_fotografia") and not self.files.get("fotografia"):
            cleaned["fotografia"] = False  # vacía el campo; la vista borra el archivo
        return cleaned

    def save(self, commit=True):
        plato = super().save(commit=False)
        if "disponible" in self.fields:
            plato.disponible = self.cleaned_data.get("disponible", False)
        if commit:
            plato.save()
        return plato

    # ------------------------------------------------------------------
    # Validaciones de campo
    # ------------------------------------------------------------------

    def clean_precio(self):
        precio = self.cleaned_data.get("precio")
        if precio is not None and precio < Decimal("0.00"):
            raise forms.ValidationError("El precio no puede ser negativo.")
        return precio

    def clean_fotografia(self):
        foto = self.cleaned_data.get("fotografia")

        # Sin fotografía: válido (campo opcional).
        if not foto:
            return foto

        # Si el campo recibió un valor ya guardado (edición sin cambio de foto),
        # foto es el FieldFile actual, no un archivo subido; se acepta sin validar.
        if not hasattr(foto, "content_type"):
            return foto

        # Validar content_type (JPEG o PNG).
        if foto.content_type not in FOTO_CONTENT_TYPES:
            raise forms.ValidationError("Solo se permiten imágenes JPEG o PNG.")

        # Validar extensión (defensa en profundidad).
        _, ext = os.path.splitext(foto.name.lower())
        if ext not in FOTO_EXTENSIONES:
            raise forms.ValidationError("Solo se permiten imágenes JPEG o PNG.")

        # Validar tamaño ≤ 5 MB.
        if foto.size > FOTO_MAX_BYTES:
            raise forms.ValidationError("La fotografía no puede superar los 5 MB.")

        return foto
