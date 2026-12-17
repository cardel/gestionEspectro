#!/bin/sh
set -eu

python manage.py migrate --noinput
python manage.py crear_roles
python manage.py cargar_datos
if [ "${CARGAR_EJEMPLOS:-1}" != "0" ]; then
    # En segundo plano: resolver las 16 instancias tarda un par de minutos y la app no debe esperar.
    python manage.py cargar_ejemplos --si-incompleto &
fi
python manage.py collectstatic --noinput --verbosity 0

if [ -n "${DJANGO_SUPERUSER_USERNAME:-}" ] && [ -n "${DJANGO_SUPERUSER_PASSWORD:-}" ]; then
    python manage.py createsuperuser --noinput --email "${DJANGO_SUPERUSER_EMAIL:-admin@localhost}" 2>/dev/null \
        || echo "El superusuario ${DJANGO_SUPERUSER_USERNAME} ya existe"
fi

exec "$@"
