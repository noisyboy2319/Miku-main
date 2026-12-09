# Implementation Plan — Catálogo Público (Release 2)

## Overview

Plan de trabajo para habilitar el catálogo público de MIKU sin alterar la gestión privada implementada en R1.

## Tareas

- [x] **R2-T01 — Crear app y registrar rutas**: crear `catalogo`, añadirla a `INSTALLED_APPS` e incluir sus URLs.
- [x] **R2-T02 — Implementar listado y detalle de establecimientos**: filtrar por estado APROBADO y mostrar solo platos disponibles.
- [x] **R2-T03 — Implementar listado y detalle de platos**: filtrar por disponible y establecimiento aprobado.
- [x] **R2-T04 — Implementar búsqueda y filtros**: búsqueda por nombre/descripción/establecimiento, categoría y rango de precios.
- [x] **R2-T05 — Añadir paginación**: tamaños 9 y 12; conservar parámetros de consulta.
- [x] **R2-T06 — Construir interfaz responsive**: plantillas públicas, navegación de catálogo, accesos desde inicio e identidad visual MIKU.
- [x] **R2-T07 — Añadir pruebas automatizadas**: pruebas para acceso público, estado, disponibilidad, detalle, búsquedas, filtros y paginación.
- [x] **R2-T08 — Documentar requisitos y diseño SDD**: mantener requisitos, diseño y tareas en esta carpeta.
- [x] **R2-T12 — Integrar rol ADMIN en la experiencia R2**: agregar panel MIKU protegido por rol, redirección de login, accesos desde navegación y pruebas de permisos.
- [ ] **R2-T09 — Ejecutar verificación en entorno con dependencias**: `python manage.py check` y `python manage.py test`; registrar el resultado real.
- [ ] **R2-T10 — Validación manual de interfaz**: probar escritorio y móvil con navegador y capturar las pantallas principales.
- [ ] **R2-T11 — Preparar small release**: integrar a rama acordada, revisión de cambios y versión de entrega después de aprobar las verificaciones.

## Spike

**SPIKE-R2-01 — Búsqueda y filtros con ORM**

- Incertidumbre: comprobar si la búsqueda parcial, categoría y límites de precio pueden resolverse con el ORM de Django sin incorporar motor externo.
- Experimento planteado: consultas con `Q`, filtros por campos relacionados y `Decimal`, manteniendo el QuerySet público base.
- Decisión de diseño: comenzar con ORM nativo y paginación de Django; no agregar dependencias de búsqueda en esta versión.
- Estado: decisión documentada en el diseño. No se ha ejecutado una prueba comparativa de rendimiento ni se afirma que se haya hecho.

## Criterios para cerrar R2

1. Las pruebas nuevas (catálogo y panel ADMIN) y las 84 pruebas preexistentes se ejecutan en un entorno instalado.
2. `python manage.py check` no reporta problemas.
3. Se verifica manualmente que pendientes/rechazados y platos no disponibles no aparecen ni pueden abrirse por URL.
4. Se revisa la interfaz en escritorio y móvil.
5. El equipo confirma los cambios antes de commit o merge.


## Complementos visuales y administrativos
- [x] R2-T13: mostrar fotografías opcionales de restaurantes en catálogo y perfil.
- [x] R2-T14: agregar fotografía a registro/edición y revisión del ADMIN.
- [x] R2-T15: incluir filtro ADMIN por estado de establecimiento.
- [x] R2-T16: aplicar fondo azul claro y navegación azul a la interfaz.
- [ ] R2-T17: ejecutar verificación automatizada y validar carga real de imágenes en navegador.
