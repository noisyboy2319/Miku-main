# Design Document

## Overview

Release 1 de MIKU, módulo B (R1.3, R1.4). Stack: Django + plantillas + SQLite +
Bootstrap. Esta spec implementa el registro, gestión y aprobación de
establecimientos, construida sobre el módulo A (autenticación y roles).

### Decisiones confirmadas
- App Django `restaurantes`; modelo `Establecimiento` con relación uno a uno a
  `usuarios.Usuario`.
- Estados PENDIENTE, APROBADO, RECHAZADO vía `TextChoices`; valor inicial
  PENDIENTE; solo el ADMIN cambia el estado, y únicamente desde PENDIENTE.
- Edición del propietario no modifica el estado.
- Reutilizar `rol_requerido` de `usuarios.decorators`; sin dependencias externas.
- Control de propiedad: las vistas de gestión filtran por `propietario=request.user`.
- Acceso al panel admin de Django controlado por `is_staff`/`is_superuser`
  (heredado del módulo A).

### Fuera de alcance
- Gestión de platos (R1.5), consulta y búsqueda pública (R2).
- Múltiples establecimientos por usuario, imágenes, horarios, geolocalización,
  reservas, pagos, reseñas, promociones.

## Architecture

El panel principal del rol ADMIN se presenta en `/restaurantes/administracion/` y
usa `rol_requerido("ADMIN")`. El panel resume los estados PENDIENTE, APROBADO y
RECHAZADO y enlaza a la cola de revisión. Es distinto del Django Admin `/admin/`,
protegido por `is_staff`/`is_superuser`.

### Componentes
- App Django `restaurantes` (`models.py`, `forms.py`, `views.py`, `urls.py`,
  `admin.py`, `tests.py`).
- Modelo `Establecimiento` con relación `OneToOneField` a `usuarios.Usuario`.
- Formularios: `RegistroEstablecimientoForm` y `EdicionEstablecimientoForm`
  (mismos campos, lógica distinta en la vista).
- Vistas propias (funciones decoradas con `rol_requerido`):
  - `registro_establecimiento` — RESTAURANTE, solo si no tiene uno.
  - `mi_establecimiento` — RESTAURANTE propietario.
  - `editar_establecimiento` — RESTAURANTE propietario.
  - `lista_pendientes` — ADMIN.
  - `aprobar_establecimiento` — ADMIN.
  - `rechazar_establecimiento` — ADMIN.
- Plantillas en `templates/restaurantes/`.
- URLs incluidas en `miku/urls.py` bajo el prefijo `restaurantes/`.

### Flujo de datos — registro
```
RESTAURANTE → GET /restaurantes/registro/
           ← formulario vacío
RESTAURANTE → POST datos válidos
           → validar (campos, correo, unicidad de propietario)
           → crear Establecimiento(estado=PENDIENTE, propietario=request.user)
           ← redirigir a /restaurantes/mi-establecimiento/
```

### Flujo de datos — edición
```
RESTAURANTE → GET /restaurantes/mi-establecimiento/editar/
           ← formulario con datos actuales
RESTAURANTE → POST datos válidos
           → validar (campos, correo)
           → actualizar campos; estado sin cambios
           ← redirigir a /restaurantes/mi-establecimiento/
```

### Flujo de datos — aprobación/rechazo
```
ADMIN → GET /restaurantes/pendientes/
      ← lista de Establecimiento(estado=PENDIENTE)
ADMIN → POST /restaurantes/<id>/aprobar/   (o /rechazar/)
      → verificar estado == PENDIENTE; si no → error
      → actualizar estado a APROBADO (o RECHAZADO)
      ← redirigir a /restaurantes/pendientes/
```

## Components and Interfaces

### Rutas
| Ruta | Método | Rol | Descripción |
|------|--------|-----|-------------|
| /restaurantes/administracion/ | GET | ADMIN | Panel resumen y accesos de administración |
| /restaurantes/registro/ | GET, POST | RESTAURANTE | Registrar establecimiento |
| /restaurantes/mi-establecimiento/ | GET | RESTAURANTE | Ver propio establecimiento |
| /restaurantes/mi-establecimiento/editar/ | GET, POST | RESTAURANTE | Editar propio establecimiento |
| /restaurantes/pendientes/ | GET | ADMIN | Listar establecimientos pendientes |
| /restaurantes/\<id\>/aprobar/ | POST | ADMIN | Aprobar establecimiento pendiente |
| /restaurantes/\<id\>/rechazar/ | POST | ADMIN | Rechazar establecimiento pendiente |

