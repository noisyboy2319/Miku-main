# Requisitos: verificación de platos y locales

## Objetivo
Evitar problemas de contenido (fotos, nombres o datos inadecuados) haciendo que el administrador verifique
los **platos** igual que los locales, y que cualquier cambio importante vuelva a pasar por revisión.

## Reglas
1. Un plato nuevo nace en estado **PENDIENTE** («En revisión»). Solo el ADMIN lo pasa a APROBADO o RECHAZADO.
2. Rechazar un plato exige un **motivo** (10 a 500 caracteres), visible para el restaurante.
3. En el catálogo público solo se muestran platos **APROBADOS**, **DISPONIBLES** y de un local **APROBADO**.
4. **Un plato vuelve a PENDIENTE** (y se oculta) cuando su propietario cambia el **nombre, la descripción o la foto**
   (incluido quitarla). Un plato RECHAZADO que se corrige también vuelve a PENDIENTE, sin el motivo anterior.
5. Cambiar **precio, categoría o disponibilidad** no pide revisión. Marcar un plato como agotado nunca cambia su verificación.
6. **Un local vuelve a PENDIENTE** (y se oculta junto con sus platos) cuando su propietario cambia el **nombre,
   descripción, dirección, teléfono, correo de contacto o foto**. Un local RECHAZADO que se corrige vuelve a PENDIENTE.
7. El ADMIN puede **retirar** un plato o un local APROBADO (lo deja PENDIENTE) cuando necesita verificarlo de nuevo.
8. Guardar sin cambios en esos campos no altera el estado.

## Cambios de regla frente a R1
- Antes: «editar el perfil no requiere una nueva aprobación y conserva el estado» → ahora solo si no cambian los campos verificables.
- Antes: los platos no tenían verificación → ahora la tienen.
- Los platos que ya existían al actualizar se conservan como APROBADOS (migración `platos/0002`).

## Pendiente / decisiones abiertas
- Los campos que disparan la revisión están en `restaurantes/revision.py` (`CAMPOS_REVISION_LOCAL` y `CAMPOS_REVISION_PLATO`); el equipo puede sumar o quitar campos (por ejemplo el precio).
- No hay notificación por correo al restaurante cuando se aprueba o rechaza.
