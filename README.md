# MIKU — Plataforma gastronómica de Ayacucho

Proyecto académico Django. Este paquete contiene el Release 1 (gestión de usuarios, establecimientos y platos) y la implementación propuesta del Release 2 (catálogo público).

## Tecnologías

- Python
- Django 4.2 o superior y menor que 6.0
- SQLite
- HTML, CSS, Bootstrap 5.3.3 y JavaScript del bundle de Bootstrap
- Pillow para fotografías de platos y establecimientos

## Instalación local (Windows PowerShell)

```powershell
python -m venv venv
.\venv\Scripts\Activate.ps1
pip install -r requirements.txt
python manage.py check
python manage.py migrate
python manage.py test
python manage.py runserver
```

Abre `http://127.0.0.1:8000/`.

## Roles del sistema

- **ADMIN:** ingresa al panel de administración de MIKU en `/restaurantes/administracion/`; consulta el resumen, revisa fotografías y filtra los establecimientos por TODOS, PENDIENTE, APROBADO o RECHAZADO. Puede aprobar o rechazar solo los pendientes y consultar el catálogo público.
- **RESTAURANTE:** gestiona únicamente su propio establecimiento y sus platos; puede consultar el catálogo.
- **CLIENTE:** consulta el catálogo público, sin permisos de gestión.
- **Visitante:** puede consultar el catálogo sin iniciar sesión.

El panel funcional de MIKU para ADMIN es distinto de `/admin/` de Django. La consola técnica de Django requiere `is_staff` o `is_superuser`; tener `rol=ADMIN` no concede ese acceso automáticamente.

## Rutas principales

- `/` — inicio.
- `/catalogo/` — listado/búsqueda de restaurantes aprobados.
- `/catalogo/restaurantes/<id>/` — perfil público de restaurante.
- `/catalogo/platos/` — búsqueda y filtros de platos disponibles.
- `/catalogo/platos/<id>/` — detalle de plato.
- `/restaurantes/administracion/` — panel principal del rol ADMIN.
- `/restaurantes/administracion/establecimientos/` — lista administrativa con fotografía y filtro por estado.
- `/restaurantes/registro/` y `/restaurantes/mi-establecimiento/` — gestión propia del rol RESTAURANTE.
- `/restaurantes/pendientes/` — cola de revisión y aprobación/rechazo para ADMIN.
- `/platos/` — gestión de platos del propietario.

## Reglas de publicación de R2

Cada propietario puede cargar una fotografía JPG o PNG de hasta 5 MB al registrar o editar su establecimiento. La fotografía aparece en el catálogo público, el perfil del local y el panel ADMIN; si no se carga una imagen, se muestra un marcador alternativo.

El catálogo muestra solo establecimientos con estado `APROBADO`. Un plato se muestra únicamente si `disponible=True` y su establecimiento está `APROBADO`. Los detalles de recursos que no cumplen esas condiciones devuelven HTTP 404.

La interfaz web utiliza un fondo azul claro (`#EAF3FB`) y navegación principal azul (`#174F78`).

Para actualizar una base de datos existente, ejecutar `python manage.py migrate` para aplicar el campo de fotografía. En desarrollo, las imágenes se sirven desde `MEDIA_URL`; en producción debe configurarse almacenamiento multimedia seguro.

## Correcciones de la matriz de fricción (Laboratorio 10)

Tras la prueba de usabilidad cruzada se corrigieron los hallazgos de MIKU (HU-01 a HU-09). El detalle y la
trazabilidad están en `.kiro/specs/correcciones-friccion/`. Resumen:

- Registro: tipo de cuenta obligatorio y explicado, requisitos de contraseña visibles y botón «Mostrar contraseña».
- Barra superior por rol (Mi local, Mis platos, Panel ADMIN, Pendientes) y pantalla de «Acceso no permitido».
- Registro y edición del local: teléfono, dirección y correo validados; no se repiten entre locales.
- Rechazo de un establecimiento con motivo obligatorio, visible para el propietario (requiere `python manage.py migrate`).
- Platos: ayudas de foto y precio, formato único `S/ 12.00`, quitar foto y disponibilidad visible.

## Verificación de platos y locales

- Los **platos** nuevos quedan «En revisión» y solo se ven en el catálogo cuando el ADMIN los aprueba (menú **Revisar platos**).
- Si el restaurante cambia el **nombre, la descripción o la foto** de un plato, o los datos o la foto de su **local**, vuelven a revisión y se ocultan del catálogo hasta una nueva aprobación. Precio, categoría y disponibilidad no la piden.
- El ADMIN puede **retirar** un plato o local aprobado para verificarlo otra vez.
- Detalle y campos configurables: `.kiro/specs/verificacion-contenido/` y `restaurantes/revision.py`.
- Al actualizar ejecuta `python manage.py migrate`; los platos que ya existían quedan como aprobados.

## Recuperación de contraseña

Desde «Iniciar sesión» → «¿Olvidaste tu contraseña?». El enlace llega por correo y vence en 1 hora.
Por defecto el correo se **imprime en la consola del servidor**. Para enviarlo de verdad define antes de iniciar el servidor:

```
MIKU_EMAIL_HOST=smtp.tu-proveedor.com
MIKU_EMAIL_PORT=587
MIKU_EMAIL_USER=tu_usuario
MIKU_EMAIL_PASSWORD=tu_clave
MIKU_EMAIL_USE_TLS=1
MIKU_EMAIL_FROM="MIKU <no-responder@tudominio.com>"
```

## Documentación SDD

Las especificaciones del catálogo están en `.kiro/specs/catalogo/requirements.md`, `design.md` y `tasks.md`. Las especificaciones históricas de R1 se conservan en sus carpetas respectivas.

## Estado de verificación de esta entrega

Las pruebas de R2 se añadieron al proyecto. En el entorno donde se preparó este paquete no fue posible instalar Django/Pillow porque no había conexión al índice de paquetes; por tanto, `manage.py check` y `manage.py test` todavía deben ejecutarse en el entorno local del equipo. No se afirma que las pruebas hayan pasado.

El ZIP de entrada no contenía `.git`, por lo que no se puede informar su rama ni su estado de cambios sin volver a descargarlo/extraerlo desde un clon Git real.
