"""
Configuración del proyecto MIKU.

Notas:
- AUTH_USER_MODEL se define ANTES de la primera migración (restricción de Django
  para modelos de usuario personalizados). No ejecutar `migrate` sin este ajuste.
- DEBUG=True y SECRET_KEY de ejemplo: válidos solo para el prototipo académico local.
"""

import os
from pathlib import Path

import dj_database_url

# Ruta base del proyecto.
BASE_DIR = Path(__file__).resolve().parent.parent

# En Render define SECRET_KEY (el blueprint la genera automáticamente).
SECRET_KEY = os.environ.get(
    "SECRET_KEY",
    "django-insecure-cambia-esta-clave-en-produccion-miku-r1",
)

# Local: True por defecto. Render: DEBUG=False en las variables de entorno.
DEBUG = os.environ.get("DEBUG", "True").strip().lower() in ("1", "true", "yes", "on")

# Render expone el dominio público en RENDER_EXTERNAL_HOSTNAME.
RENDER_EXTERNAL_HOSTNAME = os.environ.get("RENDER_EXTERNAL_HOSTNAME", "").strip()

ALLOWED_HOSTS = [
    host.strip()
    for host in os.environ.get("ALLOWED_HOSTS", "localhost,127.0.0.1").split(",")
    if host.strip()
]
if RENDER_EXTERNAL_HOSTNAME:
    ALLOWED_HOSTS.append(RENDER_EXTERNAL_HOSTNAME)
if not DEBUG:
    ALLOWED_HOSTS.append(".onrender.com")

# ----------------------------------------------------------------Aplicaciones
INSTALLED_APPS = [
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
    "usuarios",
    "restaurantes",
    "platos",
    "catalogo",
]

# -----------------------------------------------------------------Middleware
MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    # WhiteNoise sirve los archivos estáticos en producción (DEBUG=False).
    "whitenoise.middleware.WhiteNoiseMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
]

# ---------------------------------------------------------------------URLs
ROOT_URLCONF = "miku.urls"

# -----------------------------------------------------------------Templates
TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "DIRS": [BASE_DIR / "templates"],
        "APP_DIRS": True,
        "OPTIONS": {
            "context_processors": [
                "django.template.context_processors.debug",
                "django.template.context_processors.request",
                "django.contrib.auth.context_processors.auth",
                "django.contrib.messages.context_processors.messages",
            ],
        },
    },
]

# ---------------------------------------------------------------------WSGI
WSGI_APPLICATION = "miku.wsgi.application"

# ---------------------------------------------------------------Base de datos
# Por defecto SQLite (Render Free). Si existe DATABASE_URL se usa Postgres.
DATABASES = {
    "default": {
        "ENGINE": "django.db.backends.sqlite3",
        "NAME": os.environ.get("SQLITE_PATH", str(BASE_DIR / "db.sqlite3")),
    }
}

DATABASE_URL = os.environ.get("DATABASE_URL", "").strip()
if DATABASE_URL:
    DATABASES["default"] = dj_database_url.parse(
        DATABASE_URL,
        conn_max_age=600,
        conn_health_checks=True,
    )

# -------------------------------------------------------Modelo de usuario
# CRÍTICO: definir ANTES de la primera migración.
AUTH_USER_MODEL = "usuarios.Usuario"

# -------------------------------------------------------Política de claves
# Mínimo 8 caracteres + los 4 validadores de Django (decisión aprobada).
AUTH_PASSWORD_VALIDATORS = [
    {
        "NAME": "django.contrib.auth.password_validation.UserAttributeSimilarityValidator",
    },
    {
        "NAME": "django.contrib.auth.password_validation.MinimumLengthValidator",
        "OPTIONS": {"min_length": 8},
    },
    {
        "NAME": "django.contrib.auth.password_validation.CommonPasswordValidator",
    },
    {
        "NAME": "django.contrib.auth.password_validation.NumericPasswordValidator",
    },
]

# -------------------------------------------------------------Autenticación
# Redirecciones según el diseño (login/logout -> inicio).
LOGIN_URL = "/login/"
LOGIN_REDIRECT_URL = "/"
LOGOUT_REDIRECT_URL = "/login/"

# ---------------------------------------------------------Internacionalización
LANGUAGE_CODE = "es"
TIME_ZONE = "America/Lima"
USE_I18N = True
USE_TZ = True

