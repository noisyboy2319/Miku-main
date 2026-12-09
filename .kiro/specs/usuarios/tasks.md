# Implementation Plan: Usuarios

## Overview

Plan de implementación SDD generado a partir de `requirements.md` y `design.md`
aprobados. **No ejecutar ni escribir código hasta recibir autorización.**

Alcance: solo el módulo `usuarios` (R1.1, R1.2). No incluir `restaurantes`, `platos`
ni otros módulos.

### Convenciones
- **Tipo**: Requerido / Opcional.
- **Depende de**: tareas que deben completarse antes.
- **Verificación**: comando o resultado que confirma que la tarea pasó.
- Las pruebas usan el runner de Django con SQLite (sin dependencias extra).

## Task Dependency Graph

Dependencias entre tareas (cada tarea lista sus tareas predecesoras):

- T01: —
- T02: T01
- T03: T02
- T04: T03
- T05: T03
- T06: T03
- T07: T06
- T08: T03
- T09: T04, T05, T06, T07, T08

```json
{
  "dependencies": {
    "T01": [],
    "T02": ["T01"],
    "T03": ["T02"],
    "T04": ["T03"],
    "T05": ["T03"],
    "T06": ["T03"],
    "T07": ["T06"],
    "T08": ["T03"],
    "T09": ["T04", "T05", "T06", "T07", "T08"]
  },
  "waves": [
    ["T01"],
    ["T02"],
    ["T03"],
    ["T04", "T05", "T06", "T08"],
    ["T07"],
    ["T09"]
  ]
}
```

Olas de ejecución (paralelizables dentro de cada ola): Ola 1: T01 · Ola 2: T02 ·
Ola 3: T03 · Ola 4: T04, T05, T06, T08 · Ola 5: T07 · Ola 6: T09.

## Tasks

### T01 — Inicializar proyecto Django y app `usuarios`

**Tipo:** Requerido · **Depende de:** — · **Archivos:** `manage.py`,
`miku/settings.py`, `miku/urls.py`, `usuarios/`, `requirements.txt`, `.gitignore`

- [ ] 1.1 Crear entorno virtual (`python -m venv venv`) y activarlo en PowerShell.
- [ ] 1.2 Instalar Django y registrar `Django` en `requirements.txt`.
- [ ] 1.3 `django-admin startproject miku .` (paquete del proyecto en la raíz).
- [ ] 1.4 `python manage.py startapp usuarios`.
- [ ] 1.5 Añadir `usuarios` a `INSTALLED_APPS`.
- [ ] 1.6 Crear `.gitignore` (ignorar `venv/`, `db.sqlite3`, `__pycache__/`).
- [ ] 1.7 Verificar: `python -m django --version` responde; `python manage.py check` sin errores.

### T02 — Modelo de usuario con `rol` y settings

**Tipo:** Requerido · **Depende de:** T01 · **Archivos:** `usuarios/models.py`,
`miku/settings.py`

- [ ] 2.1 Definir `Usuario(AbstractUser)` con `rol` (choices ADMIN/RESTAURANTE/CLIENTE; por defecto CLIENTE).
- [ ] 2.2 Configurar `AUTH_USER_MODEL = 'usuarios.Usuario'` (antes de cualquier migración).
- [ ] 2.3 Configurar `AUTH_PASSWORD_VALIDATORS` con los 4 validadores (`MinimumLengthValidator` con mínimo 8).
- [ ] 2.4 Configurar `LOGIN_URL`, `LOGIN_REDIRECT_URL`, `LOGOUT_REDIRECT_URL`.
- [ ] 2.5 Verificar: `python manage.py check` sin errores.

### T03 — Migraciones iniciales

**Tipo:** Requerido · **Depende de:** T02

- [ ] 3.1 `python manage.py makemigrations usuarios`.
- [ ] 3.2 `python manage.py migrate`.
- [ ] 3.3 Verificar: `migrate` sin errores; tabla `usuarios_usuario` creada.

### T04 — Panel administrativo de Django

**Tipo:** Requerido · **Depende de:** T03 · **Archivos:** `usuarios/admin.py`

- [ ] 4.1 Registrar `Usuario` en el admin.
- [ ] 4.2 Confirmar que el acceso al admin se controla con `is_staff`/`is_superuser` (independiente de `rol`).
- [ ] 4.3 Crear un superusuario para verificación (`createsuperuser`).
- [ ] 4.4 Prueba: un usuario con `is_staff=False` no accede a `/admin/` (redirección/403).
- [ ] 4.5 Verificar: superusuario entra a `/admin/`; usuario no staff no entra.

### T05 — Registro de usuarios

**Tipo:** Requerido · **Depende de:** T03 · **Archivos:** `usuarios/forms.py`,
`usuarios/views.py`, `usuarios/urls.py`, `templates/`, `miku/urls.py`

