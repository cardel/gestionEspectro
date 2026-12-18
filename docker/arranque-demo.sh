#!/bin/sh
# Un solo proceso: la clave de sesión se genera al arrancar y muere con la instancia.
set -eu
export DJANGO_SECRET_KEY="${DJANGO_SECRET_KEY:-$(python -c 'import secrets; print(secrets.token_urlsafe(50))')}"
exec gunicorn espectro.wsgi:application --bind "0.0.0.0:${PORT:-8080}" --workers 1 --threads 4 --timeout 60
