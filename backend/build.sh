#!/usr/bin/env bash
# Exit immediately on failure
set -o errexit

echo "=== Installing Python dependencies ==="
pip install --upgrade pip
pip install -r requirements.txt

echo "=== Collecting static files ==="
python manage.py collectstatic --no-input

echo "=== Applying database migrations ==="
python manage.py migrate
