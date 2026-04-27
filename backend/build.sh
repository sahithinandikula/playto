#!/usr/bin/env bash
# Render build script for the Django backend
set -o errexit

pip install --upgrade pip
pip install -r requirements-prod.txt

python manage.py collectstatic --no-input
python manage.py migrate
python manage.py seed || echo "Seed data already exists or seed command unavailable, skipping."
