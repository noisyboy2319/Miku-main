from django.contrib import messages
from django.shortcuts import get_object_or_404, redirect, render

from usuarios.decorators import rol_requerido

from .forms import EdicionEstablecimientoForm, RegistroEstablecimientoForm
from .models import Establecimiento

from .revision import (
    CAMPOS_REVISION_LOCAL,
    MOTIVO_MAX,
    MOTIVO_MIN,
    campos_modificados,
    tomar_instantanea,
)


# ---------------------------------------------------------------------------
# TB-05 — Vistas del propietario RESTAURANTE
# ---------------------------------------------------------------------------

@rol_requerido("RESTAURANTE")
def registro_establecimiento(request):
    """Registra un nuevo establecimiento para el usuario RESTAURANTE.

    - GET cuando el usuario ya tiene establecimiento → redirige a mi_establecimiento.
    - GET sin establecimiento → formulario vacío.
    - POST duplicado → el formulario lo rechaza con error visible (clean() en form).
    - POST válido → crea Establecimiento(estado=PENDIENTE) → redirige a
      mi_establecimiento.
    """
    if request.method == "GET" and hasattr(request.user, "establecimiento"):
        return redirect("restaurantes:mi_establecimiento")

    if request.method == "POST":
        form = RegistroEstablecimientoForm(
            request.POST, request.FILES, usuario=request.user
        )
        if form.is_valid():
            establecimiento = form.save(commit=False)
            establecimiento.propietario = request.user
            establecimiento.estado = Establecimiento.Estado.PENDIENTE
            establecimiento.save()
            messages.success(
                request,
                "Tu establecimiento ha sido registrado. Está pendiente de aprobación.",
            )
            return redirect("restaurantes:mi_establecimiento")
    else:
        form = RegistroEstablecimientoForm(usuario=request.user)

    return render(request, "restaurantes/registro.html", {"form": form})


@rol_requerido("RESTAURANTE")
def mi_establecimiento(request):
    """Muestra los datos del establecimiento del propietario y su estado.

    Si no tiene establecimiento registrado, muestra un aviso con enlace al
    formulario de registro.
    """
    try:
        establecimiento = request.user.establecimiento
    except Establecimiento.DoesNotExist:
        establecimiento = None

    return render(
        request,
        "restaurantes/mi_establecimiento.html",
        {"establecimiento": establecimiento},
    )


@rol_requerido("RESTAURANTE")
def editar_establecimiento(request):
    """Edita los datos del establecimiento del propietario sin modificar el estado.

    Solo el propietario puede editar su propio establecimiento.
    Si intenta acceder sin tener uno, redirige a registro.
    """
    try:
        establecimiento = request.user.establecimiento
    except Establecimiento.DoesNotExist:
        return redirect("restaurantes:registro")

    if request.method == "POST":
        antes = tomar_instantanea(establecimiento, CAMPOS_REVISION_LOCAL)
        form = EdicionEstablecimientoForm(
            request.POST, request.FILES, instance=establecimiento
        )
        if form.is_valid():
            # `estado` no está en Meta.fields: el propietario nunca lo cambia
            # directamente. Solo vuelve a revisión si cambió algo que se verifica.
            guardado = form.save()
            cambiados = campos_modificados(antes, guardado, CAMPOS_REVISION_LOCAL)
            if cambiados and guardado.estado != Establecimiento.Estado.PENDIENTE:
                guardado.volver_a_revision()
                messages.warning(
                    request,
                    "Guardamos tus cambios. Como modificaste datos o la foto del local, "
                    "volvió a revisión y no se verá en el catálogo hasta que el "
                    "administrador lo apruebe de nuevo.",
                )
            else:
                messages.success(request, "Los datos de tu establecimiento han sido actualizados.")
            return redirect("restaurantes:mi_establecimiento")
    else:
        form = EdicionEstablecimientoForm(instance=establecimiento)

    return render(
        request,
        "restaurantes/editar.html",
        {"form": form, "establecimiento": establecimiento},
    )


# ---------------------------------------------------------------------------
# TB-06 — Vistas del ADMIN
# ---------------------------------------------------------------------------

@rol_requerido("ADMIN")
def panel_administracion(request):
    """Panel principal del rol ADMIN con resumen de establecimientos.

    El ADMIN de MIKU administra la revisión de establecimientos mediante el
    campo rol. Este panel no requiere is_staff ni concede acceso al Django Admin.
    """
    resumen = {
        "pendientes": Establecimiento.objects.filter(
            estado=Establecimiento.Estado.PENDIENTE
        ).count(),
        "aprobados": Establecimiento.objects.filter(
            estado=Establecimiento.Estado.APROBADO
        ).count(),
        "rechazados": Establecimiento.objects.filter(
            estado=Establecimiento.Estado.RECHAZADO
        ).count(),
    }
    recientes = Establecimiento.objects.order_by("-creado_en")[:5]
    from platos.models import Plato  # import local: platos depende de restaurantes

    platos_pendientes = Plato.objects.filter(estado=Plato.Estado.PENDIENTE).count()
    return render(
        request,
        "restaurantes/panel_administracion.html",
        {"resumen": resumen, "recientes": recientes, "platos_pendientes": platos_pendientes},
    )


