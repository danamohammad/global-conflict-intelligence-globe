# Data model

PostgreSQL with PostGIS. All timestamps are stored in UTC.

## Core tables

### `events`

The published record. One row per real-world event, assembled from one or more raw reports.

| Column | Notes |
| --- | --- |
| `id` | UUID primary key |
| `title`, `summary` | Neutral wording; corrections are logged separately |
| `domain` | Event type from the taxonomy |
| `status` | `event_status` enum — see verification-policy.md |
| `confidence_score` | 0–100 |
| `confidence_breakdown` | JSON: components, weights, penalties, explanation, source-independence graph |
| `event_time` | When the event is reported to have occurred |
| `created_at`, `updated_at` | Ingestion and last modification |
| `is_published` | Set only by an analyst approval (or `AUTO_PUBLISH_ENABLED`) |
| `publish_after` | Safety publication delay; both gates must pass |
| `latitude`, `longitude` | Nullable — an unlocatable event has no coordinates |
| `geom` | `POINT(4326)`, GiST-indexed, used for radius queries |
| `accuracy_radius_m` | Honest location uncertainty, always published with the point |
| `geolocation_method` | How the location was derived |
| `sensitivity_level` | `STANDARD` / `SENSITIVE` / `RESTRICTED` |
| `country_id` | Best-effort association |
| `is_synthetic` | Test fixture flag, surfaced everywhere in the UI |

Indexes: `event_time`, `status`, `domain`, `publish_after`, `is_published`, and GiST on `geom`.

### `raw_reports`

One row per ingested report. `content_hash` is uniquely constrained, which is what makes
re-ingestion idempotent.

Key columns: `collector_name`, `title`, `body`, `url`, `published_at`, `fetched_at`,
`content_hash`, `raw_metadata` (collector hints), `is_synthetic`, `processed`, `relevance_label`,
`event_id`.

### Provenance and audit

| Table | Purpose |
| --- | --- |
| `event_sources` | Links an event to the reports and source registry entries behind it |
| `event_versions` | Append-only snapshots: action, actor, reason, prior state |
| `event_corrections` | Public correction log: field, old value, new value, reason, reviewer |

These three are why a takedown can remove source material without erasing history.

### Taxonomy and reference

| Table | Purpose |
| --- | --- |
| `countries` | ISO codes and centroids (the last-resort geolocation) |
| `actors` | Actor categories with alias forms for recognition |
| `weapon_systems` | Catalog entries, each with its source citation |
| `weapon_aliases` | Alias forms used by the matcher |
| `event_weapon_associations` | Candidate identifications, confidence capped below 1.0 |
| `sources` | Registered outlets with reliability tier and active flag |

### Operations

| Table | Purpose |
| --- | --- |
| `users` | Admin accounts, Argon2 password hashes, roles |
| `collector_checkpoints` | Per-collector health, last success/attempt, error, item count |

## Relationships

```text
countries ──< actors
          ──< weapon_systems ──< weapon_aliases
                             ──< event_weapon_associations >── events
sources ──< raw_reports >── events
                        ──< event_sources >── events
events ──< event_versions
       ──< event_corrections
```

## Design notes

**Why `is_published` is separate from `status`.** Status describes what is *known* about an event;
publication describes whether it may be *shown*. Conflating them would mean an event could not be
`UNCONFIRMED` and published (which is the normal case for developing reporting), nor `CONFIRMED`
but withheld pending a delay.

**Why retracted events keep `is_published = true`.** Withdrawing an event from public view would
erase the record of the error. Retraction changes the status and adds a correction; visibility is
unchanged.

**Why coordinates are nullable.** Fabricating a location to satisfy a NOT NULL constraint is
exactly the failure this system exists to avoid. An event that cannot be located has no
coordinates and reports `geolocation_method = 'none'`.

**Why `confidence_breakdown` is JSON.** The component set and penalty catalogue evolve; storing the
computed explanation alongside the score means a historical event's score can always be explained
in the terms that produced it, even after the algorithm changes.

## Migrations

Alembic, in `apps/api/alembic/versions`. The initial revision creates the PostGIS extension before
any table. Migrations are applied by the one-shot `migrate` compose service, never by an API
replica, so concurrent starts cannot race.

## pgvector

Not required. Text similarity uses word-shingle Jaccard, which needs no extension and is
deterministic and explainable. If pgvector becomes available, embedding similarity can supplement
clustering; the fallback path must remain.
