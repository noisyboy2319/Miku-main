# Design Document — Catálogo Público (Release 2)

## Overview

R2 agrega una capa pública de consulta sobre los modelos existentes `Establecimiento` y `Plato`. Se mantiene Django con vistas renderizadas en servidor, SQLite, plantillas y Bootstrap 5.3.3. Como mejora complementaria, `Establecimiento` incorpora una fotografía opcional mediante una migración incremental. No se agregan dependencias nuevas; Pillow ya está declarado en el proyecto.

## Decisiones técnicas

- Se crea una app Django independiente `catalogo` para separar las consultas públicas de las vistas privadas de administración de `restaurantes` y `platos`.
- Las páginas públicas no requieren autenticación: visitantes y usuarios registrados pueden consultar.
- No se crean modelos nuevos del catálogo; se amplía `Establecimiento` con la fotografía opcional mediante una migración incremental.
- La seguridad de visibilidad se aplica en los QuerySets del servidor, no solo mediante ocultación visual.
- Los listados se paginan con `django.core.paginator.Paginator`.
- Búsqueda y filtros usan el ORM de Django y parámetros GET.
- Los filtros de precio usan `Decimal`; valores inválidos o rangos invertidos producen una advertencia y no causan un error 500.
- Se conserva el Bootstrap 5.3.3 y no se incorpora JavaScript adicional.

## Acceso del rol ADMIN

El rol `ADMIN` utiliza el panel propio de MIKU en `/restaurantes/administracion/`, protegido con `rol_requerido("ADMIN")`. Desde el panel consulta el resumen de establecimientos y accede a la cola de pendientes en `/restaurantes/pendientes/`, donde puede aprobar o rechazar registros pendientes. El inicio de sesión redirige al ADMIN a ese panel.

Este acceso es distinto de `/admin/` de Django, cuya autorización depende de `is_staff`/`is_superuser`. No se debe confundir el rol funcional ADMIN con una cuenta técnica de superusuario. El ADMIN puede consultar el catálogo público, pero las vistas del catálogo siguen siendo de solo lectura.

## Arquitectura

### Componentes

- `catalogo/apps.py`: configuración de la aplicación.
- `catalogo/urls.py`: rutas públicas.
- `catalogo/views.py`: listados, búsqueda, filtros y detalles.
- `catalogo/tests.py`: pruebas de visibilidad, búsqueda, filtros, detalle y paginación.
- `restaurantes/views.py` y `templates/restaurantes/panel_administracion.html`: panel funcional del rol ADMIN y resumen de estados.
- `templates/catalogo/`: plantillas públicas.
- `static/images/`: propuestas de marca MIKU para la interfaz.

### Consultas de visibilidad

Establecimientos:

```python
Establecimiento.objects.filter(estado=Establecimiento.Estado.APROBADO)
```

Platos:

```python
Plato.objects.filter(
    disponible=True,
    establecimiento__estado=Establecimiento.Estado.APROBADO,
)
```

El filtro se aplica también a la vista de detalle de platos y de restaurantes. Un recurso oculto responde 404 para no revelar su existencia por una ruta pública.

## Rutas

| Ruta | Nombre | Método | Descripción |
|---|---|---|---|
| `/catalogo/` | `catalogo:restaurantes` | GET | Listado y búsqueda de establecimientos aprobados |
| `/catalogo/restaurantes/<id>/` | `catalogo:detalle_restaurante` | GET | Perfil público y platos disponibles |
| `/catalogo/platos/` | `catalogo:platos` | GET | Listado, búsqueda y filtros de platos disponibles |
| `/catalogo/platos/<id>/` | `catalogo:detalle_plato` | GET | Detalle de plato visible |
| `/restaurantes/administracion/` | `restaurantes:panel_administracion` | GET | Panel protegido del rol ADMIN |

## Parámetros GET

- Restaurantes: `q`, `page`.
- Platos: `q`, `categoria`, `precio_min`, `precio_max`, `page`.
- Los valores de `categoria` se restringen a las opciones de `Plato.Categoria.choices`.
- Los precios deben ser valores decimales finitos, no negativos, con máximo dos decimales y dentro del rango `DecimalField(max_digits=12, decimal_places=2)`.

## Tamaño de página

- Restaurantes: 9 registros.
- Platos: 12 registros.

Los tamaños se definen como constantes en `catalogo/views.py` y pueden ajustarse sin modificar la base de datos.

## Interfaz

- Navegación global hacia restaurantes y platos.
- Página inicial con accesos visibles al catálogo.
- Tarjetas adaptables para establecimientos y platos.
- Formularios GET para búsqueda y filtros, compatibles con navegación sin JavaScript.
- Logotipo horizontal SVG y versión ilustrada PNG en `static/images/`.
- Paleta de marca del logotipo: guinda `#751926` y naranja `#E0702F`.
- Paleta de interfaz web: fondo azul claro `#EAF3FB`, navegación azul oscuro `#174F78` y acentos azul medio `#2474A6`.

## Seguridad y privacidad

- Las vistas de catálogo son solo de lectura.
- No se usa un ID de establecimiento enviado por formulario para conceder permisos.
- Las páginas de detalle consultan QuerySets ya filtrados por visibilidad antes de resolver el ID.
- Los datos de contacto se muestran porque son campos de contacto capturados para el establecimiento; el equipo debe informar esto al propietario en las condiciones de registro.
- Las rutas existentes de gestión privada no se reemplazan ni se relajan.

## Correctness Properties

1. **Publicación de establecimientos:** todo establecimiento devuelto tiene `estado=APROBADO`.
2. **Publicación de platos:** todo plato devuelto tiene `disponible=True` y su establecimiento está aprobado.
3. **No exposición por URL:** detalles de establecimientos no aprobados y platos no visibles devuelven 404.
4. **Composición de filtros:** categoría y límites de precio se aplican dentro del conjunto público, nunca amplían la visibilidad.
5. **Solo lectura:** no existe endpoint público que modifique modelos.
6. **Compatibilidad R1:** se conservan modelos, formularios, rutas privadas, roles y reglas de los módulos previos.

## Dependencias

No se requiere dependencia externa adicional. Se utilizan `django.db.models.Q`, `django.core.paginator.Paginator`, `decimal.Decimal` y componentes ya disponibles en el stack.


## Fotografías de establecimientos e identidad azul
- La plantilla del catálogo y el detalle consultan `establecimiento.fotografia.url` solo cuando el campo tiene archivo; de lo contrario muestran un placeholder.
- Las imágenes se cargan desde `MEDIA_URL` en desarrollo; la aplicación ya configura `MEDIA_ROOT` y sirve multimedia con `DEBUG=True`.
- La interfaz global utiliza un fondo azul claro y una navegación azul; el contenido se mantiene en tarjetas claras para conservar legibilidad.
