#!/usr/bin/env bash
set -euo pipefail
python -m pip install -r requirements-production.txt
DJANGO_SETTINGS_MODULE=config.production python manage.py collectstatic --noinput
