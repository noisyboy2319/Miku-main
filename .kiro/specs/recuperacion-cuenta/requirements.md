# Requisitos: recuperación de cuenta (contraseña olvidada)

1. Desde el inicio de sesión, el usuario puede pedir un enlace para crear una nueva contraseña con el **correo** de su cuenta.
2. La respuesta es la misma exista o no el correo, para no revelar qué correos están registrados.
3. El correo incluye el enlace y el nombre de usuario (el inicio de sesión usa usuario, no correo).
4. El enlace **vence en 1 hora** y **solo se puede usar una vez**.
5. La nueva contraseña cumple los mismos validadores del registro; se muestran los requisitos y el botón «Mostrar contraseña».
6. Las cuentas inactivas no reciben correo. Funciona para los tres roles y no cambia el rol.

## Fuera de alcance
- Límite de intentos por IP o por correo.
- Verificación del correo al registrarse (planificada para R3).
