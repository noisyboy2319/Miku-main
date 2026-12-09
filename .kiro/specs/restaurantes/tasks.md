# Implementation Plan: Restaurantes

## Overview

Plan de implementación SDD generado a partir de `requirements.md` y `design.md`
aprobados del módulo B (R1.3, R1.4).

Alcance: solo el módulo `restaurantes`. No modificar el módulo `usuarios` ni
implementar platos (R1.5) ni consulta pública (R2).

### Convenciones
- **Tipo**: Requerido / Opcional.
- **Depende de**: tareas que deben completarse antes.
- **Verificación**: comando o resultado que confirma que la tarea pasó.
- Las pruebas usan el runner de Django con SQLite (sin dependencias extra).
- El decorador `rol_requerido` se importa de `usuarios.decorators`; no se modifica.

## Task Dependency Graph

Dependencias entre tareas:

- TB-01: —
- TB-02: TB-01
- TB-03: TB-02
- TB-04: TB-03
- TB-05: TB-04
- TB-06: TB-03
- TB-07: TB-04, TB-05, TB-06
- TB-08: TB-07

```json
{
  "dependencies": {
    "TB-01": [],
    "TB-02": ["TB-01"],
    "TB-03": ["TB-02"],
    "TB-04": ["TB-03"],
    "TB-05": ["TB-04"],
    "TB-06": ["TB-03"],
    "TB-07": ["TB-04", "TB-05", "TB-06"],
    "TB-08": ["TB-07"]
  },
  "waves": [
    ["TB-01"],
    ["TB-02"],
    ["TB-03"],
    ["TB-04", "TB-06"],
    ["TB-05"],
    ["TB-07"],
    ["TB-08"]
  ]
}
```

Olas de ejecución (paralelizables dentro de cada ola):
Ola 1: TB-01 · Ola 2: TB-02 · Ola 3: TB-03 · Ola 4: TB-04, TB-06 (paralelas) ·
Ola 5: TB-05 · Ola 6: TB-07 · Ola 7: TB-08.

## Tasks

### TB-01 — Crear app `restaurantes` y configurar settings

**Tipo:** Requerido · **Depende de:** — · **Archivos:** `miku/settings.py`,
`miku/urls.py`, `restaurantes/__init__.py`, `restaurantes/apps.py`

- [x] 1.1 `python manage.py startapp restaurantes`.
- [x] 1.2 Añadir `"restaurantes"` a `INSTALLED_APPS` en `miku/settings.py`.
- [x] 1.3 Incluir `restaurantes.urls` en `miku/urls.py` bajo el prefijo
  `restaurantes/`.
- [x] 1.4 Crear `restaurantes/urls.py` con `app_name = "restaurantes"` y
  `urlpatterns`.
- [x] 1.5 Verificar: `python manage.py check` sin errores. ✓

### TB-02 — Modelo `Establecimiento` y migración

**Tipo:** Requerido · **Depende de:** TB-01 · **Archivos:** `restaurantes/models.py`,
`restaurantes/migrations/`

- [x] 2.1 Definir clase `Establecimiento` con los campos del diseño: `propietario`
  (OneToOneField → `usuarios.Usuario`, on_delete=PROTECT), `nombre`, `descripcion`,
  `direccion`, `telefono`, `correo_contacto`, `estado` (TextChoices
  PENDIENTE/APROBADO/RECHAZADO, default PENDIENTE), `creado_en`, `actualizado_en`.
- [x] 2.2 `python manage.py makemigrations restaurantes`. ✓ Generó `0001_initial.py`.
- [x] 2.3 `python manage.py migrate`. ✓
- [x] 2.4 Verificar: `migrate` sin errores; tabla `restaurantes_establecimiento`
  creada. ✓

### TB-03 — Panel admin para `Establecimiento`

**Tipo:** Requerido · **Depende de:** TB-02 · **Archivos:** `restaurantes/admin.py`

