# Requirements Document

## Introduction

Esta especificación cubre el módulo de gestión de restaurantes de MIKU para el
Release 1 (R1.3, R1.4). Permite a los usuarios con rol RESTAURANTE registrar y
administrar la información de su establecimiento, y a los usuarios con rol ADMIN
revisar, aprobar o rechazar los establecimientos en estado PENDIENTE.

### Alcance
- **Incluido (R1.3, R1.4):** registro de establecimiento, consulta y edición por
  el propietario, flujo de aprobación por ADMIN (estados PENDIENTE, APROBADO,
  RECHAZADO), restricciones de acceso por rol.
- **Excluido (spec separada):** gestión de platos (R1.5), consulta y búsqueda
  pública de restaurantes y platos (R2).
- **También fuera de R1:** múltiples establecimientos por usuario, horarios,
  geolocalización, reservas, pagos, reseñas y promociones. La fotografía del
  establecimiento se incorpora posteriormente como mejora complementaria de R2.

### Roles relevantes
- **RESTAURANTE**: registra su establecimiento y gestiona su información.
- **ADMIN**: accede al panel de administración de MIKU, consulta el resumen de
  establecimientos y aprueba o rechaza registros en estado PENDIENTE.
- **CLIENTE**: no puede registrar ni administrar establecimientos.

### Historias de usuario
- Como usuario RESTAURANTE, quiero registrar mi establecimiento para que aparezca
  en la plataforma una vez aprobado.
- Como usuario RESTAURANTE, quiero consultar y editar la información de mi
  establecimiento sin necesidad de reaprobación.
- Como usuario RESTAURANTE, quiero ver el estado actual de mi establecimiento.
- Como usuario ADMIN, quiero acceder a un panel de administración para consultar
  el resumen de establecimientos y entrar a la cola de revisión.
- Como usuario ADMIN, quiero ver la lista de establecimientos pendientes para
  revisarlos.
- Como usuario ADMIN, quiero aprobar o rechazar un establecimiento pendiente.
- Como sistema, debo impedir que un RESTAURANTE gestione establecimientos ajenos.
- Como sistema, debo impedir que los CLIENTE accedan a la gestión de
  establecimientos.

## Glossary

- **Establecimiento:** entidad que representa un restaurante registrado en MIKU,
  asociada a exactamente un usuario con rol RESTAURANTE.
- **Estado:** situación actual del establecimiento; uno de PENDIENTE, APROBADO o
  RECHAZADO. Solo el ADMIN puede cambiar el estado, y únicamente desde PENDIENTE.
- **PENDIENTE:** estado inicial y único estado desde el que el ADMIN puede actuar;
  el establecimiento no es visible públicamente.
- **APROBADO:** estado asignado por un ADMIN; habilita la visibilidad pública del
  establecimiento.
- **RECHAZADO:** estado asignado por un ADMIN; el establecimiento no es visible
  públicamente.
- **Propietario:** usuario con rol RESTAURANTE al que está asociado el
  establecimiento.
- **Edición:** modificación de los campos de información del establecimiento
  (nombre, descripción, dirección, teléfono, correo de contacto) por el
  propietario; no altera el estado.

## Requirements

### Registro de establecimiento

WHEN un usuario RESTAURANTE sin establecimiento registrado envía los datos válidos
del establecimiento (nombre, descripción, dirección, teléfono, correo de contacto)
THE SYSTEM SHALL crear el establecimiento en estado PENDIENTE asociado a ese usuario

WHEN un usuario RESTAURANTE que ya tiene un establecimiento registrado intenta
registrar otro
THE SYSTEM SHALL rechazar el registro y mostrar un error indicando que ya existe
un establecimiento asociado a su cuenta

WHEN un usuario RESTAURANTE envía el formulario de registro con campos obligatorios
vacíos
THE SYSTEM SHALL mostrar errores de validación por campo y no crear el
establecimiento

WHEN un usuario RESTAURANTE envía el formulario de registro con un correo de
contacto de formato inválido
THE SYSTEM SHALL mostrar un error de formato y no crear el establecimiento

WHEN un usuario CLIENTE o no autenticado intenta acceder al registro de
establecimientos
THE SYSTEM SHALL denegar el acceso

