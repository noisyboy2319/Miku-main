# Producto

## Propósito
MIKU es una plataforma web gastronómica orientada a conectar consumidores con establecimientos de comida de Ayacucho, Perú. Los restaurantes administran sus establecimientos y platos; visitantes y clientes descubren la oferta que ha sido aprobada y está disponible.

## Contexto
Proyecto académico universitario de Ingeniería de Sistemas. Es un prototipo educativo que se ejecuta localmente y no debe presentarse como una plataforma comercial en producción.

## Metodología
Desarrollo con Spec-Driven Development (SDD). Las especificaciones se gestionan en `.kiro/specs/`; cada funcionalidad se implementa a partir de su spec.

## Release 1 (R1) — cerrado
1. Registro, inicio y cierre de sesión.
2. Roles ADMIN, RESTAURANTE y CLIENTE y control de acceso.
3. Registro, edición y aprobación/rechazo de establecimientos.
4. Registro, edición, eliminación y disponibilidad de platos.

## Release 2 (R2) — catálogo público
1. Listado y perfiles públicos de establecimientos APROBADOS.
2. Listado y detalle de platos DISPONIBLES de establecimientos APROBADOS.
3. Búsqueda de restaurantes y platos.
4. Filtros de platos por categoría y precio.
5. Paginación y adaptación móvil.

## Releases posteriores
Pedidos, reservas, pagos, reseñas, favoritos, geolocalización, recomendaciones y reportes permanecen fuera del alcance de R2 y requieren especificaciones propias.

## Reglas fundamentales
- No mostrar establecimientos PENDIENTES ni RECHAZADOS.
- No mostrar platos no disponibles.
- El propietario no modifica el estado de aprobación de su establecimiento.
- CLIENTE no administra establecimientos ni platos.
- No agregar dependencias ni alterar la arquitectura sin justificarlo.