- [x] 3.1 Registrar `Establecimiento` en el admin con `list_display` que incluya
  `nombre`, `propietario`, `estado`, `creado_en`.
- [x] 3.2 Añadir `list_filter` por `estado`.
- [x] 3.3 Verificar: `python manage.py check` sin errores; `/admin/` muestra
  `Establecimientos`. ✓

### TB-04 — Formularios de registro y edición

**Tipo:** Requerido · **Depende de:** TB-03 · **Archivos:** `restaurantes/forms.py`

- [x] 4.1 Crear `RegistroEstablecimientoForm` con campos: `nombre`, `descripcion`,
  `direccion`, `telefono`, `correo_contacto`. Sin campo `estado`.
- [x] 4.2 Validar en `clean` que el `request.user` no tenga ya un establecimiento
  (unicidad de propietario; error visible en formulario).
- [x] 4.3 Crear `EdicionEstablecimientoForm` con los mismos cinco campos. Sin
  validación de unicidad (el propietario ya tiene el suyo).
- [x] 4.4 Ambos formularios validan correo con formato válido.
- [x] 4.5 Verificar: `python manage.py check` sin errores. ✓

### TB-05 — Vistas del propietario RESTAURANTE

**Tipo:** Requerido · **Depende de:** TB-04 · **Archivos:** `restaurantes/views.py`,
`restaurantes/urls.py`, `templates/restaurantes/`

- [x] 5.1 Crear vista `registro_establecimiento` decorada con
  `rol_requerido("RESTAURANTE")`:
  - GET cuando ya tiene establecimiento → redirige a `mi_establecimiento`.
  - GET sin establecimiento → formulario vacío.
  - POST duplicado → error visible en formulario; no se crea segundo establecimiento.
  - POST válido → crea `Establecimiento` con `estado=PENDIENTE`; redirige a
    `mi_establecimiento`.
- [x] 5.2 Crear vista `mi_establecimiento` decorada con
  `rol_requerido("RESTAURANTE")`:
  - Busca `Establecimiento` por `propietario=request.user`.
  - Si no existe → plantilla que indica ausencia y enlaza a `/restaurantes/registro/`.
  - Si existe → muestra datos y estado.
- [x] 5.3 Crear vista `editar_establecimiento` decorada con
  `rol_requerido("RESTAURANTE")`:
  - Recupera el establecimiento por `propietario=request.user`.
  - GET → formulario con datos actuales.
  - POST válido → actualiza campos; `estado` no se modifica; redirige a
    `mi_establecimiento`.
- [x] 5.4 Conectar rutas en `restaurantes/urls.py`:
  - `registro/` → `registro_establecimiento` (name=`"registro"`).
  - `mi-establecimiento/` → `mi_establecimiento` (name=`"mi_establecimiento"`).
  - `mi-establecimiento/editar/` → `editar_establecimiento` (name=`"editar"`).
- [x] 5.5 Crear plantillas Bootstrap:
  - `templates/restaurantes/registro.html`.
  - `templates/restaurantes/mi_establecimiento.html` (muestra estado con badge).
  - `templates/restaurantes/editar.html`.
- [x] 5.6 Verificar: `python manage.py check` sin errores. ✓

### TB-06 — Vistas del ADMIN (aprobación)

**Tipo:** Requerido · **Depende de:** TB-03 · **Archivos:** `restaurantes/views.py`,
`restaurantes/urls.py`, `templates/restaurantes/`

- [x] 6.1 Crear vista `lista_pendientes` decorada con `rol_requerido("ADMIN")`:
  - Recupera `Establecimiento.objects.filter(estado="PENDIENTE")`.
  - Renderiza lista con botones de aprobar/rechazar por cada ítem (formularios POST).
