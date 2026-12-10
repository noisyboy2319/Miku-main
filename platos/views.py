from django.contrib import messages
from django.core.files.storage import default_storage
from django.db import transaction
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from usuarios.decorators import respuesta_403, rol_requerido

from .forms import PlatoForm
from .models import Plato


def _establecimiento_o_error(request):
    """Devuelve el Establecimiento del usuario autenticado, o None si no tiene.

    Nunca toma el establecimiento de datos enviados por el formulario; siempre
    lo deriva de request.user (cadena Plato → Establecimiento → propietario).
    """
    try:
        return request.user.establecimiento
    except Exception:
        return None


def _es_propietario(plato, user):
    """Comprueba que el plato pertenezca al establecimiento del usuario."""
    return plato.establecimiento.propietario == user


def _borrar_foto_si_existe(ruta, excluir_pk=None):
    """Elimina un archivo de foto del storage solo si existe y ningún otro
    registro Plato lo referencia.

    Parámetros:
        ruta        — nombre de archivo relativo a MEDIA_ROOT.
        excluir_pk  — pk del plato que ya fue guardado/eliminado; se excluye
                      de la comprobación de uso para no comparar el registro
                      consigo mismo.

    Lógica:
        1. Si la ruta está vacía, no hace nada.
        2. Comprueba si algún otro Plato (distinto de excluir_pk) usa esa ruta.
           Si es así, no borra (fotografía compartida).
        3. Comprueba que el archivo exista en el storage.
        4. Solo entonces lo elimina.

    Llamado únicamente desde transaction.on_commit(); nunca antes del commit.
    """
    if not ruta:
        return

    qs = Plato.objects.filter(fotografia=ruta)
    if excluir_pk is not None:
        qs = qs.exclude(pk=excluir_pk)
    if qs.exists():
        return  # Otro plato usa este archivo; no borrar.

    if default_storage.exists(ruta):
        default_storage.delete(ruta)


# ---------------------------------------------------------------------------
# TC-05.1 — Listar platos
# ---------------------------------------------------------------------------

@rol_requerido("RESTAURANTE")
def lista_platos(request):
    """Lista los platos del establecimiento del usuario autenticado."""
    establecimiento = _establecimiento_o_error(request)
    if establecimiento is None:
        messages.warning(
            request,
            "Primero debes registrar tu establecimiento antes de gestionar platos.",
        )
        return redirect("/restaurantes/registro/")

    platos = Plato.objects.filter(
        establecimiento=establecimiento
    ).select_related("establecimiento")

    return render(
        request,
        "platos/lista.html",
        {"platos": platos, "establecimiento": establecimiento},
    )


# ---------------------------------------------------------------------------
# TC-05.2 — Registrar plato
# ---------------------------------------------------------------------------

@rol_requerido("RESTAURANTE")
def registrar_plato(request):
    """Registra un nuevo plato para el establecimiento del usuario."""
    establecimiento = _establecimiento_o_error(request)
    if establecimiento is None:
        messages.warning(
            request,
            "Debes registrar tu establecimiento antes de añadir platos.",
        )
        return redirect("/restaurantes/registro/")

    if request.method == "POST":
        form = PlatoForm(request.POST, request.FILES)
        if form.is_valid():
            plato = form.save(commit=False)
            plato.establecimiento = establecimiento   # asignado en servidor
            plato.save()
            messages.success(request, f"Plato «{plato.nombre}» registrado correctamente.")
            return redirect("platos:lista")
    else:
        form = PlatoForm()

    return render(
        request,
        "platos/form.html",
        {"form": form, "titulo": "Registrar plato", "accion": "Registrar"},
    )


# ---------------------------------------------------------------------------
# TC-05.3 — Editar plato
# ---------------------------------------------------------------------------

@rol_requerido("RESTAURANTE")
def editar_plato(request, pk):
    """Edita un plato propio; gestiona la foto anterior con transaction.on_commit."""
    plato = get_object_or_404(Plato, pk=pk)
    if not _es_propietario(plato, request.user):
        return respuesta_403(request, "Ese plato pertenece a otro establecimiento.")

    if request.method == "POST":
        # Capturar ruta anterior ANTES de que el formulario la sobreescriba.
        foto_anterior = plato.fotografia.name if plato.fotografia else None

        form = PlatoForm(request.POST, request.FILES, instance=plato)
        if form.is_valid():
            with transaction.atomic():
                plato_guardado = form.save()

            # Solo tras confirmar el commit: borrar la foto anterior si cambió.
            foto_nueva = plato_guardado.fotografia.name if plato_guardado.fotografia else None
            if foto_anterior and foto_anterior != foto_nueva:
                ruta = foto_anterior
                pk = plato_guardado.pk
                transaction.on_commit(
                    lambda: _borrar_foto_si_existe(ruta, excluir_pk=pk)
                )

            messages.success(request, f"Plato «{plato_guardado.nombre}» actualizado.")
            return redirect("platos:lista")
    else:
        form = PlatoForm(instance=plato)

    return render(
        request,
        "platos/form.html",
        {"form": form, "plato": plato, "titulo": "Editar plato", "accion": "Guardar cambios"},
    )


# ---------------------------------------------------------------------------
# TC-05.4 — Eliminar plato
# ---------------------------------------------------------------------------

@rol_requerido("RESTAURANTE")
def eliminar_plato(request, pk):
    """Elimina un plato propio (GET → confirmación; POST → eliminación real)."""
    plato = get_object_or_404(Plato, pk=pk)
    if not _es_propietario(plato, request.user):
        return respuesta_403(request, "Ese plato pertenece a otro establecimiento.")

    if request.method == "POST":
        foto_ruta = plato.fotografia.name if plato.fotografia else None
        nombre = plato.nombre

        with transaction.atomic():
            plato.delete()

        # Solo tras confirmar el commit: borrar el archivo de la foto.
        if foto_ruta:
            ruta = foto_ruta
            # excluir_pk=None: el registro ya fue borrado, no existe en la BD.
            transaction.on_commit(
                lambda: _borrar_foto_si_existe(ruta, excluir_pk=None)
            )

        messages.success(request, f"Plato «{nombre}» eliminado.")
        return redirect("platos:lista")

    # GET → página de confirmación.
    return render(request, "platos/confirmar_eliminar.html", {"plato": plato})


# ---------------------------------------------------------------------------
# TC-05.5 — Alternar disponibilidad
# ---------------------------------------------------------------------------

@require_POST
@rol_requerido("RESTAURANTE")
def toggle_disponibilidad(request, pk):
    """Invierte la disponibilidad de un plato propio. Solo acepta POST (405 en GET)."""

    plato = get_object_or_404(Plato, pk=pk)
    if not _es_propietario(plato, request.user):
        return respuesta_403(request, "Ese plato pertenece a otro establecimiento.")

    plato.disponible = not plato.disponible
    plato.save(update_fields=["disponible", "actualizado_en"])

    estado = "disponible" if plato.disponible else "no disponible"
    messages.success(request, f"«{plato.nombre}» marcado como {estado}.")
    return redirect("platos:lista")
