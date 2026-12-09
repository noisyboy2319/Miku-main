# Design Document

## Overview

Release 1 de MIKU. Stack: Django + plantillas + SQLite + Bootstrap. Esta spec
implementa la autenticación y el control de acceso base usado por las specs de
`restaurantes` y `platos`.

### Decisiones confirmadas
- Modelo de usuario personalizado basado en `AbstractUser` con un campo `rol`.
- `rol`: tres opciones ADMIN, RESTAURANTE, CLIENTE (choices); valor por defecto
  CLIENTE.
- Acceso al panel administrativo de Django controlado adicionalmente con
  `is_staff` e `is_superuser`, independiente del campo `rol`.
- El registro público no permite crear usuarios con rol ADMIN.
- Identificador de inicio de sesión: nombre de usuario (`username`). El correo se
  solicita en el registro pero no es el identificador de acceso.
- Política de contraseña: mínimo 8 caracteres y validadores de Django activados
  (`UserAttributeSimilarityValidator`, `MinimumLengthValidator` con mínimo 8,
  `CommonPasswordValidator`, `NumericPasswordValidator`) vía
  `AUTH_PASSWORD_VALIDATORS`.

### Decisiones tomadas
- Tras el registro, redirigir al inicio de sesión (sin auto-inicio de sesión).
- Reutilizar las vistas de autenticación de Django (`LoginView`, `LogoutView`).
- Logout por POST (anti-CSRF).

### Decisiones abiertas
- Ninguna pendiente.

### Fuera de alcance
- No incluye gestión de restaurantes ni platos.
- No incluye recuperación de contraseña ni verificación de correo (fuera de R1).

## Architecture

### Componentes
- App Django `usuarios`.
- Modelo `Usuario(AbstractUser)` con `rol`.
- Vistas: registro (propia), login y logout (vistas de Django configuradas).
- Decorador/helper de control de acceso por rol, p. ej. `rol_requerido('ADMIN')`,
  para proteger rutas según el rol del usuario autenticado.

### Flujo de datos
- Registro: formulario (nombre de usuario, correo, contraseña, confirmación,
  rol ∈ {CLIENTE, RESTAURANTE}) → validar (incluye validadores de contraseña de
  Django) → crear `Usuario` (rol elegido, nunca ADMIN) → redirigir a login.
- Login: formulario (nombre de usuario, contraseña) → autenticar → crear sesión
  → redirigir según rol: ADMIN a `/restaurantes/administracion/`, RESTAURANTE a
  `/restaurantes/mi-establecimiento/` y CLIENTE al inicio. Si existe un parámetro
  `next` seguro, se respeta.
- Logout: solicitud autenticada (POST) → cerrar sesión → redirigir a inicio.

## Components and Interfaces

### Rutas
| Ruta | Métodos | Acceso | Descripción |
|------|---------|--------|-------------|
| /registro/ | GET, POST | público | Formulario de registro |
| /login/ | GET, POST | público | Inicio de sesión |
| /logout/ | POST | autenticado | Cierre de sesión |

> Las rutas de `restaurantes` y `platos` se definen en sus specs; aquí solo se
> define el mecanismo de protección por rol que ellas reutilizarán. El rol ADMIN
> funcional de MIKU usa el panel de `/restaurantes/administracion/`; el Django
> Admin de `/admin/` es una consola técnica aparte que requiere `is_staff` o
> `is_superuser`.

### Validaciones de formularios
- Registro:
  - Campos obligatorios: nombre de usuario, correo, contraseña, confirmación, rol.
  - Nombre de usuario: obligatorio y único.
  - Correo: formato válido y único.
  - Contraseña: obligatoria; debe coincidir con la confirmación; mínimo 8
    caracteres; pasa los validadores de Django (similitud, longitud, común,
    numérica).
  - Rol: solo CLIENTE o RESTAURANTE; nunca ADMIN.
- Login:
  - Nombre de usuario y contraseña obligatorios; credenciales válidas.

## Data Models

- `Usuario` (extiende `AbstractUser`):
  - `rol`: CharField con choices (ADMIN, RESTAURANTE, CLIENTE); por defecto
    CLIENTE.
  - Hereda `username` (identificador de acceso), `email` (solicitado en el
    registro), contraseña (hash), `is_staff`, `is_superuser`, etc.
- En settings: `AUTH_USER_MODEL = 'usuarios.Usuario'` (antes de la primera
  migración) y `AUTH_PASSWORD_VALIDATORS` con los cuatro validadores de Django.

## Correctness Properties

### Property 1: Unicidad del nombre de usuario