> Las rutas de consulta pública (R2) se definen en su propia spec.

### Validaciones de formularios
- Registro y edición:
  - Campos obligatorios: nombre, descripción, dirección, teléfono, correo de
    contacto.
  - Correo de contacto: formato válido.
- Solo en registro:
  - El usuario no debe tener ya un establecimiento registrado (unicidad de
    propietario).
- El campo `estado` nunca aparece en los formularios del propietario.

### Control de acceso
| Vista | Restricción |
|-------|-------------|
| `registro_establecimiento` | `rol_requerido("RESTAURANTE")` |
| `mi_establecimiento` | `rol_requerido("RESTAURANTE")` + propietario |
| `editar_establecimiento` | `rol_requerido("RESTAURANTE")` + propietario |
| `lista_pendientes` | `rol_requerido("ADMIN")` |
| `aprobar_establecimiento` | `rol_requerido("ADMIN")` |
| `rechazar_establecimiento` | `rol_requerido("ADMIN")` |

La comprobación de propiedad (`establecimiento.propietario == request.user`) se
realiza dentro de la vista; una violación devuelve 403.

## Data Models

### `Establecimiento`
| Campo | Tipo | Restricciones |
|-------|------|---------------|
| `id` | BigAutoField | PK automático |
| `propietario` | OneToOneField → `usuarios.Usuario` | `on_delete=PROTECT`; unique |
| `nombre` | CharField(200) | obligatorio |
| `descripcion` | TextField | obligatorio |
| `direccion` | CharField(300) | obligatorio |
| `telefono` | CharField(20) | obligatorio |
| `correo_contacto` | EmailField | obligatorio; formato válido |
| `estado` | CharField(10, choices) | PENDIENTE / APROBADO / RECHAZADO; default PENDIENTE |
| `creado_en` | DateTimeField | auto_now_add |
| `actualizado_en` | DateTimeField | auto_now |

`on_delete=PROTECT` evita borrar accidentalmente un usuario con establecimiento
asociado. El campo `propietario` es `unique=True` (unicidad uno a uno).

### Relación con el módulo A
```
usuarios.Usuario  ──(OneToOne)──  restaurantes.Establecimiento
     rol=RESTAURANTE                   estado=PENDIENTE|APROBADO|RECHAZADO
```

### Settings
- Añadir `"restaurantes"` a `INSTALLED_APPS` en `miku/settings.py`.
- No se requieren dependencias adicionales.

## Correctness Properties

### Property 1: Unicidad propietario-establecimiento

**Condición:** Ningún usuario tiene más de un establecimiento registrado; la
relación es uno a uno.

**Verificación:** TC-B-02 (intento de registrar un segundo establecimiento →
rechazado). La unicidad se garantiza a nivel de modelo (`OneToOneField`) y de
vista (comprobación antes de crear).

**Validates: Requirements 1.2**

### Property 2: Estado inicial PENDIENTE

**Condición:** Todo establecimiento recién creado tiene estado PENDIENTE.

**Verificación:** TC-B-01 (registro válido → establecimiento creado con estado
PENDIENTE).

**Validates: Requirements 6.1**

### Property 3: Edición no modifica el estado

**Condición:** Una edición exitosa del propietario no altera el campo `estado`
del establecimiento.

**Verificación:** TC-B-06 (edición válida → estado idéntico al anterior).

**Validates: Requirements 2.2, 6.2**

### Property 4: ADMIN solo actúa sobre PENDIENTE

**Condición:** Un ADMIN no puede aprobar ni rechazar un establecimiento que no
esté en estado PENDIENTE; el intento devuelve error y el estado no cambia.

**Verificación:** TC-B-11 (aprobar APROBADO → error), TC-B-12 (rechazar
RECHAZADO → error).

**Validates: Requirements 3.4**

### Property 5: Aislamiento de propietario

**Condición:** Un RESTAURANTE solo puede ver y editar su propio establecimiento;
cualquier intento de acceder al de otro usuario devuelve 403.

**Verificación:** TC-B-08 (editar ajeno → 403), TC-B-07 (ver ajeno → 403).

**Validates: Requirements 2.4**

### Property 6: Control de acceso por rol

