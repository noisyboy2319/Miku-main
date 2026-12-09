# Estructura del Proyecto

## Estructura real y organización por dominio

```text
Miku-main/
├─ .kiro/
│  ├─ steering/
│  └─ specs/
│     ├─ usuarios/
│     ├─ restaurantes/
│     ├─ platos/
│     └─ catalogo/
├─ miku/
├─ usuarios/
├─ restaurantes/
├─ platos/
├─ catalogo/
├─ templates/
│  ├─ usuarios/
│  ├─ restaurantes/
│  ├─ platos/
│  └─ catalogo/
├─ static/images/
├─ manage.py
├─ requirements.txt
└─ README.md
```

## Responsabilidades
- **usuarios**: modelo de usuario, registro, autenticación y roles (R1).
- **restaurantes**: registro, gestión propia y aprobación administrativa (R1).
- **platos**: gestión de platos por el propietario (R1).
- **catalogo**: consultas públicas de solo lectura, búsqueda, filtros, detalles y paginación (R2).

## Convenciones
- Apps Django en minúsculas y en español.
- Plantillas Django renderizadas en servidor y Bootstrap 5.3.3.
- Mantener separados los endpoints públicos de consulta y las vistas privadas de gestión.
- La visibilidad se debe filtrar en el QuerySet: establecimientos APROBADOS y platos DISPONIBLES que pertenezcan a establecimientos APROBADOS.
- No crear migraciones si no hay cambios de modelo.
