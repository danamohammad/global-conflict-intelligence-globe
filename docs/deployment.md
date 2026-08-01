# Deployment

## Local development

```bash
cp .env.example .env      # then set JWT_SECRET and POSTGRES_PASSWORD
docker compose up --build -d
```

`make setup` does both steps and generates strong secrets, where `make` and `openssl` are
available.

## Required configuration

Compose refuses to start without `JWT_SECRET` — this is deliberate, so a deployment cannot
accidentally run on the development default.

| Variable | Why it matters |
| --- | --- |
| `JWT_SECRET` | Signs admin tokens. `openssl rand -hex 32` |
| `POSTGRES_PASSWORD` | Database credential; also update `DATABASE_URL` |
| `CORS_ORIGINS` | Must list the exact frontend origins |
| `APP_ENV` | Set to `production` to enable HSTS |

`NEXT_PUBLIC_*` values are **inlined into the frontend bundle at build time**. Changing them
requires rebuilding the `web` and `admin` images, not just restarting them.

## Production stack

`docker-compose.prod.yml` overlays production settings:

```bash
docker compose -f docker-compose.yml -f docker-compose.prod.yml up -d
```

It sets `APP_ENV=production`, removes host port publishing for everything except the reverse proxy
or tunnel, tightens restart policies and enables log rotation.

## Optional profiles

```bash
docker compose --profile monitoring up -d   # Prometheus + Grafana
docker compose --profile tunnel up -d       # Cloudflare Tunnel
docker compose --profile llm up -d          # Ollama
```

The default profile deliberately excludes all of these so a laptop start stays fast.

## Migrations

Owned by the one-shot `migrate` service. Both workers and the API wait on
`service_completed_successfully`, so exactly one process migrates regardless of replica count.

To re-run manually:

```bash
docker compose run --rm migrate
```

Seeding is idempotent — every loader skips records that already exist.

## Scaling

`api` is stateless and replicable. Each replica subscribes to the same Redis channel, so live
updates reach every connected client.

**`processing-worker` must stay at one replica.** It selects unprocessed reports without row
locking, so two instances could process the same report and create duplicate events. Adding
`FOR UPDATE SKIP LOCKED` to the batch query in `workers/processing/pipeline.py` is the change
required before replicating it.

`collector-worker` must also stay single-instance; checkpoints are not locked.

## Hardening checklist

Before exposing anything publicly:

- [ ] `JWT_SECRET` and `POSTGRES_PASSWORD` are freshly generated, not the template values
- [ ] `APP_ENV=production`
- [ ] `CORS_ORIGINS` lists only the real frontend origins
- [ ] Redis has `--requirepass` set if it is reachable from anywhere but the compose network
- [ ] PostgreSQL and Redis are not published to the host (they are not, by default)
- [ ] Cloudflare Access is in front of the admin hostname
- [ ] `JWT_EXPIRE_MINUTES` is short — tokens cannot be revoked before expiry
- [ ] Rate limiting is enabled and Redis is reachable so it is shared across replicas
- [ ] A backup has been taken **and** restore-tested
- [ ] `git status` is clean and `.env` is not tracked

## Backups

```bash
./scripts/backup.sh        # compressed dump into ./backups
./scripts/restore-test.sh  # restores the newest dump into a scratch DB and counts rows
```

Dumps contain the full event database and every stored source URL. Encrypt before copying
off-device:

```bash
gpg --symmetric --cipher-algo AES256 backups/gcig-<stamp>.sql.gz
```

Retention defaults to 14 days (`BACKUP_RETENTION_DAYS`). Schedule `backup.sh` with cron or Task
Scheduler; do not claim backups are configured until `restore-test.sh` has passed at least once.

## Observability

- `GET /api/v1/system/metrics` — Prometheus format
- `GET /api/v1/system/readiness` — database, PostGIS and Redis reported separately
- Structured JSON logs with request IDs on every response (`X-Request-ID`)
- Collector health per collector in the admin dashboard and in metrics

With the `monitoring` profile, Prometheus scrapes the API automatically using
`infrastructure/monitoring/prometheus.yml`.

## Upgrading

1. Take a backup and restore-test it.
2. Pull the new code.
3. `docker compose build`
4. `docker compose run --rm migrate`
5. `docker compose up -d`

Frontend environment changes require a rebuild, not just a restart.
