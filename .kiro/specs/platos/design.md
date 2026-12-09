# Design Document

## Overview

Release 1 de MIKU, módulo C (R1.5). Stack: Django + plantillas + SQLite +
Bootstrap + Pillow. Esta spec implementa la gestión interna de platos, construida
sobre los módulos A (autenticación y roles) y B (restaurantes).

### Decisiones confirmadas
- App Django `platos`; modelo `Plato` con `ForeignKey` a
  `restaurantes.Establecimiento`.
- Fotografía: `ImageField` (Pillow), opcional, formato JPEG/PNG validado en
  formulario y servidor, máximo 5 MB. Almacenamiento local en
  `MEDIA_ROOT/platos/`. Gestión de archivos huérfanos: al reemplazar una
  fotografía se elimina la anterior solo tras confirmar el guardado en BD; al
  eliminar un plato se elimina su fotografía asociada.
- Categoría: `TextChoices` cerrado (Entrada, Plato de fondo, Postre, Bebida,
  Otro).
- Precio: `DecimalField(max_digits=12, decimal_places=2)`, mínimo 0.00. No existe
  límite comercial adicional; el límite técnico es 9 999 999 999.99 (derivado del
  campo).
- Disponibilidad: `BooleanField`, por defecto `True`.
- El propietario del plato se determina a través de la cadena
  `Plato → Establecimiento → propietario (Usuario)`.
- La gestión de platos no depende del estado del establecimiento (PENDIENTE,
  APROBADO o RECHAZADO).
- Reutilizar `rol_requerido` de `usuarios.decorators`; sin dependencias nuevas
  salvo Pillow.

### Fuera de alcance
- Consulta y búsqueda pública de platos (R2).
- Inventario, pedidos, reservas, pagos, promociones.

## Architecture

### Componentes
- App Django `platos` (`models.py`, `forms.py`, `views.py`, `urls.py`,
  `admin.py`, `tests.py`).
- Modelo `Plato` con `ForeignKey` a `restaurantes.Establecimiento`.
- Formulario `PlatoForm` (registro y edición; mismos campos).
- Vistas (funciones decoradas con `rol_requerido`):
  - `lista_platos` — RESTAURANTE, lista platos propios.
  - `registrar_plato` — RESTAURANTE, registra nuevo plato.
  - `editar_plato` — RESTAURANTE, edita plato propio.
  - `eliminar_plato` — RESTAURANTE, elimina plato propio (POST).
  - `toggle_disponibilidad` — RESTAURANTE, alterna disponibilidad (POST).
- Plantillas en `templates/platos/`.
- URLs incluidas en `miku/urls.py` bajo el prefijo `platos/`.
- `MEDIA_ROOT` y `MEDIA_URL` configurados en `miku/settings.py`.
- `Pillow` añadida a `requirements.txt`.

### Flujo de datos — registro
```
RESTAURANTE → GET /platos/registrar/
           ← formulario vacío (si tiene establecimiento)
           ← denegado con mensaje (si no tiene establecimiento)
RESTAURANTE → POST datos válidos + foto opcional
           → validar (campos, precio ≥ 0, foto JPEG/PNG ≤ 5 MB)
           → crear Plato(establecimiento=request.user.establecimiento)
           ← redirigir a /platos/
```

### Flujo de datos — edición
```
RESTAURANTE → GET /platos/<pk>/editar/
           → verificar Plato.establecimiento.propietario == request.user; si no → 403
           ← formulario con datos actuales
RESTAURANTE → POST datos válidos
           → validar
           → si hay nueva foto: guardar ruta anterior
           → guardar plato en BD (actualización confirmada)
           → si había foto anterior y la BD actualizó: eliminar foto anterior del disco
           → si la BD falla: conservar foto anterior; no tocar disco
           → redirigir a /platos/
```

### Flujo de datos — eliminación y toggle
```
RESTAURANTE → POST /platos/<pk>/eliminar/
           → verificar propiedad; si no → 403
           → guardar ruta de foto (si existe)
           → eliminar registro de BD
           → si la BD eliminó: eliminar foto del disco
           → redirigir a /platos/

RESTAURANTE → POST /platos/<pk>/toggle/
           → verificar propiedad; si no → 403
           → invertir disponibilidad; redirigir a /platos/
```

## Components and Interfaces

### Rutas
| Ruta | Método | Rol | Descripción |
|------|--------|-----|-------------|
| /platos/ | GET | RESTAURANTE | Listar platos propios |
| /platos/registrar/ | GET, POST | RESTAURANTE | Registrar nuevo plato |
| /platos/\<pk\>/editar/ | GET, POST | RESTAURANTE | Editar plato propio |
| /platos/\<pk\>/eliminar/ | POST | RESTAURANTE | Eliminar plato propio |
| /platos/\<pk\>/toggle/ | POST | RESTAURANTE | Alternar disponibilidad |

> Las rutas de consulta pública (R2) se definen en su propia spec.

### Validaciones de formulario (`PlatoForm`)
- Campos obligatorios: nombre, descripción, precio, categoría.
- Fotografía: opcional; si se sube, debe ser JPEG o PNG y ≤ 5 MB. Validación
  doble: en `clean_fotografia()` del formulario y en la vista antes de guardar.
