# Diseño: correcciones de la matriz de fricción

## Decisiones técnicas
- **Un solo cambio de modelo:** `Establecimiento.motivo_rechazo` (TextField, blank, default vacío). Migración `restaurantes/0003_establecimiento_motivo_rechazo.py`. Los demás cambios son de formularios, vistas y plantillas.
- **Validación de contacto** en `ContactoEstablecimientoMixin` (`restaurantes/forms.py`), compartido por registro y edición:
  - `normalizar_telefono`: quita espacios, guiones, paréntesis y el prefijo +51 / 0051.
  - Se aceptan celulares `9XXXXXXXX` y fijos de Ayacucho `066XXXXXX`; se rechazan dígitos repetidos y secuencias (123456789, 987654321).
  - El teléfono se guarda ordenado (`966 123 456`). Teléfono y correo no pueden repetirse en otro establecimiento; al editar se excluye el propio.
  - Dirección: mínimo 8 caracteres, con letras y con número o «S/N».
- **Rechazo con motivo:** la vista `rechazar_establecimiento` valida el motivo después de comprobar que el estado es PENDIENTE. La plantilla `pendientes.html` muestra un formulario desplegable por fila.
- **Formato de precio:** filtro `soles` (`platos/templatetags/formato.py`) → `S/ 12.00`, usado en lista, catálogo y detalles.
- **Foto de plato:** `ClearableFileInput` se sustituye por `FileInput` más la casilla `quitar_fotografia` (solo si hay foto). La vista de edición conserva la lógica de borrado del archivo anterior en `transaction.on_commit`.
- **Disponibilidad:** `PlatoForm` incluye `disponible` solo al editar; al registrar el plato nace disponible, como en R1.
- **Acceso denegado:** `respuesta_403` (`usuarios/decorators.py`) renderiza `errores/403.html` con estado 403; la usan el decorador de roles y los accesos a platos ajenos.
- **Contraseña:** `includes/mostrar_password.html` añade el botón «Mostrar/Ocultar» a los campos de contraseña.

## Limitaciones conocidas
- Los teléfonos ya guardados con otro formato no se comparan contra los nuevos al detectar duplicados.
- Corrección posterior: el botón «Rechazar» de la lista «Restaurantes registrados» enviaba el rechazo sin motivo; ahora abre el cuadro de motivo como en «Pendientes».
- No se verifica que el teléfono o el correo existan realmente; solo su formato y que no estén repetidos.
