# Requirements Document

## Introduction

Esta especificación cubre la gestión de platos de MIKU para el Release 1 (R1.5).
Permite a los usuarios con rol RESTAURANTE registrar, consultar, editar, eliminar y
gestionar la disponibilidad de los platos de su propio establecimiento,
independientemente del estado de aprobación del establecimiento.

### Alcance
- **Incluido (R1.5):** registro, consulta, edición, eliminación y gestión de
  disponibilidad de platos; restricciones de acceso por rol y propiedad; validaciones
  de formulario; manejo de fotografía (JPEG/PNG, máx. 5 MB, opcional).
- **Excluido (spec separada):** consulta y búsqueda pública de platos (R2).
- **También fuera de R1:** inventario, pedidos, reservas, pagos, promociones,
  calificaciones de platos.

### Roles relevantes
- **RESTAURANTE**: registra y administra los platos de su propio establecimiento.
  Puede gestionar platos sin importar si su establecimiento está PENDIENTE, APROBADO
  o RECHAZADO.
- **ADMIN**: no gestiona platos desde la aplicación; puede acceder al panel de
  Django admin como en el resto del sistema.
- **CLIENTE**: no puede registrar ni administrar platos.

### Historias de usuario
- Como usuario RESTAURANTE, quiero registrar platos en mi establecimiento para
  que mis clientes puedan consultarlos.
- Como usuario RESTAURANTE, quiero consultar la lista de platos de mi
  establecimiento.
- Como usuario RESTAURANTE, quiero editar los datos de un plato propio.
- Como usuario RESTAURANTE, quiero eliminar un plato propio.
- Como usuario RESTAURANTE, quiero marcar un plato como disponible o no disponible.
- Como sistema, debo impedir que un RESTAURANTE acceda o modifique platos ajenos.
- Como sistema, debo impedir que ADMIN y CLIENTE usen las funciones de gestión
  de platos reservadas al restaurante.

## Glossary

- **Plato:** entidad que representa un ítem del menú de un establecimiento; siempre
  asociada a exactamente un `Establecimiento`.
- **Establecimiento propietario:** el `Establecimiento` al que pertenece el plato,
  que a su vez pertenece al usuario RESTAURANTE autenticado.
- **Disponibilidad:** campo booleano del plato que indica si está activo en el menú.
  El propietario puede alternarlo sin restricciones adicionales.
- **Fotografía:** imagen opcional (JPEG o PNG, máximo 5 MB) asociada al plato. Si
  no se sube, el plato sigue siendo válido. Se almacena localmente mediante
  `MEDIA_ROOT`/`MEDIA_URL` usando `ImageField` de Django (requiere Pillow).
- **Precio:** valor decimal con dos decimales, mínimo 0.00, sin máximo definido,
  en soles (PEN). No puede ser negativo ni no numérico.
- **Categoría:** clasificación del plato dentro del menú; una de las siguientes
  opciones cerradas: Entrada, Plato de fondo, Postre, Bebida, Otro.
- **Plato propio:** plato cuyo establecimiento propietario pertenece al usuario
  RESTAURANTE autenticado.
- **Plato ajeno:** plato cuyo establecimiento propietario pertenece a otro usuario.

## Requirements

### Registro de platos

WHEN un usuario RESTAURANTE con establecimiento registrado envía datos válidos de
un nuevo plato (nombre, descripción, precio, categoría; fotografía opcional)
THE SYSTEM SHALL crear el plato asociado a su establecimiento

WHEN un usuario RESTAURANTE envía el formulario de registro de plato con campos
obligatorios vacíos
THE SYSTEM SHALL mostrar errores de validación por campo y no crear el plato

WHEN un usuario RESTAURANTE envía un precio con valor negativo
THE SYSTEM SHALL mostrar un error de validación y no crear el plato

WHEN un usuario RESTAURANTE envía un precio con formato no numérico
THE SYSTEM SHALL mostrar un error de validación y no crear el plato

WHEN un usuario RESTAURANTE sube una fotografía con formato distinto a JPEG o PNG
THE SYSTEM SHALL mostrar un error de validación y no crear el plato

WHEN un usuario RESTAURANTE sube una fotografía que supera los 5 MB
THE SYSTEM SHALL mostrar un error de validación y no crear el plato

WHEN un usuario RESTAURANTE sin establecimiento registrado intenta registrar un
plato
THE SYSTEM SHALL denegar la operación e indicar que primero debe registrar su
establecimiento

WHEN un usuario CLIENTE, ADMIN o no autenticado intenta acceder al registro de
platos
THE SYSTEM SHALL denegar el acceso

### Consulta de platos propios

WHEN un usuario RESTAURANTE solicita la lista de platos de su establecimiento
THE SYSTEM SHALL mostrar únicamente los platos pertenecientes a su establecimiento

WHEN un usuario RESTAURANTE sin platos registrados consulta su lista de platos
THE SYSTEM SHALL mostrar un mensaje indicando que no hay platos registrados

WHEN un usuario CLIENTE, ADMIN o no autenticado intenta acceder a la gestión de
platos de un establecimiento
THE SYSTEM SHALL denegar el acceso

### Edición de platos

