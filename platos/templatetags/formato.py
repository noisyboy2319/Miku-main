"""Filtros de plantilla para dar formato uniforme a los precios de MIKU."""
from decimal import Decimal, InvalidOperation

from django import template

register = template.Library()


@register.filter
def soles(valor):
    """Devuelve el precio como «S/ 12.50» (siempre 2 decimales y punto decimal).

    Se usa en todas las pantallas para que un mismo precio se vea igual en
    listas, detalles y formularios (hallazgo HU-08 de la matriz de fricción).
    """
    try:
        return f"S/ {Decimal(valor):.2f}"
    except (InvalidOperation, TypeError, ValueError):
        return ""


@register.filter
def decimal_punto(valor):
    """Devuelve el número con 2 decimales y punto, sin símbolo de moneda."""
    try:
        return f"{Decimal(valor):.2f}"
    except (InvalidOperation, TypeError, ValueError):
        return ""