### Consulta y edición por el propietario

WHEN un usuario RESTAURANTE propietario solicita ver la información de su
establecimiento
THE SYSTEM SHALL mostrar los datos actuales del establecimiento incluyendo su
estado (PENDIENTE, APROBADO o RECHAZADO)

WHEN un usuario RESTAURANTE propietario envía datos válidos de edición de su
establecimiento
THE SYSTEM SHALL actualizar la información del establecimiento y conservar su
estado actual sin modificarlo

WHEN un usuario RESTAURANTE propietario sin establecimiento registrado intenta
acceder a la vista de su establecimiento
THE SYSTEM SHALL indicar que no tiene establecimiento registrado y ofrecer la
opción de registrar uno

WHEN un usuario RESTAURANTE intenta editar el establecimiento de otro usuario
THE SYSTEM SHALL denegar el acceso con error 403

WHEN un usuario CLIENTE o no autenticado intenta acceder a la gestión de un
establecimiento
THE SYSTEM SHALL denegar el acceso

### Panel de administración

WHEN un usuario ADMIN inicia sesión o solicita el panel de administración de MIKU
THE SYSTEM SHALL mostrar un resumen de establecimientos pendientes, aprobados y rechazados, además de accesos a la cola de revisión y al catálogo público

WHEN un usuario CLIENTE, RESTAURANTE o visitante intenta acceder al panel ADMIN
THE SYSTEM SHALL denegar el acceso con HTTP 403 para usuarios autenticados sin el rol y redirigir a login a visitantes

### Flujo de aprobación

WHEN un usuario ADMIN solicita la lista de establecimientos pendientes
THE SYSTEM SHALL mostrar todos los establecimientos en estado PENDIENTE

WHEN un usuario ADMIN aprueba un establecimiento en estado PENDIENTE
THE SYSTEM SHALL cambiar su estado a APROBADO

WHEN un usuario ADMIN rechaza un establecimiento en estado PENDIENTE
THE SYSTEM SHALL cambiar su estado a RECHAZADO

WHEN un usuario ADMIN intenta aprobar o rechazar un establecimiento que no está en
estado PENDIENTE
THE SYSTEM SHALL rechazar la acción y mostrar un error indicando que solo se
pueden gestionar establecimientos pendientes

WHEN un usuario RESTAURANTE o CLIENTE intenta acceder a la vista de aprobación
THE SYSTEM SHALL denegar el acceso con error 403

### Visibilidad pública

WHEN el sistema devuelve establecimientos para consultas públicas (R2)
THE SYSTEM SHALL incluir únicamente los establecimientos en estado APROBADO

### Estados y reglas de negocio

WHEN el sistema crea un establecimiento
THE SYSTEM SHALL asignarle el estado PENDIENTE

WHEN el propietario edita la información de su establecimiento
THE SYSTEM SHALL conservar el estado actual del establecimiento sin modificarlo

WHEN el sistema cambia el estado de un establecimiento
THE SYSTEM SHALL registrar únicamente uno de los estados válidos: PENDIENTE,
APROBADO o RECHAZADO

### Casos límite y manejo de errores
- Usuario RESTAURANTE sin establecimiento accede a la vista de gestión.
- Usuario RESTAURANTE intenta registrar un segundo establecimiento.
- Usuario RESTAURANTE intenta editar el establecimiento de otro usuario (403).
- Usuario CLIENTE intenta acceder a cualquier ruta de gestión de restaurantes.
- Usuario no autenticado intenta acceder a cualquier ruta de gestión.
- ADMIN intenta aprobar o rechazar un establecimiento que no está en estado
  PENDIENTE (error; no se modifica el estado).
- Campos obligatorios del formulario de registro o edición vacíos o inválidos.
- Correo de contacto con formato inválido.


### Fotografía del establecimiento (mejora R2)

- Como usuario RESTAURANTE, quiero subir una fotografía de mi local para que los visitantes puedan reconocerlo en el catálogo.
- La fotografía es opcional; se aceptan imágenes JPG y PNG de hasta 5 MB.
- Si no existe fotografía, el sistema muestra un marcador visual y no rompe el catálogo.
- El administrador puede visualizar la fotografía durante la revisión del registro.