- [x] 6.2 Crear vista `aprobar_establecimiento` decorada con
  `rol_requerido("ADMIN")`, solo POST:
  - Recupera establecimiento con `get_object_or_404`.
  - Si `estado != PENDIENTE` → mensaje de error; redirige a `lista_pendientes`.
  - Si `estado == PENDIENTE` → cambia a APROBADO; redirige a `lista_pendientes`.
- [x] 6.3 Crear vista `rechazar_establecimiento` decorada con
  `rol_requerido("ADMIN")`, solo POST:
  - Recupera establecimiento con `get_object_or_404`.
  - Si `estado != PENDIENTE` → mensaje de error; redirige a `lista_pendientes`.
  - Si `estado == PENDIENTE` → cambia a RECHAZADO; redirige a `lista_pendientes`.
- [x] 6.4 Conectar rutas en `restaurantes/urls.py`:
  - `pendientes/` → `lista_pendientes` (name=`"pendientes"`).
  - `<int:pk>/aprobar/` → `aprobar_establecimiento` (name=`"aprobar"`).
  - `<int:pk>/rechazar/` → `rechazar_establecimiento` (name=`"rechazar"`).
- [x] 6.5 Crear plantilla `templates/restaurantes/pendientes.html`.
- [x] 6.6 Verificar: `python manage.py check` sin errores. ✓

### TB-07 — Pruebas automatizadas (TC-B-01 … TC-B-17)

**Tipo:** Requerido · **Depende de:** TB-04, TB-05, TB-06 · **Archivos:**
`restaurantes/tests.py`

- [x] 7.1 TC-B-01: registro válido por RESTAURANTE sin establecimiento → estado
  PENDIENTE; redirige a `mi_establecimiento`. ✓
- [x] 7.2 TC-B-02: POST de registro duplicado → error visible en formulario;
  no se crea un segundo establecimiento. ✓
- [x] 7.3 TC-B-03: registro con campos obligatorios vacíos → errores por campo;
  no se crea. ✓
- [x] 7.4 TC-B-04: registro con correo de contacto inválido → error de formato;
  no se crea. ✓
- [x] 7.5 TC-B-05: propietario consulta su establecimiento → datos visibles con
  estado incluido. ✓
- [x] 7.6 TC-B-06: edición válida por propietario → datos actualizados; estado
  conservado (verificado con `refresh_from_db`). ✓
- [x] 7.7 TC-B-07: establecimiento ajeno no aparece en la vista del propietario
  (`assertNotContains`). ✓
- [x] 7.8 TC-B-08: edición del propietario no afecta establecimientos de terceros
  (`refresh_from_db` sobre el ajeno). ✓
- [x] 7.9 TC-B-09: ADMIN consulta lista de pendientes → solo aparecen
  establecimientos PENDIENTE. ✓
- [x] 7.10 TC-B-10: ADMIN aprueba establecimiento PENDIENTE → estado cambia a
  APROBADO. ✓
- [x] 7.11 TC-B-11: ADMIN intenta aprobar establecimiento ya APROBADO → error;
  estado no cambia. ✓
- [x] 7.12 TC-B-12: ADMIN intenta rechazar establecimiento ya RECHAZADO → error;
  estado no cambia. ✓
- [x] 7.13 TC-B-13: CLIENTE intenta acceder a cualquier ruta de restaurantes → 403. ✓
- [x] 7.14 TC-B-14: usuario no autenticado intenta acceder a ruta de restaurantes
  → redirige a `/login/?next=<ruta>`. ✓
- [x] 7.15 TC-B-15: filtro ORM `Establecimiento.objects.filter(estado=APROBADO)`
  incluye APROBADOS y excluye PENDIENTE y RECHAZADO. ✓
  > **Nota:** TC-B-15 verifica la lógica de filtrado a nivel de modelo/ORM. La
  > vista pública de descubrimiento de restaurantes (R2) está fuera del alcance
  > de este módulo; se implementa en la spec de catálogo de R2, donde este filtro se
  > integrará como queryset base.
