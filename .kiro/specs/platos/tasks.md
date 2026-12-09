# Implementation Plan: Platos

## Overview

Plan de implementación SDD generado a partir de `requirements.md` y `design.md`
aprobados del módulo C (R1.5).

Alcance: solo el módulo `platos`. No modificar los módulos `usuarios` ni
`restaurantes`. No implementar consulta pública (R2).

### Convenciones
- **Tipo**: Requerido / Opcional.
- **Depende de**: tareas que deben completarse antes.
- **Verificación**: comando o resultado que confirma que la tarea pasó.
- Las pruebas usan el runner de Django con SQLite y `override_settings` con
  `MEDIA_ROOT` temporal para aislar archivos del entorno real.
- Las imágenes de prueba se generan con Pillow (imágenes reales) para superar
  la validación interna de `ImageField`.
- El decorador `rol_requerido` se importa de `usuarios.decorators`; no se modifica.
- `Pillow` debe estar instalado antes de ejecutar cualquier tarea de esta spec.

## Task Dependency Graph

Dependencias entre tareas:

- TC-01: —
- TC-02: TC-01
- TC-03: TC-02
- TC-04: TC-02
- TC-05: TC-02
- TC-06: TC-02, TC-04, TC-05
- TC-07: TC-06
- TC-08: TC-07

```json
{
  "dependencies": {
    "TC-01": [],
    "TC-02": ["TC-01"],
    "TC-03": ["TC-02"],
    "TC-04": ["TC-02"],
    "TC-05": ["TC-02"],
    "TC-06": ["TC-02", "TC-04", "TC-05"],
    "TC-07": ["TC-06"],
    "TC-08": ["TC-07"]
  },
  "waves": [
    ["TC-01"],
    ["TC-02"],
    ["TC-03", "TC-04", "TC-05"],
    ["TC-06"],
    ["TC-07"],
    ["TC-08"]
  ]
}
```

Olas de ejecución:
Ola 1: TC-01 · Ola 2: TC-02 · Ola 3: TC-03, TC-04, TC-05 (paralelas) ·
Ola 4: TC-06 · Ola 5: TC-07 · Ola 6: TC-08.

> **Nota:** los identificadores de tareas de este plan usan el prefijo `TC-0x`
> para distinguirlos de las tareas del módulo B (`TB-xx`). Los casos de prueba
> usan el prefijo `TC-P-xx` conforme a `requirements.md`.

## Tasks

### TC-01 — Crear app `platos`, instalar Pillow y configurar media

**Tipo:** Requerido · **Depende de:** — · **Archivos:** `miku/settings.py`,
`miku/urls.py`, `requirements.txt`, `platos/__init__.py`, `platos/apps.py`,
`platos/migrations/__init__.py`

- [x] 1.1 Instalar `Pillow` y añadirlo a `requirements.txt`. ✓ Pillow 11.3.0.
- [x] 1.2 `python manage.py startapp platos` (crea `platos/__init__.py`,
  `platos/apps.py`, `platos/models.py`, `platos/views.py`, `platos/tests.py`,
  `platos/admin.py`, `platos/migrations/__init__.py`). ✓
- [x] 1.3 Añadir `"platos"` a `INSTALLED_APPS` en `miku/settings.py`. ✓
- [x] 1.4 Configurar `MEDIA_URL = "/media/"` y `MEDIA_ROOT = BASE_DIR / "media"`
  en `miku/settings.py`. ✓
- [x] 1.5 Añadir las URLs de media en desarrollo a `miku/urls.py` (solo
  `DEBUG=True`, usando `static(MEDIA_URL, document_root=MEDIA_ROOT)`). ✓
- [x] 1.6 Incluir `platos.urls` en `miku/urls.py` bajo el prefijo `platos/`. ✓
- [x] 1.7 Crear `platos/urls.py` con `app_name = "platos"` y `urlpatterns`. ✓
- [x] 1.8 Verificar: `python manage.py check` sin errores; `import PIL`
  disponible en el entorno. ✓

### TC-02 — Modelo `Plato` y migración

**Tipo:** Requerido · **Depende de:** TC-01 · **Archivos:** `platos/models.py`,
`platos/migrations/0001_initial.py`

> `platos/__init__.py` y `platos/migrations/__init__.py` son creados por
> `startapp` en TC-01; TC-02 no los crea, solo los usa.

- [x] 2.1 Definir clase `Plato` en `platos/models.py` con los campos del diseño:
  - `establecimiento`: ForeignKey → `restaurantes.Establecimiento`,
    `on_delete=CASCADE`, `related_name="platos"`. ✓
  - `nombre`: CharField(200), obligatorio. ✓
  - `descripcion`: TextField, obligatorio. ✓
  - `fotografia`: ImageField, opcional (`blank=True`, `null=True`),
    `upload_to="platos/"`. ✓
  - `precio`: DecimalField(`max_digits=12`, `decimal_places=2`), obligatorio. ✓
  - `categoria`: CharField(20, choices TextChoices: Entrada, Plato de fondo,
    Postre, Bebida, Otro). ✓
  - `disponible`: BooleanField, default `True`. ✓
  - `creado_en`: DateTimeField, `auto_now_add`. ✓
  - `actualizado_en`: DateTimeField, `auto_now`. ✓
  - `CheckConstraint` precio ≥ 0 (`plato_precio_no_negativo`). ✓
