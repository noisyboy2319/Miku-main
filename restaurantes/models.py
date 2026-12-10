from django.db import models

from usuarios.models import Usuario


class Establecimiento(models.Model):
    """Restaurante registrado en MIKU.

    Asociado a exactamente un usuario con rol RESTAURANTE (OneToOne).
    Estado inicial: PENDIENTE. Solo el ADMIN aprueba o rechaza (desde PENDIENTE)
    y puede retirar un local APROBADO para verificarlo otra vez.
    El propietario no cambia el `estado` a mano, pero si modifica datos que se
    verifican (ver restaurantes/revision.py) el local vuelve a PENDIENTE y se
    oculta del catálogo hasta una nueva aprobación.
    """

    class Estado(models.TextChoices):
        PENDIENTE = "PENDIENTE", "Pendiente"
        APROBADO = "APROBADO", "Aprobado"
        RECHAZADO = "RECHAZADO", "Rechazado"

    propietario = models.OneToOneField(
        Usuario,
        on_delete=models.PROTECT,
        related_name="establecimiento",
        verbose_name="propietario",
    )
    nombre = models.CharField(max_length=200, verbose_name="nombre comercial")
    descripcion = models.TextField(verbose_name="descripción")
    direccion = models.CharField(max_length=300, verbose_name="dirección")
    telefono = models.CharField(max_length=20, verbose_name="teléfono de contacto")
    correo_contacto = models.EmailField(verbose_name="correo de contacto")
    fotografia = models.ImageField(
        upload_to="restaurantes/",
        blank=True,
        null=True,
        verbose_name="fotografía del establecimiento",
        help_text="Imagen JPG o PNG de hasta 5 MB.",
    )
    motivo_rechazo = models.TextField(
        blank=True,
        default="",
        verbose_name="motivo del rechazo",
        help_text="Lo escribe el ADMIN al rechazar el establecimiento.",
    )
    estado = models.CharField(
        max_length=10,
        choices=Estado.choices,
        default=Estado.PENDIENTE,
        verbose_name="estado",
    )
    creado_en = models.DateTimeField(auto_now_add=True)
    actualizado_en = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "establecimiento"
        verbose_name_plural = "establecimientos"
        ordering = ["-creado_en"]

    def volver_a_revision(self):
        """Lo retira del catálogo hasta una nueva aprobación del ADMIN."""
        self.estado = self.Estado.PENDIENTE
        self.motivo_rechazo = ""
        self.save(update_fields=["estado", "motivo_rechazo", "actualizado_en"])

    def __str__(self):
        return self.nombre