# -------------------------------------------------------------------Estáticos
STATIC_URL = "/static/"
STATICFILES_DIRS = [BASE_DIR / "static"]
STATIC_ROOT = BASE_DIR / "staticfiles"

# WhiteNoise comprime y sirve los estáticos recolectados por collectstatic.
STORAGES = {
    "default": {
        "BACKEND": "django.core.files.storage.FileSystemStorage",
    },
    "staticfiles": {
        "BACKEND": "whitenoise.storage.CompressedStaticFilesStorage",
    },
}

# -------------------------------------------------------------------Multimedia
# Archivos subidos por los usuarios (fotografías de platos y establecimientos).
# En Render Free el disco es efímero: las fotos subidas se pierden al reiniciar.
MEDIA_URL = "/media/"
MEDIA_ROOT = Path(os.environ.get("MEDIA_ROOT", BASE_DIR / "media"))
SERVE_MEDIA = os.environ.get("SERVE_MEDIA", "0").strip() == "1"

# --------------------------------------------------------Campo auto por defecto
DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"

# --------------------------------------------------- Seguridad para producción
CSRF_TRUSTED_ORIGINS = [
    origin.strip()
    for origin in os.environ.get("CSRF_TRUSTED_ORIGINS", "").split(",")
    if origin.strip()
]
if RENDER_EXTERNAL_HOSTNAME:
    CSRF_TRUSTED_ORIGINS.append(f"https://{RENDER_EXTERNAL_HOSTNAME}")

# Render termina TLS en su proxy.
SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")
USE_X_FORWARDED_HOST = True

# En producción las cookies viajan solo por HTTPS (Render siempre usa HTTPS).
SECURE_COOKIES = os.environ.get(
    "SECURE_COOKIES", "0" if DEBUG else "1"
).strip() == "1"
if SECURE_COOKIES:
    SESSION_COOKIE_SECURE = True
    CSRF_COOKIE_SECURE = True

if not DEBUG:
    SECURE_CONTENT_TYPE_NOSNIFF = True
    SECURE_REFERRER_POLICY = "same-origin"
    X_FRAME_OPTIONS = "DENY"

# ------------------------------------------------------------------- Logging
# Render captura stdout/stderr; útil para diagnosticar el arranque.
LOGGING = {
    "version": 1,
    "disable_existing_loggers": False,
    "handlers": {
        "console": {
            "class": "logging.StreamHandler",
        },
    },
    "root": {
        "handlers": ["console"],
        "level": os.environ.get("LOG_LEVEL", "INFO"),
    },
}

# ---------------------------------------------------------------------------
# Recuperación de contraseña por correo
# ---------------------------------------------------------------------------
# Por defecto los correos se IMPRIMEN en la consola del servidor (útil para
# desarrollo y pruebas). Para enviar correos reales, define estas variables de
# entorno antes de iniciar el servidor (ver README):
#   MIKU_EMAIL_HOST, MIKU_EMAIL_PORT, MIKU_EMAIL_USER, MIKU_EMAIL_PASSWORD,
#   MIKU_EMAIL_USE_TLS (1 o 0) y MIKU_EMAIL_FROM.
if os.environ.get("MIKU_EMAIL_HOST"):
    EMAIL_BACKEND = "django.core.mail.backends.smtp.EmailBackend"
    EMAIL_HOST = os.environ["MIKU_EMAIL_HOST"]
    EMAIL_PORT = int(os.environ.get("MIKU_EMAIL_PORT", "587"))
    EMAIL_HOST_USER = os.environ.get("MIKU_EMAIL_USER", "")
    EMAIL_HOST_PASSWORD = os.environ.get("MIKU_EMAIL_PASSWORD", "")
    EMAIL_USE_TLS = os.environ.get("MIKU_EMAIL_USE_TLS", "1") == "1"
else:
    EMAIL_BACKEND = "django.core.mail.backends.console.EmailBackend"
DEFAULT_FROM_EMAIL = os.environ.get("MIKU_EMAIL_FROM", "MIKU <no-responder@miku.local>")
# El enlace de recuperación vence en 1 hora (por defecto Django usa 3 días).
PASSWORD_RESET_TIMEOUT = 3600
