#!/bin/sh
# One-shot schema migration and idempotent reference-data seeding.
#
# Runs as its own compose service so exactly one process applies migrations,
# no matter how many API or worker replicas start. Every seed loader skips
# records that already exist, so re-running this is safe.
set -e

cd /app/apps/api

echo "==> Applying database migrations"
alembic upgrade head

echo "==> Loading reference seed data (countries, weapons, sources, taxonomy)"
python /app/data/seeds/load_seeds.py

echo "==> Migration and seed complete"
