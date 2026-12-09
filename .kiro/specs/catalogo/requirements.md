# Requirements Document — Catálogo Público (Release 2)

## Introducción

Esta especificación define el catálogo público de MIKU para el Release 2. Su objetivo es permitir que visitantes y usuarios consulten establecimientos gastronómicos de Ayacucho que hayan sido aprobados por ADMIN, así como los platos disponibles publicados por esos establecimientos.

El catálogo es de solo lectura. No incorpora pedidos, reservas, pagos, reseñas ni edición de información por parte de clientes.

## Roles relevantes

- **Visitante:** persona sin iniciar sesión. Puede consultar el catálogo público.
- **CLIENTE:** usuario autenticado que puede consultar el catálogo público.
- **RESTAURANTE:** puede consultar el catálogo público y conserva sus funciones de gestión R1 en sus rutas privadas.
- **ADMIN:** accede al panel de administración de MIKU, revisa establecimientos pendientes y puede aprobarlos o rechazarlos según las reglas de R1. También puede consultar el catálogo público en modo de solo lectura.

## Responsabilidades por rol en el Release 2

| Rol | Acciones permitidas | Restricciones |
|---|---|---|
| ADMIN | Acceder al panel MIKU, revisar solicitudes pendientes, aprobar/rechazar establecimientos y consultar el catálogo. | No administra los platos del propietario desde el catálogo público. |
| RESTAURANTE | Consultar el catálogo y gestionar únicamente su propio establecimiento y sus propios platos mediante las rutas privadas de R1. | No puede aprobar establecimientos ni modificar registros de otros locales. |
| CLIENTE | Consultar restaurantes y platos publicados. | No puede registrar, editar ni eliminar establecimientos o platos. |
| Visitante | Consultar el catálogo público sin iniciar sesión. | Solo lectura. |

El panel de MIKU para el rol ADMIN está en `/restaurantes/administracion/`. La consola integrada de Django en `/admin/` es independiente y requiere `is_staff` o `is_superuser`; el campo `rol=ADMIN` no concede por sí mismo acceso a esa consola.

## Historias de usuario

- **R2-HU01:** Como visitante, quiero ver los establecimientos aprobados para descubrir opciones gastronómicas locales.
- **R2-HU02:** Como visitante, quiero abrir el perfil de un establecimiento para conocer su descripción y datos de contacto.
- **R2-HU03:** Como visitante, quiero consultar los platos disponibles de un establecimiento aprobado para conocer su oferta.
- **R2-HU04:** Como visitante, quiero ver el detalle de un plato para revisar su descripción, categoría y precio.
- **R2-HU05:** Como visitante, quiero buscar establecimientos por nombre o descripción para encontrar opciones relevantes.
- **R2-HU06:** Como visitante, quiero buscar platos por nombre, descripción o establecimiento para encontrar una comida.
- **R2-HU07:** Como visitante, quiero filtrar platos por categoría y rango de precio para acotar los resultados.
- **R2-HU08:** Como visitante, quiero navegar los resultados paginados y desde un dispositivo móvil para consultar el catálogo con facilidad.

## Glosario

- **Establecimiento aprobado:** registro cuyo campo `estado` es `APROBADO`.
- **Plato disponible:** registro cuyo campo `disponible` es `True`.
- **Catálogo público:** vistas de consulta sin autenticación y sin operaciones de escritura.
- **Visibilidad pública:** un establecimiento se publica solo cuando está aprobado; un plato se publica solo cuando está disponible y pertenece a un establecimiento aprobado.

## Requisitos funcionales

### R2-REQ-01 — Listado de establecimientos

WHEN una persona solicita el listado público de establecimientos
THE SYSTEM SHALL devolver únicamente registros `Establecimiento` con estado `APROBADO`.

### R2-REQ-02 — Perfil público del establecimiento

WHEN una persona solicita el detalle de un establecimiento aprobado
THE SYSTEM SHALL mostrar nombre, descripción, dirección, teléfono, correo de contacto y los platos disponibles asociados.

WHEN una persona solicita el detalle de un establecimiento PENDIENTE, RECHAZADO o inexistente
THE SYSTEM SHALL responder como recurso no encontrado (HTTP 404).

### R2-REQ-03 — Visibilidad de platos

WHEN el catálogo consulta platos para una lista pública, el perfil de un establecimiento o el detalle de un plato
THE SYSTEM SHALL incluir únicamente platos con `disponible=True` cuyo establecimiento tenga `estado=APROBADO`.

WHEN una persona solicita el detalle de un plato no disponible, inexistente o perteneciente a un establecimiento no aprobado
THE SYSTEM SHALL responder HTTP 404.

### R2-REQ-04 — Búsqueda de establecimientos

WHEN una persona envía un término de búsqueda de establecimientos
THE SYSTEM SHALL buscar coincidencias parciales sin distinguir mayúsculas/minúsculas en nombre o descripción, dentro del conjunto de establecimientos aprobados.

### R2-REQ-05 — Búsqueda de platos

WHEN una persona envía un término de búsqueda de platos
THE SYSTEM SHALL buscar coincidencias parciales sin distinguir mayúsculas/minúsculas en nombre o descripción del plato o nombre del establecimiento, dentro del conjunto de platos públicamente visibles.

### R2-REQ-06 — Filtros del catálogo de platos

WHEN una persona selecciona una categoría válida
THE SYSTEM SHALL devolver solo platos de esa categoría.

WHEN una persona introduce un precio mínimo o máximo válido y no negativo
THE SYSTEM SHALL aplicar los límites inclusivos correspondientes al precio.

