# Shared backend image for the API, the collector worker and the processing
# worker. All three need the `app` package (models, config, core logic) plus the
# data directory, so one image built from the repository root serves all of
# them and keeps their dependency versions identical by construction.
#
# Build context: repository root.

FROM python:3.14-slim AS base

ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    PIP_NO_CACHE_DIR=1 \
    PYTHONPATH=/app/apps/api:/app/workers/processing:/app/workers/collectors \
    DATA_DIR=/app/data

WORKDIR /app

# --- Dependency layer -------------------------------------------------------
# Copied first so dependency installs are cached across code changes.
FROM base AS deps

RUN apt-get update && apt-get install -y --no-install-recommends \
        build-essential \
        libpq-dev \
        curl \
    && rm -rf /var/lib/apt/lists/*

COPY apps/api/requirements.txt /tmp/api-requirements.txt
COPY workers/collectors/requirements.txt /tmp/collector-requirements.txt
COPY workers/processing/requirements.txt /tmp/processing-requirements.txt

RUN pip install --upgrade pip \
    && pip install -r /tmp/api-requirements.txt \
                   -r /tmp/collector-requirements.txt \
                   -r /tmp/processing-requirements.txt

# --- Runtime ----------------------------------------------------------------
FROM base AS runtime

# libpq5 is the runtime library; build-essential and headers stay out of the
# final image.
RUN apt-get update && apt-get install -y --no-install-recommends \
        libpq5 \
        curl \
    && rm -rf /var/lib/apt/lists/*

COPY --from=deps /usr/local/lib/python3.12/site-packages /usr/local/lib/python3.12/site-packages
COPY --from=deps /usr/local/bin /usr/local/bin

COPY apps/api /app/apps/api
COPY workers /app/workers
COPY data /app/data
COPY scripts /app/scripts

RUN chmod +x /app/apps/api/docker-entrypoint.sh \
    && find /app/scripts -name '*.sh' -exec chmod +x {} +

# Run as a non-root user. Nothing in the container needs to write to /app.
RUN useradd --create-home --uid 10001 gcig \
    && chown -R gcig:gcig /app
USER gcig

WORKDIR /app/apps/api

EXPOSE 8000

HEALTHCHECK --interval=15s --timeout=5s --start-period=40s --retries=5 \
    CMD curl -fsS http://localhost:8000/api/v1/system/health || exit 1

CMD ["/app/apps/api/docker-entrypoint.sh"]
