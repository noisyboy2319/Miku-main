# Requirements Document

## Introduction

MIKU es una plataforma web para descubrir restaurantes y consultar sus platos en
Ayacucho, Perú. Esta especificación cubre la autenticación y el control de acceso
del Release 1: registro, inicio de sesión, cierre de sesión, modelo de usuario con
roles, protección de rutas por rol y validaciones de formularios.

### Alcance
- **Incluido (R1.1, R1.2):** registro, inicio de sesión, cierre de sesión, roles y
  permisos, protección de rutas por rol, validaciones de formularios.
- **Excluido (specs separadas):** gestión de restaurantes (R1.3, R1.4), gestión de
  platos (R1.5), consulta y búsqueda (R2).
- **También fuera de R1:** recuperación de contraseña, verificación de correo,
  edición de perfil.

### Roles
- **ADMIN**: administra la plataforma; aprueba restaurantes. No es asignable desde
  el registro público.
- **RESTAURANTE**: gestiona su restaurante y sus platos.
- **CLIENTE**: descubre y busca restaurantes y platos.

### Historias de usuario
- Como visitante, quiero registrarme como CLIENTE o RESTAURANTE para acceder a la
  plataforma.
- Como usuario registrado, quiero iniciar sesión con mi nombre de usuario y
  contraseña.
- Como usuario autenticado, quiero cerrar sesión.
- Como administrador, quiero que mi rol no sea asignable desde el registro público.
- Como sistema, debo denegar el acceso a rutas según el rol del usuario.

## Glossary
- **EARS:** Easy Approach to Requirements Syntax; notación `WHEN <condición> THE
  SYSTEM SHALL <comportamiento>` usada en la sección Requirements.
- **Rol:** clasificación de una cuenta de usuario (ADMIN, RESTAURANTE o CLIENTE)
  que determina su acceso.
- **ADMIN:** rol de administrador de la plataforma; aprueba restaurantes. No se
  asigna desde el registro público.
- **RESTAURANTE:** rol de propietario de restaurante; gestiona su restaurante y sus
  platos.
- **CLIENTE:** rol de consumidor; descubre y busca restaurantes y platos.
- **username (nombre de usuario):** identificador de acceso de la cuenta.
- **correo electrónico:** dato solicitado en el registro; único y válido, pero no
  es el identificador de acceso.
- **ruta protegida:** ruta cuyo acceso está restringido por autenticación y/o rol.
- **403:** código HTTP "acceso prohibido" devuelto cuando un usuario autenticado no
  tiene el rol requerido.

## Requirements

### Registro

WHEN un visitante envía datos de registro válidos (nombre de usuario, correo, contraseña, confirmación, rol CLIENTE o RESTAURANTE)
THE SYSTEM SHALL crear la cuenta con el rol indicado y redirigir al inicio de sesión

WHEN un visitante envía un nombre de usuario ya registrado
THE SYSTEM SHALL mostrar el error "El nombre de usuario ya está en uso" y no crear la cuenta

WHEN un visitante envía un correo ya registrado
THE SYSTEM SHALL mostrar el error "El correo ya está registrado" y no crear la cuenta

WHEN un visitante envía un correo con formato inválido
THE SYSTEM SHALL mostrar el error "Ingrese un correo válido" y no crear la cuenta

WHEN un visitante envía contraseñas que no coinciden
THE SYSTEM SHALL mostrar el error "Las contraseñas no coinciden" y no crear la cuenta

WHEN un visitante envía una contraseña con menos de 8 caracteres
THE SYSTEM SHALL mostrar el error "La contraseña debe tener al menos 8 caracteres" y no crear la cuenta

WHEN un visitante envía una contraseña demasiado similar a sus datos personales
THE SYSTEM SHALL mostrar un error de validación y no crear la cuenta

WHEN un visitante envía una contraseña demasiado común
THE SYSTEM SHALL mostrar un error de validación y no crear la cuenta

WHEN un visitante envía una contraseña completamente numérica
THE SYSTEM SHALL mostrar un error de validación y no crear la cuenta

WHEN un visitante intenta registrarse con el rol ADMIN
THE SYSTEM SHALL rechazar el registro y no crear la cuenta

WHEN un visitante deja campos obligatorios vacíos
THE SYSTEM SHALL mostrar errores de validación por campo y no crear la cuenta

### Inicio de sesión

WHEN un usuario envía un nombre de usuario y contraseña válidos
THE SYSTEM SHALL autenticar la sesión y redirigir a la página de inicio

WHEN un usuario envía un nombre de usuario o contraseña inválidos
THE SYSTEM SHALL mostrar el error "Credenciales inválidas" y no autenticar

### Cierre de sesión

WHEN un usuario autenticado solicita cerrar sesión
THE SYSTEM SHALL terminar la sesión y redirigir a la página de inicio

### Roles y permisos

WHEN el sistema crea un usuario
THE SYSTEM SHALL asignar exactamente uno de los roles ADMIN, RESTAURANTE o CLIENTE

WHEN un usuario sin rol válido intenta acceder a una ruta protegida
THE SYSTEM SHALL denegar el acceso

### Protección de rutas por rol

WHEN un CLIENTE intenta acceder a una ruta reservada a ADMIN o RESTAURANTE
THE SYSTEM SHALL responder con error 403 (acceso prohibido)

WHEN un RESTAURANTE intenta acceder a una ruta reservada a ADMIN
THE SYSTEM SHALL responder con error 403 (acceso prohibido)

WHEN un usuario no autenticado intenta acceder a una ruta protegida
THE SYSTEM SHALL redirigir al inicio de sesión

### Casos límite y manejo de errores
- Nombre de usuario duplicado, correo duplicado, formato de correo inválido,
  contraseñas no coinciden, contraseña menor a 8 caracteres, contraseña
  similar/común/numérica, campos vacíos.
- Credenciales inexistentes o incorrectas.
- Acceso a rutas protegidas sin autenticación (redirige a login) o con rol
  insuficiente (403).
- Intento de registro como ADMIN.
- Usuario con rol no reconocido (caso defensivo; el campo `rol` tiene valor por
  defecto).