- [x] 7.16 TC-B-16: ADMIN rechaza establecimiento PENDIENTE → estado cambia a
  RECHAZADO. ✓
- [x] 7.17 TC-B-17: RESTAURANTE sin establecimiento accede a `mi_establecimiento`
  → respuesta 200 con indicación de ausencia y enlace a registro. ✓
- [x] 7.18 Verificar: `python manage.py test restaurantes` → 17 pruebas en verde. ✓

### TB-08 — Verificación integral del módulo B

**Tipo:** Requerido · **Depende de:** TB-07

- [x] 8.1 `python manage.py test restaurantes` → 17 pruebas en verde. ✓
- [x] 8.2 `python manage.py test` (suite completa: módulos A + B) → 42 pruebas
  en verde sin regresiones. ✓
- [x] 8.3 `python manage.py check` sin errores. ✓
- [x] 8.4 Verificación manual con `python manage.py runserver`:
  - RESTAURANTE registra establecimiento → queda PENDIENTE. ✓
  - RESTAURANTE consulta y edita su establecimiento → estado se conserva. ✓
  - ADMIN ve la lista de pendientes → aprueba o rechaza. ✓
  - CLIENTE intenta acceder a `/restaurantes/registro/` → 403. ✓
  - Usuario anónimo intenta acceder → redirige a `/login/`. ✓
- [x] 8.5 Módulo `usuarios` no modificado → 25 pruebas originales en verde. ✓

## Notes

- No modificar ningún archivo del módulo `usuarios`.
- Importar `rol_requerido` desde `usuarios.decorators`; no duplicarlo.
- El campo `estado` del modelo nunca se expone en formularios del propietario.
- `on_delete=PROTECT` en `propietario` evita borrar usuarios con establecimiento.
- TB-04, TB-06 son paralelas (ola 4); TB-05 espera a TB-04 (ola 5) porque las
  vistas del propietario usan los formularios.
- El total de pruebas verificado: 25 (módulo A) + 17 (módulo B) = 42.
- **TC-B-15:** verifica el filtro ORM. La vista pública de R2 consumirá este
  mismo filtro como queryset base cuando se implemente.
- **Módulo B completado.** La consulta pública se implementa en el Release 2, spec de catálogo.


### TB-09 — Panel principal del rol ADMIN

**Tipo:** Requerido · **Depende de:** TB-06 · **Archivos:** `restaurantes/views.py`,
`restaurantes/urls.py`, `templates/restaurantes/panel_administracion.html`,
`usuarios/views.py`, `templates/base.html`, `templates/usuarios/inicio.html`.

- [x] 9.1 Crear la vista `panel_administracion` protegida por `rol_requerido("ADMIN")`.
- [x] 9.2 Mostrar contadores de establecimientos PENDIENTE, APROBADO y RECHAZADO.
- [x] 9.3 Enlazar la cola de revisión y el catálogo público.
- [x] 9.4 Redirigir el login del rol ADMIN al panel propio de MIKU y actualizar navegación.
- [x] 9.5 Añadir pruebas de acceso por rol y de redirección de inicio de sesión.
- [ ] 9.6 Ejecutar la suite Django y verificar la interfaz en el navegador.

Nota: el panel funcional ADMIN no concede acceso a `/admin/` de Django, que sigue
requiriendo `is_staff` o `is_superuser`.


## Mejora complementaria de R2
- [x] Añadir fotografía opcional al modelo y migración `0002_establecimiento_fotografia`.
- [x] Permitir cargar/cambiar fotografía desde registro y edición del local (JPG/PNG, máximo 5 MB).
- [x] Mostrar fotografía en catálogo público, detalle, perfil del propietario y revisión ADMIN.
- [x] Añadir lista ADMIN con filtro por todos los estados.
- [x] Actualizar identidad visual de interfaz a fondo azul claro y navegación azul.
- [ ] Ejecutar `python manage.py check` y pruebas automatizadas en entorno con Django instalado.