- Precio: `DecimalField(max_digits=12, decimal_places=2)`; valor mínimo 0.00;
  límite técnico 9 999 999 999.99; sin límite comercial adicional; rechaza
  negativos y no numéricos.
- Categoría: `ChoiceField` cerrado (Entrada, Plato de fondo, Postre, Bebida,
  Otro).

### Control de acceso
| Vista | Restricción |
|-------|-------------|
| `lista_platos` | `rol_requerido("RESTAURANTE")` |
| `registrar_plato` | `rol_requerido("RESTAURANTE")` + tiene establecimiento |
| `editar_plato` | `rol_requerido("RESTAURANTE")` + propietario del plato |
| `eliminar_plato` | `rol_requerido("RESTAURANTE")` + propietario del plato |
| `toggle_disponibilidad` | `rol_requerido("RESTAURANTE")` + propietario del plato |

La comprobación de propiedad se realiza verificando
`plato.establecimiento.propietario == request.user`; una violación devuelve 403.

## Data Models

### `Plato`
| Campo | Tipo | Restricciones |
|-------|------|---------------|
| `id` | BigAutoField | PK automático |
| `establecimiento` | ForeignKey → `restaurantes.Establecimiento` | `on_delete=CASCADE`; `related_name="platos"` |
| `nombre` | CharField(200) | obligatorio |
| `descripcion` | TextField | obligatorio |
| `fotografia` | ImageField | opcional; `upload_to="platos/"`; JPEG o PNG; ≤ 5 MB |
| `precio` | DecimalField(12, 2) | obligatorio; ≥ 0.00; límite técnico 9 999 999 999.99 |
| `categoria` | CharField(20, choices) | Entrada / Plato de fondo / Postre / Bebida / Otro |
| `disponible` | BooleanField | por defecto `True` |
| `creado_en` | DateTimeField | auto_now_add |
| `actualizado_en` | DateTimeField | auto_now |

`on_delete=CASCADE`: al eliminar un establecimiento, se eliminan sus platos.

### Relación con módulos anteriores
```
usuarios.Usuario ──(OneToOne)── restaurantes.Establecimiento ──(FK)── platos.Plato
  rol=RESTAURANTE                                                      N platos por est.
```

### Settings añadidos
```python
# miku/settings.py
MEDIA_URL  = "/media/"
MEDIA_ROOT = BASE_DIR / "media"
```

### URLs de media en desarrollo
```python
# miku/urls.py (solo DEBUG=True)
from django.conf import settings
from django.conf.urls.static import static
urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
```

### Dependencia nueva
- `Pillow` añadida a `requirements.txt` (requerida por `ImageField`).

## File Management

### Política de archivos huérfanos

El sistema de archivos es independiente de la base de datos; una operación fallida
en la BD puede dejar archivos en disco que ya ningún registro referencia, o borrar
referencias sin borrar el archivo. Las reglas siguientes evitan ambas situaciones.

#### Al editar un plato con nueva fotografía
1. Antes de llamar a `form.save()`, capturar la ruta del archivo anterior
   (`plato.fotografia.name` si existe).
2. Llamar a `form.save()` (actualiza la BD con la nueva foto).
3. Solo si `form.save()` tuvo éxito **y** la ruta anterior es distinta a la nueva:
   eliminar el archivo anterior del disco (`storage.delete(ruta_anterior)`).
4. Si `form.save()` lanza una excepción: no tocar el disco; dejar el archivo
   anterior intacto.

#### Al eliminar un plato
1. Capturar la ruta de la fotografía (`plato.fotografia.name` si existe) antes de
   borrar el registro.
2. Llamar a `plato.delete()`.
3. Solo si `delete()` tuvo éxito: eliminar el archivo del disco.
4. Si `delete()` lanza una excepción: no tocar el disco.

#### Fotografía compartida entre registros
En este diseño cada plato tiene su propia fotografía (`upload_to="platos/"` genera
nombres únicos vía `ImageField`); no existe foto compartida entre platos. La regla
"no eliminar si está en uso" se cumple automáticamente porque la clave `upload_to`
produce rutas únicas por archivo subido.

#### Fotografía no eliminada en toggle
`toggle_disponibilidad` solo invierte el booleano `disponible`; no toca el archivo.

## Correctness Properties

### Property 1: Propiedad del plato

**Condición:** Un usuario RESTAURANTE solo puede ver, editar, eliminar o cambiar la
disponibilidad de platos cuyo establecimiento le pertenece.

**Verificación:** TC-P-14, TC-P-16, TC-P-18 (plato ajeno → 403); TC-P-09
(lista muestra solo platos propios).

**Validates: Requirements 2.1, 3.4, 4.2, 5.3**

### Property 2: Precio no negativo

**Condición:** Ningún plato almacenado tiene precio negativo; el formulario y el
modelo rechazan valores < 0.00.

**Verificación:** TC-P-04 (registro) y TC-P-13 (edición).

**Validates: Requirements 1.3**