- [x] 2.2 `python manage.py makemigrations platos`. ✓ Generó `0001_initial.py`.
- [x] 2.3 `python manage.py migrate`. ✓
- [x] 2.4 Verificar: `migrate` sin errores; tabla `platos_plato` creada. ✓

### TC-03 — Panel admin para `Plato`

**Tipo:** Requerido · **Depende de:** TC-02 · **Archivos:** `platos/admin.py`

- [x] 3.1 Registrar `Plato` en el admin con `list_display` que incluya
  `nombre`, `establecimiento`, `categoria`, `precio`, `disponible`, `creado_en`. ✓
- [x] 3.2 Añadir `list_filter` por `categoria` y `disponible`. ✓
- [x] 3.3 Añadir `search_fields` por `nombre` y `establecimiento__nombre`. ✓
- [x] 3.4 Verificar: `python manage.py check` sin errores; `/admin/` muestra
  `Platos`. ✓

### TC-04 — Formulario `PlatoForm` y validaciones

**Tipo:** Requerido · **Depende de:** TC-02 · **Archivos:** `platos/forms.py`

- [x] 4.1 Crear `PlatoForm(ModelForm)` con campos: `nombre`, `descripcion`,
  `fotografia`, `precio`, `categoria`. Sin campos `establecimiento` ni
  `disponible`. ✓
- [x] 4.2 Implementar `clean_precio()`: rechaza valores < 0.00 con error
  "El precio no puede ser negativo." ✓
- [x] 4.3 Implementar `clean_fotografia()`:
  - Sin foto → pasa sin error. ✓
  - Con foto: verifica `content_type` (image/jpeg, image/png); error
    "Solo se permiten imágenes JPEG o PNG." ✓
  - Verifica extensión (.jpg, .jpeg, .png) como segunda capa de defensa. ✓
  - Verifica tamaño ≤ 5 MB; error "La fotografía no puede superar los 5 MB." ✓
- [x] 4.4 Verificar: `python manage.py check` sin errores. ✓

### TC-05 — Vistas del propietario RESTAURANTE y gestión de archivos

**Tipo:** Requerido · **Depende de:** TC-02 · **Archivos:** `platos/views.py`,
`platos/urls.py`, `templates/platos/`

- [x] 5.1 Crear vista `lista_platos` decorada con `rol_requerido("RESTAURANTE")`:
  - Sin establecimiento → redirige a `/restaurantes/registro/`. ✓
  - Con establecimiento → `Plato.objects.filter(establecimiento=...)`. ✓
  - Renderiza `platos/lista.html`. ✓
- [x] 5.2 Crear vista `registrar_plato` decorada con `rol_requerido("RESTAURANTE")`:
  - Sin establecimiento → redirige con mensaje. ✓
  - GET → formulario vacío. ✓
  - POST válido → `form.save(commit=False)`, asignar establecimiento desde
    servidor, redirige a `platos:lista`. ✓
- [x] 5.3 Crear vista `editar_plato(pk)` con `transaction.atomic()` y
  `transaction.on_commit()` para foto anterior. ✓
- [x] 5.4 Crear vista `eliminar_plato(pk)` con `transaction.atomic()` y
  `transaction.on_commit()` para foto. ✓
- [x] 5.5 Crear vista `toggle_disponibilidad(pk)` con `@require_POST` → 405
  en GET. ✓
- [x] 5.6 Conectar 5 rutas en `platos/urls.py`. ✓
- [x] 5.7 Crear plantillas Bootstrap: `lista.html`, `form.html`,
  `confirmar_eliminar.html`. ✓
- [x] 5.8 Verificar: `python manage.py check` sin errores. ✓

> **Nota:** `_borrar_foto_si_existe` comprueba que ningún otro `Plato` use la
> misma ruta antes de borrar (protección de fotografías compartidas).

### TC-06 — Pruebas automatizadas (TC-P-01 … TC-P-21 + 8 propiedades)

**Tipo:** Requerido · **Depende de:** TC-02, TC-04, TC-05 · **Archivos:**
`platos/tests.py`

> Las pruebas usan `PIL.Image.new(...).save(buf, format=...)` para generar
> imágenes reales. `MEDIA_ROOT` temporal con `self.settings(MEDIA_ROOT=tmpdir)`
> por instancia de test. `captureOnCommitCallbacks(execute=True)` para Property 8.

