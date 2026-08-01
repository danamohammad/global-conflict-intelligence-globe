# Global Conflict Intelligence Globe

A public-source platform that collects reports of military, conflict and security incidents,
turns them into structured geographic events, and shows them on an interactive 3D Earth — with
the uncertainty attached.

The organising principle is that **a report is not a fact**. Most of this system exists to keep
that distinction visible: event statuses, confidence scores with published explanations,
source-independence graphs that stop copied reporting counting as corroboration, and an accuracy
radius on every location.

It runs entirely on a laptop through Docker Compose, needs no paid API keys, and can later be
published through Cloudflare Tunnel without opening a router port.

---

## Quick start

Requires Docker Desktop (or Docker Engine + Compose v2). Nothing else.

```bash
cp .env.example .env
```

Then set a real `JWT_SECRET` and `POSTGRES_PASSWORD` in `.env`. On macOS/Linux, `make setup` does
both steps and generates the secrets for you. On Windows, generate them with:

```bash
openssl rand -hex 32
```

Start the stack:

```bash
docker compose up --build -d
```

The first build takes a few minutes. Then:

| Service | URL |
| --- | --- |
| Public globe | http://localhost:3000 |
| Admin dashboard | http://localhost:3001 |
| API | http://localhost:8000 |
| Interactive API docs | http://localhost:8000/docs |
| Health | http://localhost:8000/api/v1/system/health |
| Readiness | http://localhost:8000/api/v1/system/readiness |

Ports are configurable via `WEB_PORT`, `ADMIN_PORT` and `API_PORT` in `.env`.

### First run

1. Open the admin dashboard at http://localhost:3001. There is **no default account and no
   default password** — the first visit offers a one-time form to create the administrator.
2. Collectors start automatically. To force an immediate cycle:

   ```bash
   docker compose exec collector-worker python run.py once
   ```

3. Turn the collected reports into event candidates:

   ```bash
   docker compose exec processing-worker python run.py once
   ```

4. Go to **Review queue** in the admin dashboard, give a reason, and approve an event.
5. It appears on the public globe at http://localhost:3000/globe.

Nothing is published without that approval step: `AUTO_PUBLISH_ENABLED` is `false` by default.

### Everyday commands

```bash
docker compose ps        # container status
docker compose logs -f   # follow logs
docker compose down      # stop (data is preserved in named volumes)
```

`make help` lists the shortcuts if you have `make` available.

---

## What it does

- **Collects** from RSS/Atom feeds, the GDELT public article index, analyst entry, and synthetic
  fixtures — none of which need credentials. Connectors for Telegram, Bluesky, Mastodon, YouTube,
  ACLED, NASA FIRMS, aviation and AIS ship disabled until credentials and licence terms are
  reviewed, and stay visible as "not configured" rather than disappearing.
- **Processes** each report through preprocessing, relevance classification, entity and claim
  extraction, event-type classification, geolocation, weapon candidate matching, clustering and
  confidence scoring. All deterministic by default: `LLM_PROVIDER=rules` needs no model, no GPU
  and no API key.
- **Distinguishes** claims from corroborated facts. Attribution phrases, hedging language,
  denials and retractions are extracted and preserved, and no model output alone can mark an
  event confirmed.
- **Scores** confidence 0–100 from published components and penalties, counting *independent
  source families* rather than article count. Every score ships with its explanation.
- **Displays** events on a CesiumJS globe with server-side clustering, viewport loading, time
  controls, playback, layer toggles and a text-equivalent list view when WebGL is unavailable.
- **Publishes** a documented, versioned API at `/api/v1` with exports in JSON, GeoJSON, CSV, KML
  and CZML — all carrying attribution, status, confidence and accuracy.

## What it deliberately does not do

This is a historical and near-real-time public-source record, not an operational system. It
contains no target recommendations, strike planning, ballistic, apogee or interception
calculations, weapon construction information, or guidance for evading detection. It does not
track individuals, does not publish precise live positions of active military platforms, and does
not predict where anything will travel next.

Where a report may describe an active military position, the location is coarsened to a grid and
held for at least 60 minutes before publication. That is a deliberate loss of precision and
timeliness. See [docs/safety-policy.md](docs/safety-policy.md).

---

## Repository layout

```text
apps/
  api/          FastAPI backend, SQLAlchemy models, Alembic migrations
  web/          Next.js public globe and event interface
  admin/        Next.js private review and administration dashboard
workers/
  collectors/   Source collectors (RSS, GDELT, synthetic, disabled adapters)
  processing/   Extraction pipeline: classify, geolocate, cluster, score
data/
  seeds/        Countries, actors, sources, weapon catalog, synthetic fixtures
  aliases/      Editable multilingual keyword and rule files
infrastructure/
  docker/       Dockerfiles for the backend and the two frontends
  cloudflare/   Tunnel configuration example
  monitoring/   Prometheus scrape config
scripts/        Migration, seeding and backup scripts
tests/          Backend unit and integration tests
docs/           Architecture, API, data model, deployment, policies
```

## Documentation

| Document | Contents |
| --- | --- |
| [docs/architecture.md](docs/architecture.md) | Services, data flow, technology choices |
| [docs/data-model.md](docs/data-model.md) | Tables, relationships, provenance model |
| [docs/api.md](docs/api.md) | Endpoints, filters, exports, rate limits |
| [docs/deployment.md](docs/deployment.md) | Production Compose, secrets, scaling notes |
| [docs/cloudflare-deployment.md](docs/cloudflare-deployment.md) | Publishing through Cloudflare Tunnel |
| [docs/operator-guide.md](docs/operator-guide.md) | Day-to-day running and review workflow |
| [docs/verification-policy.md](docs/verification-policy.md) | Statuses, clustering, confidence maths |
| [docs/source-policy.md](docs/source-policy.md) | What is collected, stored and republished |
| [docs/weapon-data-policy.md](docs/weapon-data-policy.md) | Limits on catalog content |
| [docs/safety-policy.md](docs/safety-policy.md) | Prohibited capabilities and location safeguards |
| [docs/data-retention-policy.md](docs/data-retention-policy.md) | Retention periods and deletion |
| [docs/takedown-policy.md](docs/takedown-policy.md) | Source removal without destroying the audit trail |

## Testing

```bash
# Backend unit tests (no database required)
python -m pytest tests/unit -q

# Frontend tests
cd apps/web && npm test

# Integration tests (needs the stack running)
python -m pytest tests/integration -q
```

## Security

Secrets live only in `.env`, which is git-ignored along with session files, tokens and database
dumps. Collectors block requests to loopback, link-local, private and cloud-metadata addresses.
Admin passwords are hashed with Argon2. See [SECURITY.md](SECURITY.md) for the full posture and
the known limitations.

## Licence

MIT — see [LICENSE](LICENSE). This covers the software only. Collected source material remains
the property of its publishers and is stored as metadata and short excerpts, never as full
reproductions.
