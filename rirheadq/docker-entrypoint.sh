#!/bin/sh
# Docker entrypoint for rirheadq production container.
# Runs collectstatic (needed by WhiteNoise manifest storage) then starts gunicorn.
set -e

echo "Running collectstatic..."
python manage.py collectstatic --noinput --settings=rirheadq.settings_prod

echo "Starting gunicorn..."
exec gunicorn rirheadq.wsgi:application \
    --bind 0.0.0.0:8000 \
    --workers 4 \
    --timeout 120 \
    --access-logfile - \
    --error-logfile -