**Condición:** Las rutas de gestión de restaurantes son inaccesibles para
usuarios CLIENTE y no autenticados; devuelven 403 o redirigen a `/login/`.

**Verificación:** TC-B-13 (CLIENTE → 403), TC-B-14 (anónimo → redirige a login).

**Validates: Requirements 1.5, 2.5, 3.5**

### Property 7: Visibilidad solo de APROBADOS

**Condición:** Las consultas públicas devuelven únicamente establecimientos con
estado APROBADO.

**Verificación:** TC-B-15 (consulta pública devuelve solo APROBADOS). Implementada
como filtro `Establecimiento.objects.filter(estado="APROBADO")` en las vistas de
R2.

**Validates: Requirements 4.1**

## Error Handling

- Formulario inválido (campos vacíos, correo malformado): errores por campo,
  sin crear ni actualizar el establecimiento.
- Intento de registro duplicado: mensaje de error; no se crea el establecimiento.
- Acceso a gestión sin rol adecuado: `rol_requerido` devuelve 403 o redirige a
  `/login/`.
- Acceso al establecimiento ajeno: la vista devuelve 403 explícito.
- Aprobar/rechazar fuera de estado PENDIENTE: la vista devuelve un mensaje de
  error y redirige a `/restaurantes/pendientes/`; el estado no cambia.
- `get_object_or_404` para recuperar `Establecimiento` por `id` en las vistas de
  ADMIN; devuelve 404 si el id no existe.

## Testing Strategy

Casos a implementar (sin código aún):

| ID | Caso | Resultado esperado |
|----|------|--------------------|
| TC-B-01 | Registro válido por RESTAURANTE sin establecimiento | Establecimiento creado con estado PENDIENTE; redirige a mi-establecimiento |
| TC-B-02 | Registro por RESTAURANTE que ya tiene establecimiento | Error; no se crea el establecimiento |
| TC-B-03 | Registro con campos obligatorios vacíos | Errores por campo; no se crea |
| TC-B-04 | Registro con correo de contacto inválido | Error de formato; no se crea |
| TC-B-05 | Consulta del propietario de su propio establecimiento | Muestra datos actuales e incluye el estado |
| TC-B-06 | Edición válida por el propietario | Datos actualizados; estado conservado |
| TC-B-07 | RESTAURANTE intenta ver el establecimiento ajeno | 403 |
| TC-B-08 | RESTAURANTE intenta editar el establecimiento ajeno | 403 |
| TC-B-09 | ADMIN consulta lista de pendientes | Solo aparecen establecimientos PENDIENTE |
| TC-B-10 | ADMIN aprueba un establecimiento PENDIENTE | Estado cambia a APROBADO |
| TC-B-11 | ADMIN intenta aprobar un establecimiento ya APROBADO | Error; estado no cambia |
| TC-B-12 | ADMIN intenta rechazar un establecimiento ya RECHAZADO | Error; estado no cambia |
| TC-B-13 | CLIENTE intenta acceder a cualquier ruta de restaurantes | 403 |
| TC-B-14 | Usuario no autenticado intenta acceder a ruta de restaurantes | Redirige a /login/ |
| TC-B-15 | Consulta pública filtra por estado APROBADO | Solo devuelve APROBADOS |
| TC-B-16 | ADMIN rechaza un establecimiento PENDIENTE | Estado cambia a RECHAZADO |
| TC-B-17 | RESTAURANTE sin establecimiento accede a mi-establecimiento | Indica que no tiene establecimiento y ofrece registrar uno |


## Extensión R2: fotografía y filtro administrativo

- Se agrega `Establecimiento.fotografia` como `ImageField(upload_to="restaurantes/", blank=True, null=True)`. Pillow ya forma parte de `requirements.txt`; no se agrega una dependencia nueva.
- Registro y edición usan `multipart/form-data`, `request.FILES` y validan JPG/PNG hasta 5 MB. El propietario puede cambiar la fotografía, pero no el estado.
- La consulta pública muestra la imagen del establecimiento aprobado; si no existe, muestra un placeholder.
- El ADMIN dispone de `/restaurantes/administracion/establecimientos/` con filtro GET `estado` para TODOS, PENDIENTE, APROBADO y RECHAZADO. La lista incluye imagen y solo ofrece aprobar/rechazar cuando el estado es PENDIENTE.
- El fondo visual general cambia a azul claro, la navegación y los botones principales a azul oscuro/medio.
