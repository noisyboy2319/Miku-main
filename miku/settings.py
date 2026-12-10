"""
Configuración del proyecto MIKU.

Notas:
- AUTH_USER_MODEL se define ANTES de la primera migración (restricción de Django
  para modelos de usuario personalizados). No ejecutar `migrate` sin este ajuste.
- DEBUG=True y SECRET_KEY de ejemplo: válidos solo para el prototipo académico local.
"""

import os
from pathlib import Path

# Ruta base del proyecto: d:\Miku
BASE_DIR = Path(__file__).resolve().parent.parent

# Prototipo académico local: clave de ejemplo (no para producción).
SECRET_KEY = "django-insecure-cambia-esta-clave-en-produccion-miku-r1"

DEBUG = True

ALLOWED_HOSTS = []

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
# SQLite local, como define el diseño.
DATABASES = {
    "default": {
        "ENGINE": "django.db.backends.sqlite3",
        "NAME": BASE_DIR / "db.sqlite3",
    }
}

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

# -------------------------------------------------------------------Multimedia
# Archivos subidos por los usuarios (fotografías de platos y establecimientos).
MEDIA_URL = "/media/"
MEDIA_ROOT = BASE_DIR / "media"

# --------------------------------------------------------Campo auto por defecto
DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"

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