### Property 3: Fotografía válida

**Condición:** Toda fotografía almacenada es JPEG o PNG y no supera 5 MB; los
archivos inválidos o demasiado grandes son rechazados antes de guardarse.

**Verificación:** TC-P-06, TC-P-07 (registro); equivalentes en edición.

**Validates: Requirements 1.5, 1.6, 7.1**

### Property 4: Control de acceso por rol

**Condición:** Las rutas de gestión de platos son inaccesibles para ADMIN, CLIENTE
y usuarios no autenticados.

**Verificación:** TC-P-19 (CLIENTE → 403), TC-P-20 (anónimo → redirige a login).

**Validates: Requirements 1.8, 2.3**

### Property 5: Plato siempre tiene establecimiento

**Condición:** Todo plato está asociado a exactamente un establecimiento; no existe
plato huérfano.

**Verificación:** TC-P-08 (RESTAURANTE sin establecimiento → denegado). La
relación `ForeignKey` con `NOT NULL` lo garantiza a nivel de base de datos.

**Validates: Requirements 1.7**

### Property 6: Gestión independiente del estado del establecimiento

**Condición:** Un RESTAURANTE puede gestionar sus platos sin importar si su
establecimiento está PENDIENTE, APROBADO o RECHAZADO.

**Verificación:** TC-P-01 y TC-P-09 con establecimiento PENDIENTE deben
devolver 200 y funcionar correctamente.

**Validates: Requirements — decisión de negocio confirmada**

### Property 7: Visibilidad pública solo de platos disponibles en APROBADOS

**Condición:** Las consultas públicas (R2) devuelven únicamente platos con
`disponible=True` pertenecientes a establecimientos con `estado=APROBADO`.

**Verificación:** TC-P-21 (filtro ORM; vista pública implementada en R2).

**Validates: Requirements 8.1**

### Property 8: Sin archivos huérfanos

**Condición:** Ningún archivo de fotografía queda en disco sin registro asociado en
la BD, ni ningún registro referencia un archivo inexistente, como resultado de las
operaciones normales de edición y eliminación.

**Verificación:** prueba de edición con nueva foto comprueba que el archivo anterior
es eliminado del disco tras `form.save()` exitoso; prueba de eliminación comprueba
que el archivo asociado desaparece tras `plato.delete()` exitoso.

**Validates: Requirements — decisión técnica confirmada**

## Error Handling

- Formulario inválido (campos vacíos, precio negativo/no numérico, foto
  inválida/grande): errores por campo, sin crear ni actualizar el plato; sin
  tocar archivos en disco.
- Fallo en BD durante edición con nueva foto: se conserva el archivo anterior;
  no se escribe ni elimina ningún archivo.
- Fallo en BD durante eliminación: se conserva el archivo de la foto; el registro
  permanece en BD.
- RESTAURANTE sin establecimiento: mensaje de error; redirige o muestra aviso.
- Acceso a plato ajeno: 403 explícito.
- Acceso sin rol adecuado: `rol_requerido` devuelve 403 o redirige a `/login/`.
- Plato inexistente: `get_object_or_404` devuelve 404.

## Testing Strategy

Casos a implementar (sin código aún):

| ID | Caso | Resultado esperado |
|----|------|--------------------|
| TC-P-01 | Registro válido con fotografía JPEG/PNG ≤ 5 MB | Plato creado con fotografía; redirige a /platos/ |
| TC-P-02 | Registro válido sin fotografía | Plato creado sin fotografía; redirige a /platos/ |
| TC-P-03 | Registro con campos obligatorios vacíos | Errores por campo; no se crea |
| TC-P-04 | Registro con precio negativo | Error; no se crea |
| TC-P-05 | Registro con precio no numérico | Error; no se crea |
| TC-P-06 | Registro con fotografía de formato inválido | Error; no se crea |
| TC-P-07 | Registro con fotografía > 5 MB | Error; no se crea |
| TC-P-08 | RESTAURANTE sin establecimiento intenta registrar | Denegado con mensaje |
| TC-P-09 | Consulta de platos propios | Solo platos del establecimiento |
| TC-P-10 | Consulta sin platos | Mensaje de lista vacía |
| TC-P-11 | Edición válida de plato propio | Datos actualizados; redirige a /platos/ |
| TC-P-12 | Edición con campos obligatorios vacíos | Errores por campo; no actualiza |
| TC-P-13 | Edición con precio negativo | Error; no actualiza |
| TC-P-14 | Edición de plato ajeno | 403 |
| TC-P-15 | Eliminación de plato propio | Plato eliminado; redirige a /platos/ |
| TC-P-16 | Eliminación de plato ajeno | 403 |
| TC-P-17 | Toggle disponibilidad de plato propio | Campo invertido |
| TC-P-18 | Toggle disponibilidad de plato ajeno | 403 |
| TC-P-19 | CLIENTE accede a gestión de platos | 403 |
| TC-P-20 | Anónimo accede a gestión de platos | Redirige a /login/ |
| TC-P-21 | Filtro ORM platos disponibles de APROBADOS | Solo platos activos de APROBADOS |
