from django.core.validators import MinValueValidator
from django.db import models

from restaurantes.models import Establecimiento


class Plato(models.Model):
    """Ítem del menú de un establecimiento de MIKU.

    Siempre asociado a exactamente un Establecimiento (ForeignKey).
    La propiedad se determina a través de la cadena:
        Plato → Establecimiento → propietario (Usuario)
    La gestión de platos no depende del estado del establecimiento
    (PENDIENTE, APROBADO o RECHAZADO).
    """

    class Categoria(models.TextChoices):
        ENTRADA = "ENTRADA", "Entrada"
        PLATO_DE_FONDO = "PLATO_DE_FONDO", "Plato de fondo"
        POSTRE = "POSTRE", "Postre"
        BEBIDA = "BEBIDA", "Bebida"
        OTRO = "OTRO", "Otro"

    class Estado(models.TextChoices):
        PENDIENTE = "PENDIENTE", "En revisión"
        APROBADO = "APROBADO", "Aprobado"
        RECHAZADO = "RECHAZADO", "Rechazado"

    establecimiento = models.ForeignKey(
        Establecimiento,
        on_delete=models.CASCADE,
        related_name="platos",
        verbose_name="establecimiento",
    )
    nombre = models.CharField(
        max_length=200,
        verbose_name="nombre",
    )
    descripcion = models.TextField(
        verbose_name="descripción",
    )
    fotografia = models.ImageField(
        upload_to="platos/",
        blank=True,
        null=True,
        verbose_name="fotografía",
    )
    precio = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        validators=[MinValueValidator(0)],
        verbose_name="precio (S/)",
    )
    categoria = models.CharField(
        max_length=20,
        choices=Categoria.choices,
        verbose_name="categoría",
    )
    disponible = models.BooleanField(
        default=True,
        verbose_name="disponible",
    )
    estado = models.CharField(
        max_length=10,
        choices=Estado.choices,
        default=Estado.PENDIENTE,
        verbose_name="estado de verificación",
        help_text="Solo el ADMIN aprueba o rechaza. Un plato nuevo o modificado queda en revisión.",
    )
    motivo_rechazo = models.TextField(
        blank=True,
        default="",
        verbose_name="motivo del rechazo",
    )
    creado_en = models.DateTimeField(auto_now_add=True)
    actualizado_en = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "plato"
        verbose_name_plural = "platos"
        ordering = ["nombre"]
        constraints = [
            models.CheckConstraint(
                check=models.Q(precio__gte=0),
                name="plato_precio_no_negativo",
            ),
        ]

    def volver_a_revision(self):
        """Lo retira del catálogo hasta una nueva aprobación del ADMIN."""
        self.estado = self.Estado.PENDIENTE
        self.motivo_rechazo = ""
        self.save(update_fields=["estado", "motivo_rechazo", "actualizado_en"])

    def __str__(self):
        return f"{self.nombre} — {self.establecimiento.nombre}"
