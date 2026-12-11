#!/usr/bin/env bash
# Script de build para Render (Django + SQLite).
set -o errexit

pip install -r requirements.txt

python manage.py collectstatic --noinput
python manage.py migrate --noinput

# Datos de demostración (usuarios, local y platos). Es idempotente por PK.
python manage.py loaddata fixtures/demo.json || echo "Aviso: no se cargaron los datos demo."

# Crea el superusuario definido en las variables DJANGO_SUPERUSER_* (opcional).
python manage.py ensure_admin