WHEN un usuario RESTAURANTE envía datos válidos de edición de un plato propio
THE SYSTEM SHALL actualizar los datos del plato

WHEN un usuario RESTAURANTE envía datos de edición con campos obligatorios vacíos
THE SYSTEM SHALL mostrar errores de validación por campo y no actualizar el plato

WHEN un usuario RESTAURANTE envía un precio negativo en la edición
THE SYSTEM SHALL mostrar un error de validación y no actualizar el plato

WHEN un usuario RESTAURANTE sube una fotografía con formato distinto a JPEG o PNG
al editar un plato
THE SYSTEM SHALL mostrar un error de validación y no actualizar el plato

WHEN un usuario RESTAURANTE sube una fotografía que supera los 5 MB al editar un
plato
THE SYSTEM SHALL mostrar un error de validación y no actualizar el plato

WHEN un usuario RESTAURANTE intenta editar un plato ajeno
THE SYSTEM SHALL denegar el acceso con error 403

### Eliminación de platos

WHEN un usuario RESTAURANTE confirma la eliminación de un plato propio
THE SYSTEM SHALL eliminar el plato de forma permanente

WHEN un usuario RESTAURANTE intenta eliminar un plato ajeno
THE SYSTEM SHALL denegar el acceso con error 403

### Disponibilidad de platos

WHEN un usuario RESTAURANTE cambia la disponibilidad de un plato propio
THE SYSTEM SHALL actualizar el campo de disponibilidad del plato

WHEN un usuario RESTAURANTE intenta cambiar la disponibilidad de un plato ajeno
THE SYSTEM SHALL denegar el acceso con error 403

### Fotografía

WHEN un usuario RESTAURANTE sube una fotografía JPEG o PNG de máximo 5 MB al
registrar o editar un plato
THE SYSTEM SHALL almacenar la fotografía asociada al plato mediante ImageField

WHEN un usuario RESTAURANTE no sube fotografía al registrar o editar un plato
THE SYSTEM SHALL aceptar el plato sin fotografía y continuar con el flujo normal

### Visibilidad pública

WHEN el sistema devuelve platos para consultas públicas (R2)
THE SYSTEM SHALL incluir únicamente los platos con disponibilidad activa
pertenecientes a establecimientos en estado APROBADO

> Esta regla es responsabilidad de R2. R1.5 no implementa vistas públicas; solo
> establece el modelo y la lógica de gestión interna.

### Casos límite y manejo de errores
- RESTAURANTE sin establecimiento intenta registrar plato (operación denegada).
- Campos obligatorios vacíos en registro o edición.
- Precio negativo o no numérico.
- Fotografía con formato distinto a JPEG/PNG.
- Fotografía que supera 5 MB.
- RESTAURANTE intenta acceder, editar, eliminar o cambiar disponibilidad de plato
  ajeno (403).
- ADMIN o CLIENTE intentan acceder a cualquier ruta de gestión de platos (403).
- Usuario no autenticado intenta acceder (redirige a `/login/`).
- Eliminación de plato inexistente (404).

## Acceptance Criteria

| ID | Caso | Resultado esperado |
|----|------|--------------------|
| TC-P-01 | Registro válido con fotografía JPEG/PNG ≤ 5 MB | Plato creado con fotografía; redirige a lista de platos |
| TC-P-02 | Registro válido sin fotografía | Plato creado sin fotografía; redirige a lista de platos |
| TC-P-03 | Registro con campos obligatorios vacíos | Errores por campo; no se crea el plato |
| TC-P-04 | Registro con precio negativo | Error de validación; no se crea el plato |
| TC-P-05 | Registro con precio no numérico | Error de validación; no se crea el plato |
| TC-P-06 | Registro con fotografía de formato inválido (no JPEG/PNG) | Error de validación; no se crea el plato |
| TC-P-07 | Registro con fotografía que supera 5 MB | Error de validación; no se crea el plato |
| TC-P-08 | RESTAURANTE sin establecimiento intenta registrar | Operación denegada con mensaje |
| TC-P-09 | Consulta de platos propios | Solo aparecen platos del establecimiento del usuario |
| TC-P-10 | Consulta sin platos registrados | Mensaje de lista vacía; sin errores |
| TC-P-11 | Edición válida de plato propio | Datos actualizados; redirige a lista de platos |
| TC-P-12 | Edición con campos obligatorios vacíos | Errores por campo; no se actualiza |
| TC-P-13 | Edición con precio negativo | Error de validación; no se actualiza |
| TC-P-14 | Edición de plato ajeno | 403 |
| TC-P-15 | Eliminación de plato propio | Plato eliminado; redirige a lista de platos |
| TC-P-16 | Eliminación de plato ajeno | 403 |
| TC-P-17 | Cambio de disponibilidad de plato propio | Campo de disponibilidad actualizado |
| TC-P-18 | Cambio de disponibilidad de plato ajeno | 403 |
| TC-P-19 | CLIENTE intenta acceder a gestión de platos | 403 |
| TC-P-20 | Usuario no autenticado intenta acceder | Redirige a `/login/` |
| TC-P-21 | Filtro ORM devuelve solo platos disponibles de APROBADOS | Solo platos activos de establecimientos APROBADOS (verificación de modelo; vista pública en R2) |
