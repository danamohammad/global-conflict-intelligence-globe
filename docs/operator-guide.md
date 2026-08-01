# Operator guide

Day-to-day running and the review workflow.

## Starting and stopping

```bash
docker compose up --build -d   # start
docker compose ps              # status
docker compose logs -f         # follow logs
docker compose logs -f api     # one service
docker compose down            # stop, keeping data
```

Data lives in named volumes and survives `down`. Only `docker compose down -v` (or `make clean`)
deletes it.

## First run

1. Open http://localhost:3001. With no users yet, it offers a one-time form to create the
   administrator. There is no default account and no default password.
2. Choose a password of at least 12 characters. It is hashed with Argon2.
3. The token is held in `sessionStorage` and disappears when the tab closes.

## The review workflow

This is the core loop.

1. **Review queue** lists unpublished candidates, highest confidence first.
2. For each candidate, check in this order:
   - **Sources** — how many *independent families*, not how many articles. One family means one
     source, however many outlets carried it.
   - **Location** — is the accuracy radius honest? A country centroid at ±250 km is not a
     location, and should not be presented as one.
   - **Claims** — are casualty and damage figures attributed to someone, or floating?
   - **Weapons** — candidates only. If the evidence does not support a specific system, remove the
     association rather than leaving it to imply more than is known.
   - **Confidence explanation** — read the penalties. They usually name the actual problem.
3. Enter a **reason**. It is required, and it is published permanently.
4. **Approve** (publishes, status `CONFIRMED`) or **Reject** (archives, never published).

Approving publishes immediately unless the event is sensitive, in which case the publication delay
still applies on top.

### When you get it wrong

- **Correct** — fix the title, summary or domain. Old value, new value, reason and your account are
  published on the event page permanently.
- **Retract** — withdraw the event. It **stays publicly visible**, marked `RETRACTED`. That is
  deliberate: deleting it would erase the public record of the error.
- **Unpublish** — remove from public view without retracting. Use this for an event published in
  error that was never really an event, not for one that turned out to be wrong.

## Running collectors and processing on demand

```bash
docker compose exec collector-worker python run.py once
docker compose exec processing-worker python run.py once
```

Both otherwise run on their own interval (`COLLECTOR_POLL_INTERVAL_SECONDS`, default 300, and
`PROCESSING_POLL_INTERVAL_SECONDS`, default 60).

## Collector health

**Collectors → Collector health** shows each collector's state:

| State | Meaning |
| --- | --- |
| `healthy` | Last run succeeded |
| `error` | Last run failed; the error is shown |
| `disabled` | Switched off in configuration |
| `not_configured` | Enabled but missing credentials |

A collector needing credentials stays listed rather than disappearing, so the difference between
"nothing happened" and "we are not looking" is always visible.

**Reset checkpoint** clears stuck state so the collector re-reads from its source. It does not
delete already-ingested reports — deduplication by content hash prevents duplicates.

## Enabling a credential-bearing collector

1. Read the provider's current terms and confirm your use is permitted.
2. Add the credentials to `.env`.
3. Set the corresponding `COLLECTOR_*_ENABLED=true`.
4. `docker compose up -d collector-worker`
5. Check the collector health page.

Never put a credential in source or in a commit. `.env` is git-ignored; keep it that way.

## Adding a source

Add an entry to `data/seeds/sources.json`, then:

```bash
docker compose run --rm migrate    # seeding is idempotent
```

It appears under **Sources**, where it can be paused and resumed without affecting existing events.

## Monitoring

- **Overview** — review backlog, published events, processing backlog, failing collectors
- **Audit trail** — every action, actor and reason, newest first
- `GET /api/v1/system/metrics` — Prometheus format
- `GET /api/v1/system/readiness` — database, PostGIS and Redis

Watch the **processing backlog**. A number that climbs steadily means the pipeline is not keeping
up with collection.

## Backups

```bash
./scripts/backup.sh
./scripts/restore-test.sh
```

Run the restore test at least once before relying on the backups, and encrypt any copy that leaves
the device.

## Troubleshooting

**Nothing on the globe.** Events must be approved. Check the review queue; check that
`AUTO_PUBLISH_ENABLED` is `false` (it should be) and that you have approved something.

**Globe will not load.** The status strip and a text list appear instead when WebGL is
unavailable. Check the browser console; try the reduced-performance mode in the layer panel.

**Live updates say "reconnecting".** Check Redis: `docker compose ps redis`. Live push degrades
without it, but nothing else breaks.

**API returns 429.** You are rate limited. Slow down; the limits are in `.env`.

**Admin says the session expired.** Tokens expire after `JWT_EXPIRE_MINUTES`. Sign in again.

**Migration errors on start.** Look at `docker compose logs migrate`. The API waits for the
migrate service to complete, so a migration failure blocks startup rather than corrupting data.
