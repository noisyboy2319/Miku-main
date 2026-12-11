"""Crea el superusuario ADMIN definido en las variables de entorno.

Se usa en el build de Render (build.sh). Es opcional: si no existe
DJANGO_SUPERUSER_USERNAME o DJANGO_SUPERUSER_PASSWORD no hace nada.

Variables:
    DJANGO_SUPERUSER_USERNAME (obligatoria para crear)
    DJANGO_SUPERUSER_EMAIL
    DJANGO_SUPERUSER_PASSWORD (obligatoria para crear)

Si el usuario ya existe, no se cambia su contraseña; solo se asegura de que
tenga is_staff, is_superuser y rol=ADMIN (el rol que usa el panel de MIKU).
"""

import os

from django.core.management.base import BaseCommand
from django.db import transaction

from usuarios.models import Usuario


class Command(BaseCommand):
    help = "Crea o actualiza el superusuario ADMIN de MIKU desde variables de entorno."

    @transaction.atomic
    def handle(self, *args, **options):
        username = os.environ.get("DJANGO_SUPERUSER_USERNAME", "").strip()
        email = os.environ.get("DJANGO_SUPERUSER_EMAIL", "").strip()
        password = os.environ.get("DJANGO_SUPERUSER_PASSWORD", "")

        if not username or not password:
            self.stdout.write(
                "ensure_admin: DJANGO_SUPERUSER_USERNAME/PASSWORD no definidos; se omite."
            )
            return

        user, created = Usuario.objects.get_or_create(
            username=username,
            defaults={"email": email},
        )

        # Se guarda siempre la contraseña indicada por la variable de entorno.
        # Así, cambiar DJANGO_SUPERUSER_PASSWORD y redesplegar restablece la clave.
        user.set_password(password)
        user.email = email or user.email
        user.rol = Usuario.Rol.ADMIN
        user.is_staff = True
        user.is_superuser = True
        user.save(
            update_fields=[
                "password",
                "email",
                "rol",
                "is_staff",
                "is_superuser",
            ]
        )

        accion = "creado" if created else "actualizado"
        self.stdout.write(
            f"ensure_admin: usuario '{username}' {accion} "
            "(rol ADMIN, is_staff, is_superuser, contraseña aplicada)."
        )