- [ ] 5.1 Crear `usuarios/urls.py` e incluirlo en `miku/urls.py` (`include('usuarios.urls')`).
- [ ] 5.2 Formulario de registro: username, correo, contraseña, confirmación, rol (CLIENTE/RESTAURANTE).
- [ ] 5.3 Validaciones: username obligatorio y único; correo válido y único; contraseñas coinciden; contraseña pasa los validadores de Django (mín. 8, similitud, común, numérica); rol nunca ADMIN.
- [ ] 5.4 Vista de registro que crea el `Usuario` y redirige a `/login/` (sin auto-login).
- [ ] 5.5 Plantilla con Bootstrap y errores por campo.
- [ ] 5.6 Conectar ruta `/registro/`.
- [ ] 5.7 TC-01: registro válido CLIENTE → cuenta creada, redirige a login.
- [ ] 5.8 TC-02: registro válido RESTAURANTE → cuenta creada, redirige a login.
- [ ] 5.9 TC-03: username duplicado → error, sin cuenta.
- [ ] 5.10 TC-04: correo duplicado → error, sin cuenta.
- [ ] 5.11 TC-05: correo inválido → error de formato, sin cuenta.
- [ ] 5.12 TC-06: contraseñas no coinciden → error, sin cuenta.
- [ ] 5.13 TC-07: contraseña < 8 caracteres → error, sin cuenta.
- [ ] 5.14 TC-08: contraseña común/numérica/similar → error, sin cuenta.
- [ ] 5.15 TC-09: registro con rol ADMIN → rechazado, sin cuenta.
- [ ] 5.16 TC-10: campos vacíos → errores por campo, sin cuenta.
- [ ] 5.17 Verificar: `python manage.py test usuarios` con los casos de registro en verde.

### T06 — Inicio de sesión

**Tipo:** Requerido · **Depende de:** T03 · **Archivos:** `usuarios/views.py`,
`templates/`, `usuarios/urls.py`

- [ ] 6.1 Configurar `LoginView` de Django con plantilla Bootstrap.
- [ ] 6.2 Conectar ruta `/login/` (autenticación por username + contraseña).
- [ ] 6.3 Mostrar "Credenciales inválidas" en fallo.
- [ ] 6.4 TC-11: login válido → sesión autenticada, redirige al inicio.
- [ ] 6.5 TC-12: login inválido → no autentica, muestra error.
- [ ] 6.6 Verificar: tests de login en verde.

### T07 — Cierre de sesión

**Tipo:** Requerido · **Depende de:** T06 · **Archivos:** `usuarios/views.py`,
`templates/`, `usuarios/urls.py`

- [ ] 7.1 Configurar `LogoutView` (solo POST, anti-CSRF).
- [ ] 7.2 Conectar ruta `/logout/` (acceso autenticado).
- [ ] 7.3 Redirigir a `LOGOUT_REDIRECT_URL` al cerrar.
- [ ] 7.4 TC-13: logout de usuario autenticado → sesión cerrada, redirige al inicio.
- [ ] 7.5 Verificar: test de logout en verde.

### T08 — Protección de rutas por rol

**Tipo:** Requerido · **Depende de:** T03 · **Archivos:** `usuarios/decorators.py`
(o `usuarios/views.py`), `usuarios/urls.py`, `templates/`

- [ ] 8.1 Implementar helper/decorador `rol_requerido(roles)`.
- [ ] 8.2 Crear una ruta protegida de ejemplo por rol (p. ej. `/ejemplo/admin/`, `/ejemplo/restaurante/`) para probar el decorador.
- [ ] 8.3 No autenticado → redirige a `/login/`; rol insuficiente → 403.
- [ ] 8.4 TC-14: ruta protegida sin autenticación → redirige a login.
- [ ] 8.5 TC-15: CLIENTE a ruta de RESTAURANTE/ADMIN → 403.
- [ ] 8.6 TC-16: RESTAURANTE a ruta de ADMIN → 403.
- [ ] 8.7 TC-17: ADMIN a ruta restringida → acceso permitido.
- [ ] 8.8 Verificar: tests de protección en verde.

### T09 — Verificación local completa del módulo `usuarios`

**Tipo:** Requerido · **Depende de:** T04, T05, T06, T07, T08

- [ ] 9.1 Ejecutar `python manage.py test usuarios` y verificar que TC-01..TC-17 pasan.
- [ ] 9.2 `python manage.py runserver` y verificar manualmente registro → login → logout → acceso por rol.
- [ ] 9.3 Confirmar que no se incluyó código de `restaurantes`, `platos` ni otros módulos.
- [ ] 9.4 Verificar: suite completa en verde; flujos manuales locales correctos; alcance limitado a `usuarios`.

## Notes

- Sin código ni dependencias instaladas aún; la implementación inicia solo con
  autorización.
- Las pruebas usan el runner de Django con SQLite; no se requieren dependencias
  adicionales.
- Alcance limitado al módulo `usuarios` (R1.1, R1.2). No implementar
  `restaurantes`, `platos` ni otros módulos en este plan.
- `AUTH_USER_MODEL` debe configurarse en T02 antes de las migraciones de T03
  (restricción de Django).
