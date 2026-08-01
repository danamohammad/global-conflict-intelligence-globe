# Architecture

## Services

| Service | Image | Role |
| --- | --- | --- |
| `postgres` | `postgis/postgis:16-3.4` | Event store with PostGIS spatial indexing |
| `redis` | `redis:7-alpine` | Live-update pub/sub and shared rate-limit counters |
| `migrate` | backend | One-shot: applies migrations and seeds reference data, then exits |
| `api` | backend | FastAPI application serving `/api/v1` |
| `collector-worker` | backend | Polls sources on a schedule, writes `raw_reports` |
| `processing-worker` | backend | Turns raw reports into event candidates |
| `web` | frontend | Next.js public globe |
| `admin` | frontend | Next.js private review dashboard |

Optional profiles: `monitoring` (Prometheus + Grafana), `tunnel` (cloudflared), `llm` (Ollama).

The API, collector worker and processing worker share **one image**. All three need the `app`
package — models, configuration, safety logic — and sharing an image guarantees their dependency
versions cannot drift apart.

### Why a separate `migrate` service

Running `alembic upgrade head` in the API entrypoint means every replica races to apply the same
revision on startup. Instead, a one-shot service owns migrations, and `api`, `collector-worker` and
`processing-worker` all declare `depends_on: migrate: service_completed_successfully`. Exactly one
process migrates, no matter how many replicas start.

## Data flow

```text
   sources                collector-worker              postgres
  (RSS, GDELT,   ──────▶  fetch / normalize   ──────▶   raw_reports
   fixtures)              dedupe by hash                (processed = false)
                          checkpoint + backoff
                                                             │
                                                             ▼
                        processing-worker            ┌───────────────┐
                        1. preprocess         ◀──────┤ unprocessed   │
                        2. relevance                 └───────────────┘
                        3. extract claims
                        4. classify domain
                        5. geolocate  ──────▶ accuracy radius
                        6. match weapons ───▶ candidates only
                        7. cluster    ──────▶ existing event or new
                        8. score confidence ─▶ independent families
                                 │
                                 ▼
                              events (is_published = false)
                                 │
                                 │  publish to redis "gcig.live"
                                 ▼
                        ┌────────────────┐
                        │ admin review   │  human approval, with a reason
                        └────────────────┘
                                 │
                                 ▼
                       events (is_published = true)
                                 │
                    ┌────────────┴────────────┐
                    ▼                         ▼
                  api  ──── WS / SSE ───▶   web (Cesium globe)
```

## Key design decisions

### One publication gate, applied everywhere

`app/core/queries.py::public_visibility_clause` is the single definition of "may the public see
this". Every public read path composes it. This matters for safety: a withheld event must not be
reachable through `/geo/geojson` because someone forgot the filter there.

### Confidence counts source families, not articles

`app/core/source_independence.py` groups an event's reports by publisher host and by
near-duplicate text (word-shingle Jaccard and identical headlines), using union-find. The
confidence score consumes the family count. Twenty outlets running one wire story cannot inflate a
score.

### Shared pure logic lives in `app.core`

`text_utils`, `source_independence`, `extract`, `confidence`, `coarsening`, `ssrf_guard` and
`status_machine` are pure, dependency-light modules used by both the API and the processing
worker. Placing them in the shared `app` package avoids duplicating safety-critical logic across
two deployables where the copies could drift.

### Aggregation runs in PostgreSQL

Clustering (`/geo/clusters`) and density (`/geo/heatmap`) group in SQL over a floor-division grid,
returning at most a few hundred rows regardless of how many events match. The browser never
receives the full history. A GiST index on `events.geom` backs radius queries.

### Live updates cross a process boundary via Redis

The processing worker and the API are separate containers, so the worker publishes to the
`gcig.live` Redis channel and the API's `redis_bridge` task subscribes and fans out to WebSocket
sockets and SSE queues. If Redis is unavailable the pipeline continues and only live push
degrades — the API still serves everything correctly.

On reconnect, clients are told to **refetch** rather than being handed a replayed backlog. After a
gap the authoritative state is whatever the API says now.

### Cesium is loaded, not bundled

`apps/web/scripts/copy-cesium.mjs` copies the prebuilt CesiumJS distribution into `public/cesium`
before every build, and the app loads it with a script tag setting `window.CESIUM_BASE_URL`. This
sidesteps the webpack configuration that Cesium's workers and WASM assets otherwise require, and
lets the page render and degrade gracefully while a large library downloads.

WebGL is feature-detected before Cesium is touched. Without it, the globe is replaced by a
text-equivalent list of the same events.

### Rules before models

`LLM_PROVIDER=rules` is the default. Classification, extraction, geolocation and weapon matching
are deterministic and file-driven (`data/aliases/*.json`, `data/seeds/*.json`), editable without a
rebuild. The system is fully functional with no model available, which also makes its behaviour
reproducible and testable.

## Technology

**Backend** — Python 3.12, FastAPI, Pydantic v2, SQLAlchemy 2, Alembic, PostgreSQL + PostGIS,
Redis, structured JSON logging.

**Frontends** — Next.js 14 (App Router), TypeScript, React 18, Tailwind CSS, TanStack Query,
Zustand (globe client state), Zod (runtime response validation), CesiumJS.

**Runtime validation on the frontend is deliberate.** An event arriving without a status or an
accuracy radius must not be rendered as though it were confirmed and precisely located; Zod
parsing fails loudly instead.

## Scaling notes

- `api` is stateless and can be replicated behind a load balancer. WebSocket fan-out is per
  replica, but every replica subscribes to the same Redis channel, so all clients receive updates.
- `processing-worker` is **not** currently safe to replicate: it selects unprocessed reports
  without row locking, so two instances could process the same report. Adding
  `FOR UPDATE SKIP LOCKED` to the batch query is the change required.
- `collector-worker` must stay single-instance per collector; checkpoints are not locked.