@rol_requerido("ADMIN")
def lista_establecimientos(request):
    """Listado administrativo con filtro por estado y fotografía del local."""
    estado = request.GET.get("estado", "TODOS").strip().upper()
    estados_validos = {valor for valor, _etiqueta in Establecimiento.Estado.choices}

    establecimientos = (
        Establecimiento.objects.select_related("propietario").order_by("-creado_en")
    )
    if estado in estados_validos:
        establecimientos = establecimientos.filter(estado=estado)
    else:
        estado = "TODOS"

    return render(
        request,
        "restaurantes/establecimientos.html",
        {
            "establecimientos": establecimientos,
            "estado_seleccionado": estado,
            "estados": Establecimiento.Estado.choices,
        },
    )


@rol_requerido("ADMIN")
def lista_pendientes(request):
    """Lista de establecimientos en estado PENDIENTE para revisión del ADMIN."""
    pendientes = Establecimiento.objects.filter(
        estado=Establecimiento.Estado.PENDIENTE
    ).select_related("propietario")
    return render(
        request,
        "restaurantes/pendientes.html",
        {"pendientes": pendientes},
    )


@rol_requerido("ADMIN")
def aprobar_establecimiento(request, pk):
    """Aprueba un establecimiento PENDIENTE. Solo acepta POST."""
    if request.method != "POST":
        return redirect("restaurantes:pendientes")

    establecimiento = get_object_or_404(Establecimiento, pk=pk)

    if establecimiento.estado != Establecimiento.Estado.PENDIENTE:
        messages.error(
            request,
            "Solo se pueden aprobar establecimientos en estado PENDIENTE.",
        )
        return redirect("restaurantes:pendientes")

    establecimiento.estado = Establecimiento.Estado.APROBADO
    establecimiento.save(update_fields=["estado", "actualizado_en"])
    messages.success(
        request,
        f"El establecimiento «{establecimiento.nombre}» ha sido aprobado.",
    )
    return redirect("restaurantes:pendientes")


@rol_requerido("ADMIN")
def rechazar_establecimiento(request, pk):
    """Rechaza un establecimiento PENDIENTE. Solo acepta POST."""
    if request.method != "POST":
        return redirect("restaurantes:pendientes")

    establecimiento = get_object_or_404(Establecimiento, pk=pk)

    if establecimiento.estado != Establecimiento.Estado.PENDIENTE:
        messages.error(
            request,
            "Solo se pueden rechazar establecimientos en estado PENDIENTE.",
        )
        return redirect("restaurantes:pendientes")

    motivo = (request.POST.get("motivo") or "").strip()
    if len(motivo) < MOTIVO_MIN or len(motivo) > MOTIVO_MAX:
        messages.error(
            request,
            f"Para rechazar, escribe el motivo ({MOTIVO_MIN} a {MOTIVO_MAX} caracteres) "
            "para que el propietario sepa qué corregir.",
        )
        return redirect("restaurantes:pendientes")

    establecimiento.estado = Establecimiento.Estado.RECHAZADO
    establecimiento.motivo_rechazo = motivo
    establecimiento.save(update_fields=["estado", "motivo_rechazo", "actualizado_en"])
    messages.success(
        request,
        f"El establecimiento «{establecimiento.nombre}» ha sido rechazado.",
    )
    return redirect("restaurantes:pendientes")


@rol_requerido("ADMIN")
def devolver_a_revision(request, pk):
    """Retira un establecimiento APROBADO del catálogo y lo deja PENDIENTE.

    Sirve cuando el ADMIN necesita verificarlo otra vez. Solo acepta POST.
    """
    if request.method != "POST":
        return redirect("restaurantes:lista_establecimientos")

    establecimiento = get_object_or_404(Establecimiento, pk=pk)
    if establecimiento.estado != Establecimiento.Estado.APROBADO:
        messages.error(request, "Solo se puede devolver a revisión un establecimiento APROBADO.")
        return redirect("restaurantes:lista_establecimientos")

    establecimiento.volver_a_revision()
    messages.success(
        request,
        f"«{establecimiento.nombre}» volvió a revisión y ya no se muestra en el catálogo.",
    )
    return redirect("restaurantes:lista_establecimientos")
