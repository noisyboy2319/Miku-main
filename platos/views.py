from django.contrib import messages
from django.core.files.storage import default_storage
from django.db import transaction
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from restaurantes.revision import (
    CAMPOS_REVISION_PLATO,
    MOTIVO_MAX,
    MOTIVO_MIN,
    campos_modificados,
    motivo_valido,
    tomar_instantanea,
)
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
            messages.success(
                request,
                f"Plato «{plato.nombre}» registrado. Quedó en revisión: se mostrará en el "
                "catálogo cuando el administrador lo apruebe.",
            )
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
        antes = tomar_instantanea(plato, CAMPOS_REVISION_PLATO)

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

            cambiados = campos_modificados(antes, plato_guardado, CAMPOS_REVISION_PLATO)
            if cambiados and plato_guardado.estado != Plato.Estado.PENDIENTE:
                plato_guardado.volver_a_revision()
                messages.warning(
                    request,
                    f"Plato «{plato_guardado.nombre}» actualizado. Como cambiaste el nombre, "
                    "la descripción o la foto, volvió a revisión y no se verá en el catálogo "
                    "hasta que el administrador lo apruebe de nuevo.",
                )
            else:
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


# ---------------------------------------------------------------------------
# Verificación de platos — vistas del ADMIN
# ---------------------------------------------------------------------------

@rol_requerido("ADMIN")
def revision_platos(request):
    """Lista de platos para verificar, con filtro por estado (por defecto, en revisión)."""
    estado = request.GET.get("estado", Plato.Estado.PENDIENTE).strip().upper()
    validos = {valor for valor, _etiqueta in Plato.Estado.choices}
    platos = Plato.objects.select_related(
        "establecimiento", "establecimiento__propietario"
    ).order_by("-actualizado_en")
    if estado in validos:
        platos = platos.filter(estado=estado)
    else:
        estado = "TODOS"
    conteos = {valor: Plato.objects.filter(estado=valor).count() for valor in validos}
    return render(
        request,
        "platos/revision.html",
        {
            "platos": platos,
            "estado_seleccionado": estado,
            "estados": Plato.Estado.choices,
            "conteos": conteos,
        },
    )


def _plato_para_revisar(pk):
    return get_object_or_404(Plato.objects.select_related("establecimiento"), pk=pk)


@require_POST
@rol_requerido("ADMIN")
def aprobar_plato(request, pk):
    plato = _plato_para_revisar(pk)
    if plato.estado != Plato.Estado.PENDIENTE:
        messages.error(request, "Solo se pueden aprobar platos que están en revisión.")
        return redirect("platos:revision")
    plato.estado = Plato.Estado.APROBADO
    plato.motivo_rechazo = ""
    plato.save(update_fields=["estado", "motivo_rechazo", "actualizado_en"])
    messages.success(request, f"Plato «{plato.nombre}» aprobado.")
    return redirect("platos:revision")


@require_POST
@rol_requerido("ADMIN")
def rechazar_plato(request, pk):
    plato = _plato_para_revisar(pk)
    if plato.estado != Plato.Estado.PENDIENTE:
        messages.error(request, "Solo se pueden rechazar platos que están en revisión.")
        return redirect("platos:revision")
    motivo = motivo_valido(request.POST.get("motivo"))
    if motivo is None:
        messages.error(
            request,
            f"Para rechazar, escribe el motivo ({MOTIVO_MIN} a {MOTIVO_MAX} caracteres) "
            "para que el restaurante sepa qué corregir.",
        )
        return redirect("platos:revision")
    plato.estado = Plato.Estado.RECHAZADO
    plato.motivo_rechazo = motivo
    plato.save(update_fields=["estado", "motivo_rechazo", "actualizado_en"])
    messages.success(request, f"Plato «{plato.nombre}» rechazado.")
    return redirect("platos:revision")


@require_POST
@rol_requerido("ADMIN")
def devolver_plato(request, pk):
    """Retira un plato APROBADO del catálogo para verificarlo otra vez."""
    plato = _plato_para_revisar(pk)
    if plato.estado != Plato.Estado.APROBADO:
        messages.error(request, "Solo se puede devolver a revisión un plato APROBADO.")
        return redirect("platos:revision")
    plato.volver_a_revision()
    messages.success(
        request,
        f"Plato «{plato.nombre}» retirado del catálogo; quedó en revisión.",
    )
    return redirect("platos:revision")