WHEN el precio introducido no es válido o el mínimo supera al máximo
THE SYSTEM SHALL mostrar un mensaje de validación y evitar un error interno del servidor.

### R2-REQ-07 — Paginación

WHEN el resultado excede el tamaño de página configurado
THE SYSTEM SHALL dividirlo en páginas y permitir navegar entre ellas conservando los filtros y términos de búsqueda.

### R2-REQ-08 — Acceso y permisos

WHEN una persona no autenticada o un usuario con cualquier rol consulta las rutas públicas del catálogo
THE SYSTEM SHALL permitir la lectura.

WHEN un CLIENTE intenta acceder a rutas privadas de gestión de establecimientos o platos
THE SYSTEM SHALL conservar las restricciones de acceso de R1 y denegar la operación.

WHEN cualquier persona consulta el catálogo
THE SYSTEM SHALL impedir que las vistas públicas creen, editen o eliminen establecimientos o platos.

### R2-REQ-09 — Adaptación móvil

WHEN una persona consulta las páginas del catálogo desde un dispositivo móvil
THE SYSTEM SHALL adaptar navegación, formularios y tarjetas al ancho disponible sin requerir desplazamiento horizontal de la página.

## Criterios de aceptación

| ID | Condición de prueba | Resultado esperado |
|---|---|---|
| R2-CA01 | Existen establecimientos APROBADO, PENDIENTE y RECHAZADO. | Solo se listan los APROBADOS. |
| R2-CA02 | Se solicita el detalle de un establecimiento no aprobado. | HTTP 404. |
| R2-CA03 | Un establecimiento aprobado tiene platos disponibles y no disponibles. | Solo se muestran los disponibles. |
| R2-CA04 | Se solicita el detalle de un plato no disponible. | HTTP 404. |
| R2-CA05 | Se busca establecimiento por texto parcial. | Coincidencias solo dentro de establecimientos aprobados. |
| R2-CA06 | Se busca plato por nombre o establecimiento. | Coincidencias solo dentro de platos públicamente visibles. |
| R2-CA07 | Se filtra por categoría y precios. | La respuesta respeta todos los filtros válidos. |
| R2-CA08 | Se envía texto como precio o un rango invertido. | Se muestra un aviso; no ocurre error 500. |
| R2-CA09 | Hay más resultados que el tamaño de página. | Se muestra paginación y se conservan filtros al cambiar de página. |
| R2-CA10 | Se abre el catálogo sin iniciar sesión. | Las rutas de lectura responden correctamente. |
| R2-CA11 | Se abren las páginas desde un ancho móvil. | Contenido adaptable y controles utilizables. |

## Criterio de aceptación adicional del rol ADMIN

| ID | Condición de prueba | Resultado esperado |
|---|---|---|
| R2-CA12 | Un usuario con rol ADMIN inicia sesión. | Es redirigido al panel de administración de MIKU. |
| R2-CA13 | CLIENTE o RESTAURANTE intenta abrir el panel ADMIN. | El servidor responde HTTP 403. |
| R2-CA14 | Un ADMIN consulta el catálogo público. | Puede consultar solo los mismos establecimientos aprobados y platos disponibles que cualquier otro visitante. |

## Fuera de alcance de R2

- Carrito, pedidos, aceptación de pedidos, historial y seguimiento.
- Reservas.
- Pagos, comisiones y suscripciones.
- Favoritos, reseñas y calificaciones.
- Geolocalización, mapas y recomendaciones personalizadas.
- Gestión de horarios, pedidos, pagos, geolocalización, reservas y funciones avanzadas no incluidas en este release. La fotografía del establecimiento se incorpora como mejora complementaria de R2.


### Presentación visual y revisión administrativa de establecimientos
- **R2-REQ-10 — Fotografía del establecimiento:** el registro y la edición deben permitir al propietario cargar una imagen JPG o PNG de hasta 5 MB. La fotografía será opcional. El catálogo y el detalle públicos mostrarán la fotografía solo para locales aprobados; si falta, mostrarán un marcador visual.
- **R2-REQ-11 — Filtro administrativo:** el ADMIN podrá consultar todos los establecimientos y filtrar por TODOS, PENDIENTE, APROBADO y RECHAZADO. La lista mostrará la fotografía cuando exista. Solo los registros PENDIENTE ofrecerán las acciones Aprobar y Rechazar.
- **R2-REQ-12 — Fondo de interfaz:** las páginas del sistema utilizarán un fondo azul claro y una navegación principal azul, manteniendo contraste suficiente para la lectura.

| ID | Condición de prueba | Resultado esperado |
|---|---|---|
| R2-CA15 | Un propietario sube una foto JPG o PNG de hasta 5 MB. | La imagen se guarda y aparece en la página del local y en el catálogo cuando está aprobado. |
| R2-CA16 | El local no tiene fotografía. | Catálogo, perfil y panel ADMIN muestran un marcador alternativo sin error. |
| R2-CA17 | ADMIN selecciona PENDIENTE en el filtro. | Solo aparecen registros PENDIENTE con opción de aprobar o rechazar. |
| R2-CA18 | ADMIN selecciona APROBADO, RECHAZADO o TODOS. | La lista muestra únicamente el estado seleccionado o todos los registros. |
| R2-CA19 | Usuario sin rol ADMIN intenta acceder al listado administrativo. | El servidor deniega el acceso con HTTP 403 o redirige al login si no está autenticado. |
| R2-CA20 | Se abre una página del sistema. | El fondo general es azul claro y la navegación principal azul. |
