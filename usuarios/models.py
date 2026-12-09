from django.contrib.auth.models import AbstractUser
from django.db import models


class Usuario(AbstractUser):
    """Modelo de usuario de MIKU con rol (ADMIN, RESTAURANTE o CLIENTE).

    Hereda de AbstractUser: username (identificador de acceso), email
    (solicitado en el registro), contraseña (hash), is_staff, is_superuser, etc.
    El acceso al panel admin de Django se controla con is_staff/is_superuser,
    independiente del campo `rol`.
    """

    class Rol(models.TextChoices):
        ADMIN = "ADMIN", "Administrador"
        RESTAURANTE = "RESTAURANTE", "Restaurante"
        CLIENTE = "CLIENTE", "Cliente"

    rol = models.CharField(
        max_length=20,
        choices=Rol.choices,
        default=Rol.CLIENTE,
        verbose_name="rol",
    )

    def __str__(self):
        return self.username
