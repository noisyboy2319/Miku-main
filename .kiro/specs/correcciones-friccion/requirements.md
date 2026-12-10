# Requisitos: correcciones de la matriz de fricción de MIKU (Laboratorio 10)

## Origen
El equipo evaluador (DevuelveyGana) realizó una prueba de usabilidad cruzada del Release 1 de MIKU
(HU-01 a HU-09). Los tiempos y comentarios de la matriz provienen de un recorrido **simulado sobre
capturas del informe**, no de usuarios reales ni de la aplicación desplegada. Por eso cada corrección
se verificó contra el código actual del repositorio y no solo contra la matriz.

Alcance: solo el caso MIKU. El caso CarGoo no forma parte de este trabajo.

## Requisitos (trazabilidad hallazgo → corrección)

| ID | Hallazgo de la matriz | Sev. | Requisito | Estado |
|----|-----------------------|------|-----------|--------|
| R-F01 | HU-01: rol preseleccionado en «Cliente» sin explicación | Media | El tipo de cuenta no viene preseleccionado, es obligatorio y se explica la diferencia | Cumplido |
| R-F02 | HU-01: no se ven los requisitos de contraseña ni cómo mostrarla | Media | Requisitos visibles antes de enviar y botón «Mostrar contraseña» | Cumplido |
| R-F03 | HU-01: no se evidencia el rechazo por datos inválidos o duplicados | Media | Resumen de errores y mensaje por campo (usuario y correo duplicados) | Cumplido |
| R-F04 | HU-02: el login pide solo usuario y el registro pide correo | Media | La pantalla aclara que se usa el nombre de usuario, no el correo | Cumplido |
| R-F05 | HU-02: no hay opción de recuperar la contraseña | Media | **Pendiente (R3).** Se informa que aún no existe; no se implementa el flujo | Parcial |
| R-F06 | HU-03: la barra superior no lleva a «Mis platos» y no se ve el bloqueo | Media | Menú por rol (Mi local, Mis platos, Panel ADMIN, Pendientes) y pantalla 403 explicativa | Cumplido |
| R-F07 | HU-04: teléfono «123456789», dirección sin numeración, correo de otro local | Alta | Validar teléfono (celular de 9 dígitos o fijo 066), dirección con número o S/N y unicidad de teléfono y correo entre locales | Cumplido |
| R-F08 | HU-04: no se ve el estado «Pendiente» tras registrar | Alta | Aviso previo al registro y explicación del estado en «Mi local» | Cumplido |
| R-F09 | HU-05: no se indica el formato del teléfono ni se confirma el guardado | Baja | Ayuda bajo cada campo y mensaje de confirmación | Cumplido |
| R-F10 | HU-06: no hay motivo de rechazo | Alta | El rechazo exige un motivo (10 a 500 caracteres), visible para el propietario y el ADMIN | Cumplido |
| R-F11 | HU-06: se usa el administrador de Django | Alta | Ya existe el panel MIKU con botones Aprobar y Rechazar; se añade «Pendientes» a la barra del ADMIN | Cumplido |
| R-F12 | HU-07: no se indican JPEG/PNG, 5 MB ni que la foto es opcional | Media | Ayudas visibles en el formulario de platos | Cumplido |
| R-F13 | HU-08: «Limpiar» y ruta del archivo confusos; precio como 12.00 y 12,00 | Media | Casilla «Quitar la foto actual» solo si hay foto; formato único «S/ 12.00» en todas las pantallas | Cumplido |
| R-F14 | HU-09: no hay control visible de disponibilidad | Alta | Estado con texto («Disponible» / «Agotado») y botón explícito; casilla «Disponible hoy» al editar | Cumplido |

## Reglas que NO cambian
- Un restaurante no aprueba su propio establecimiento y el ADMIN solo cambia el estado desde PENDIENTE.
- Solo establecimientos APROBADOS y platos DISPONIBLES se muestran en el catálogo.
- La disponibilidad del plato la controla el restaurante; no se confunde con la aprobación.
- El registro público no permite crear cuentas ADMIN.

## Cambios de regla (autorizados por esta solicitud)
- Rechazar un establecimiento ahora **exige motivo** (antes no existía). Un nuevo campo `motivo_rechazo` y la migración `0003`.
- Teléfono, dirección y correo de contacto del local se validan al registrar y al editar.