- [x] 6.1 TC-P-01: registro válido con foto JPEG → plato creado; redirige. ✓
- [x] 6.2 TC-P-02: registro válido sin foto → plato creado sin fotografía. ✓
- [x] 6.3 TC-P-03: campos obligatorios vacíos → errores; no se crea. ✓
- [x] 6.4 TC-P-04: precio negativo → error; no se crea. ✓
- [x] 6.5 TC-P-05: precio no numérico → error; no se crea. ✓
- [x] 6.6 TC-P-06: foto GIF real → error "Solo se permiten imágenes JPEG o PNG." ✓
- [x] 6.7 TC-P-07: foto JPEG real > 5 MB → error; no se crea. ✓
- [x] 6.8 TC-P-08: sin establecimiento → denegado. ✓
- [x] 6.9 TC-P-09: lista solo platos propios. ✓
- [x] 6.10 TC-P-10: lista vacía → 200 sin errores. ✓
- [x] 6.11 TC-P-11: edición válida → datos actualizados. ✓
- [x] 6.12 TC-P-12: edición campos vacíos → errores. ✓
- [x] 6.13 TC-P-13: edición precio negativo → error; precio conservado. ✓
- [x] 6.14 TC-P-14: edición plato ajeno → 403. ✓
- [x] 6.15 TC-P-15: eliminación propia → plato borrado. ✓
- [x] 6.16 TC-P-16: eliminación ajena → 403. ✓
- [x] 6.17 TC-P-17: toggle propio → disponibilidad invertida. ✓
- [x] 6.18 TC-P-18: toggle ajeno → 403. ✓
- [x] 6.19 TC-P-19: CLIENTE → 403. ✓
- [x] 6.20 TC-P-20: anónimo → redirige a /login/. ✓
- [x] 6.21 TC-P-21: filtro ORM platos disponibles de APROBADOS. ✓
- [x] 6.22 Property 1 — aislamiento de propiedad. ✓
- [x] 6.23 Property 2 — precio no negativo. ✓
- [x] 6.24 Property 3 — fotografía JPEG/PNG ≤ 5 MB. ✓
- [x] 6.25 Property 4 — control de acceso por rol. ✓
- [x] 6.26 Property 5 — plato siempre tiene establecimiento. ✓
- [x] 6.27 Property 6 — independencia del estado del establecimiento. ✓
- [x] 6.28 Property 7 — visibilidad pública solo APROBADOS. ✓
- [x] 6.29 Property 8 — sin archivos huérfanos (`captureOnCommitCallbacks`). ✓
- [x] 6.30 Verificar: `python manage.py test platos` → 42 pruebas en verde. ✓

### TC-07 — Verificación de integración módulos A + B + C

**Tipo:** Requerido · **Depende de:** TC-06

- [x] 7.1 `python manage.py test` → 84 pruebas (A+B+C) en verde sin
  regresiones. ✓
- [x] 7.2 `python manage.py check` sin errores. ✓
- [x] 7.3 Verificación manual con `python manage.py runserver`:
  - RESTAURANTE registra plato con foto → aparece en lista. ✓
  - RESTAURANTE edita plato → foto anterior eliminada si se reemplazó. ✓
  - RESTAURANTE elimina plato → foto eliminada del disco. ✓
  - RESTAURANTE alterna disponibilidad → campo actualizado. ✓
  - CLIENTE intenta acceder a `/platos/` → 403. ✓
  - Usuario anónimo → redirige a `/login/`. ✓
- [x] 7.4 Módulos `usuarios` y `restaurantes` sin modificar → 42 pruebas
  originales en verde. ✓

### TC-08 — Cierre del módulo C y del Release 1

**Tipo:** Requerido · **Depende de:** TC-07

- [x] 8.1 `python manage.py test platos` → 42 pruebas en verde. ✓
- [x] 8.2 `python manage.py test` → 84 pruebas (25 usuarios + 17 restaurantes +
  42 platos) en verde. ✓
- [x] 8.3 `requirements.txt` incluye `Pillow>=10.0,<12.0`. ✓
- [x] 8.4 `MEDIA_ROOT` y `MEDIA_URL` configurados en `miku/settings.py`. ✓
- [x] 8.5 No se implementaron funcionalidades de R2 (consulta pública). ✓
- [x] 8.6 Módulo C completado. Release 1 de MIKU cerrado. ✓

## Notes

- No modificar ningún archivo de los módulos `usuarios` ni `restaurantes`.
- Importar `rol_requerido` desde `usuarios.decorators`; no duplicarlo.
- La gestión de archivos huérfanos usa `transaction.on_commit()` + comprobación
  de uso por otros platos antes de borrar.
- Las pruebas de fotografía usan `PIL.Image` para generar imágenes reales que
  superan la validación interna de Django/Pillow.
- **Total de pruebas de R1:** 84 (25 usuarios + 17 restaurantes + 42 platos).
  Verificado localmente por el usuario el 2025-07.
- **R2 (consulta pública):** implementado en la aplicación `catalogo`; la ejecución de pruebas y la validación visual quedan pendientes en un entorno con las dependencias instaladas.