**Condición:** Ningunas dos cuentas comparten el mismo `username`; el nombre de
usuario es único en todo el sistema.

**Verificación:** TC-03 (registro con nombre de usuario duplicado devuelve error y
no crea la cuenta). La unicidad se exige a nivel del modelo y del formulario de
registro.

**Validates: Requirements 1.2**

### Property 2: Unicidad del correo electrónico

**Condición:** Cada cuenta tiene un `email` único y de formato válido; dos cuentas
no comparten el mismo correo.

**Verificación:** TC-04 (registro con correo duplicado rechazado) y TC-05 (registro
con correo de formato inválido rechazado).

**Validates: Requirements 1.3, 1.4**

### Property 3: Imposibilidad de crear administradores por el registro público

**Condición:** El registro público nunca crea cuentas con rol ADMIN; el formulario
solo ofrece los roles CLIENTE y RESTAURANTE, y el servidor rechaza cualquier
intent de registrar con rol ADMIN.

**Verificación:** TC-09 (registro con rol ADMIN es rechazado y no se crea la
cuenta).

**Validates: Requirements 1.10**

### Property 4: Protección de rutas según el rol

**Condición:** Una ruta protegida sin autenticación redirige al inicio de sesión; un
usuario autenticado con rol insuficiente recibe 403 (acceso prohibido).

**Verificación:** TC-14 (sin autenticación → redirige a login), TC-15 y TC-16 (rol
insuficiente → 403) y TC-17 (ADMIN accede a su ruta restringida).

**Validates: Requirements 5.1, 5.2, 5.3**

### Property 5: Validación de contraseñas

**Condición:** Toda contraseña almacenada supera los validadores de Django (mínimo
8 caracteres, no similar a los datos del usuario, no común, no completamente
numérica) y se guarda con hash.

**Verificación:** TC-06 (contraseñas que no coinciden), TC-07 (contraseña menor a 8
caracteres) y TC-08 (contraseña común/numérica/similar).

**Validates: Requirements 1.5, 1.6, 1.7, 1.8, 1.9**

### Property 6: Control de acceso al panel administrativo

**Condición:** El acceso al panel administrativo de Django depende de `is_staff` /
`is_superuser`, no del campo `rol`; un usuario con `is_staff=False` no accede al
admin sin importar su `rol`.

**Verificación:** prueba de la tarea T04 (un usuario con `is_staff=False` no accede
a `/admin/`; el superusuario sí).

**Validates: Requirements 4.1**

## Error Handling

- Formularios inválidos: errores por campo, sin crear cuenta ni autenticar.
- Credenciales inválidas: mensaje genérico "Credenciales inválidas".
- Acceso no autorizado: redirección a login (no autenticado) o 403 (rol
  insuficiente).

## Testing Strategy

Casos a implementar (documentación; sin código aún):

| ID | Caso | Resultado esperado |
|----|------|--------------------|
| TC-01 | Registro válido con rol CLIENTE | Cuenta creada; redirige a login |
| TC-02 | Registro válido con rol RESTAURANTE | Cuenta creada; redirige a login |
| TC-03 | Registro con nombre de usuario duplicado | Error; no se crea la cuenta |
| TC-04 | Registro con correo duplicado | Error; no se crea la cuenta |
| TC-05 | Registro con correo de formato inválido | Error de formato; no se crea la cuenta |
| TC-06 | Registro con contraseñas que no coinciden | Error; no se crea la cuenta |
| TC-07 | Registro con contraseña < 8 caracteres | Error; no se crea la cuenta |
| TC-08 | Registro con contraseña común/numérica/similar | Error; no se crea la cuenta |
| TC-09 | Registro con rol ADMIN | Rechazado; no se crea la cuenta |
| TC-10 | Registro con campos obligatorios vacíos | Errores por campo; no se crea la cuenta |
| TC-11 | Login con nombre de usuario y contraseña válidos | Sesión autenticada; redirige al inicio |
| TC-12 | Login con credenciales inválidas | No autentica; muestra error |
| TC-13 | Logout de usuario autenticado | Sesión cerrada; redirige al inicio |
| TC-14 | Acceso a ruta protegida sin autenticación | Redirige a login |
| TC-15 | CLIENTE accede a ruta de RESTAURANTE/ADMIN | 403 |
| TC-16 | RESTAURANTE accede a ruta de ADMIN | 403 |
| TC-17 | ADMIN accede a ruta restringida | Acceso permitido |

> Los casos TC-14 a TC-17 requieren una ruta protegida de ejemplo para ejercitar el
> decorador `rol_requerido`; se define una ruta de prueba dentro de `usuarios` (o en
> las propias pruebas).
