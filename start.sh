#!/usr/bin/env bash
# Exit immediately if a command exits with a non-zero status
set -o errexit

python backend/manage.py migrate

exec gunicorn --chdir backend config.wsgi:application
