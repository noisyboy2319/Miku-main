"""Reglas compartidas de verificación (revisión) de contenido en MIKU.

Un establecimiento o un plato **vuelve a revisión** cuando su propietario cambia
datos que los clientes ven (nombre, descripción, foto, etc.). Mientras está en
revisión (estado PENDIENTE) se retira del catálogo público hasta que el
administrador lo apruebe otra vez.

Los campos que disparan la revisión están en una tupla por modelo
(`CAMPOS_REVISION`) para poder ajustarlos en un solo lugar.
"""

MOTIVO_MIN = 10
MOTIVO_MAX = 500

# Campos del local que los clientes ven o usan para contactarlo.
CAMPOS_REVISION_LOCAL = (
    "nombre", "descripcion", "direccion", "telefono", "correo_contacto", "fotografia",
)
# Campos del plato que se revisan. El precio, la categoría y la disponibilidad
# se pueden cambiar a diario sin pasar por revisión.
CAMPOS_REVISION_PLATO = ("nombre", "descripcion", "fotografia")


def _normalizar(valor):
    if hasattr(valor, "name"):  # FieldFile (fotografía)
        return valor.name or ""
    return str(valor if valor is not None else "").strip()


def tomar_instantanea(objeto, campos):
    """Guarda los valores actuales. Debe llamarse ANTES de crear el formulario,
    porque el ModelForm modifica la instancia al validar."""
    return {campo: _normalizar(getattr(objeto, campo)) for campo in campos}


def campos_modificados(antes, objeto, campos):
    """Lista los campos cuyo valor cambió respecto de la instantánea."""
    return [c for c in campos if antes[c] != _normalizar(getattr(objeto, c))]


def motivo_valido(texto):
    motivo = (texto or "").strip()
    if MOTIVO_MIN <= len(motivo) <= MOTIVO_MAX:
        return motivo
    return None
