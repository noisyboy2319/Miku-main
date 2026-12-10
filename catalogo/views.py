from decimal import Decimal, InvalidOperation

from django.core.paginator import Paginator
from django.db.models import Q
from django.shortcuts import get_object_or_404, render

from platos.models import Plato
from restaurantes.models import Establecimiento


RESTAURANTES_POR_PAGINA = 9
PLATOS_POR_PAGINA = 12


def _precio_desde_parametro(valor):
    """Convierte un filtro de precio en Decimal no negativo; devuelve None si no sirve."""
    if not valor:
        return None, None
    try:
        precio = Decimal(valor)
    except (InvalidOperation, TypeError, ValueError):
        return None, "Ingresa un precio válido."
    if not precio.is_finite() or precio < 0:
        return None, "El precio debe ser un número igual o mayor que cero."
    if precio > Decimal("9999999999.99") or precio.as_tuple().exponent < -2:
        return None, "El precio no puede superar S/ 9 999 999 999.99 ni tener más de dos decimales."
    return precio, None


def lista_restaurantes(request):
    """Catálogo público. Solo incluye establecimientos aprobados."""
    termino = request.GET.get("q", "").strip()
    restaurantes = Establecimiento.objects.filter(
        estado=Establecimiento.Estado.APROBADO
    ).order_by("nombre")

    if termino:
        restaurantes = restaurantes.filter(
            Q(nombre__icontains=termino) | Q(descripcion__icontains=termino)
        )

    paginator = Paginator(restaurantes, RESTAURANTES_POR_PAGINA)
    pagina = paginator.get_page(request.GET.get("page"))
    parametros = request.GET.copy()
    parametros.pop("page", None)

    return render(
        request,
        "catalogo/restaurantes.html",
        {
            "restaurantes": pagina,
            "termino": termino,
            "query_params": parametros.urlencode(),
        },
    )


def detalle_restaurante(request, pk):
    """Perfil público de un establecimiento aprobado y su menú disponible."""
    restaurante = get_object_or_404(
        Establecimiento.objects.filter(estado=Establecimiento.Estado.APROBADO),
        pk=pk,
    )
    platos = Plato.objects.filter(
        establecimiento=restaurante,
        disponible=True,
        estado=Plato.Estado.APROBADO,
    ).order_by("categoria", "nombre")

    return render(
        request,
        "catalogo/detalle_restaurante.html",
        {"restaurante": restaurante, "platos": platos},
    )


def lista_platos(request):
    """Busca y filtra platos disponibles de establecimientos aprobados."""
    termino = request.GET.get("q", "").strip()
    categoria = request.GET.get("categoria", "").strip()
    precio_minimo_texto = request.GET.get("precio_min", "").strip()
    precio_maximo_texto = request.GET.get("precio_max", "").strip()

    platos = Plato.objects.filter(
        disponible=True,
        estado=Plato.Estado.APROBADO,
        establecimiento__estado=Establecimiento.Estado.APROBADO,
    ).select_related("establecimiento").order_by("nombre")

    if termino:
        platos = platos.filter(
            Q(nombre__icontains=termino)
            | Q(descripcion__icontains=termino)
            | Q(establecimiento__nombre__icontains=termino)
        )

    categorias_validas = {valor for valor, _etiqueta in Plato.Categoria.choices}
    if categoria in categorias_validas:
        platos = platos.filter(categoria=categoria)
    else:
        categoria = ""

    precio_minimo, error_minimo = _precio_desde_parametro(precio_minimo_texto)
    precio_maximo, error_maximo = _precio_desde_parametro(precio_maximo_texto)
    error_filtro = error_minimo or error_maximo

    if not error_filtro and precio_minimo is not None and precio_maximo is not None:
        if precio_minimo > precio_maximo:
            error_filtro = "El precio mínimo no puede ser mayor que el precio máximo."

    if not error_filtro:
        if precio_minimo is not None:
            platos = platos.filter(precio__gte=precio_minimo)
        if precio_maximo is not None:
            platos = platos.filter(precio__lte=precio_maximo)

    paginator = Paginator(platos, PLATOS_POR_PAGINA)
    pagina = paginator.get_page(request.GET.get("page"))
    parametros = request.GET.copy()
    parametros.pop("page", None)

    return render(
        request,
        "catalogo/platos.html",
        {
            "platos": pagina,
            "termino": termino,
            "categoria_seleccionada": categoria,
            "categorias": Plato.Categoria.choices,
            "precio_min": precio_minimo_texto,
            "precio_max": precio_maximo_texto,
            "error_filtro": error_filtro,
            "query_params": parametros.urlencode(),
        },
    )


def detalle_plato(request, pk):
    """Detalle público. Un plato oculto o de un local no aprobado responde 404."""
    plato = get_object_or_404(
        Plato.objects.select_related("establecimiento").filter(
            disponible=True,
            estado=Plato.Estado.APROBADO,
            establecimiento__estado=Establecimiento.Estado.APROBADO,
        ),
        pk=pk,
    )
    return render(request, "catalogo/detalle_plato.html", {"plato": plato})
