# Diseño: recuperación de cuenta

- Se usan las vistas de `django.contrib.auth` (`PasswordResetView`, `PasswordResetDoneView`, `PasswordResetConfirmView`,
  `PasswordResetCompleteView`) con plantillas propias en `templates/usuarios/` y rutas `usuarios:recuperar*`
  (`/recuperar/`, `/recuperar/enviado/`, `/recuperar/<uidb64>/<token>/`, `/recuperar/completo/`). No se agregan dependencias.
- Formularios `RecuperarPasswordForm` y `NuevaPasswordForm` en `usuarios/forms.py` (estilo Bootstrap y requisitos visibles).
- **Correo:** por defecto se imprime en la consola del servidor. Para enviar correos reales se definen variables de entorno
  (`MIKU_EMAIL_HOST`, `MIKU_EMAIL_PORT`, `MIKU_EMAIL_USER`, `MIKU_EMAIL_PASSWORD`, `MIKU_EMAIL_USE_TLS`, `MIKU_EMAIL_FROM`);
  ninguna clave se guarda en el repositorio.
- `PASSWORD_RESET_TIMEOUT = 3600` (1 hora).

## Limitaciones conocidas
- El envío por SMTP real no se probó en este entorno; las pruebas automáticas usan el buzón de prueba de Django.
- No hay límite de solicitudes por usuario.
