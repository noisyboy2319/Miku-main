# Diseño: verificación de platos y locales

- **Modelo:** `Plato.estado` (PENDIENTE, APROBADO, RECHAZADO; por defecto PENDIENTE) y `Plato.motivo_rechazo`.
  Migración `platos/0002_plato_estado_verificacion`: agrega el campo con valor APROBADO para los platos existentes y luego
  cambia el valor por defecto a PENDIENTE para los nuevos.
- **Reglas compartidas:** `restaurantes/revision.py` define los campos verificables y las funciones `tomar_instantanea` y
  `campos_modificados`. La instantánea se toma **antes** de crear el formulario, porque el `ModelForm` modifica la instancia al validar.
  Se comparan los valores guardados (la foto por nombre de archivo), de modo que escribir el mismo teléfono con otro formato
  no cuenta como cambio salvo que el valor final difiera.
- **Vuelta a revisión:** `Establecimiento.volver_a_revision()` y `Plato.volver_a_revision()` ponen PENDIENTE y borran el motivo.
  Las vistas de edición avisan con un mensaje de advertencia.
- **Catálogo:** las consultas públicas filtran `estado=APROBADO` en platos, además de `disponible=True` y local APROBADO.
- **ADMIN:** `platos/revision/` (lista con filtro por estado y conteos), `aprobar`, `rechazar` (motivo) y `devolver` (solo POST,
  solo ADMIN). Para locales se añadió `restaurantes/<pk>/devolver/` y el botón «Retirar y volver a revisar».
- **Interfaz del restaurante:** columna «Verificación» en «Mis platos», avisos en los formularios de plato y de local.

## Limitaciones conocidas
- Mientras un local está en revisión, todos sus platos dejan de verse, aunque estén aprobados.
- No hay historial de revisiones ni registro de quién aprobó.
