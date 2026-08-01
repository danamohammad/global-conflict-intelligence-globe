#!/bin/sh
# API entrypoint.
#
# Migrations are NOT run here. A dedicated one-shot `migrate` service owns them
# so multiple API replicas can never race to apply the same revision. This
# container only serves; compose gates it on the migrate service completing.
set -e

echo "Starting uvicorn on 0.0.0.0:8000"
exec uvicorn app.main:app \
    --host 0.0.0.0 \
    --port 8000 \
    --proxy-headers \
    --forwarded-allow-ips '*' \
    --no-server-header
