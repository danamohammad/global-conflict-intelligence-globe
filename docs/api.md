# API

Versioned under `/api/v1`. Interactive OpenAPI documentation is served at `/docs`, and the schema
at `/openapi.json`.

## If you consume this data

Three fields must survive into whatever you build, or you will misrepresent the source:

- **`status`** and **`confidence_score`** — an event is a reported claim unless its status says
  otherwise.
- **`accuracy_radius_m`** — the real location uncertainty. A coordinate pair without it implies
  precision that does not exist.
- **`is_synthetic`** — test fixtures must never be shown as real reports.

Exports embed an attribution string saying the same thing.

## Events

| Endpoint | Purpose |
| --- | --- |
| `GET /api/v1/events` | List published events |
| `GET /api/v1/events/{id}` | Single event |
| `GET /api/v1/events/{id}/sources` | Sources attached to the event |
| `GET /api/v1/events/{id}/source-graph` | Independent families and detected copy relationships |
| `GET /api/v1/events/{id}/claims` | Claims with attribution preserved |
| `GET /api/v1/events/{id}/weapons` | Candidate weapon identifications |
| `GET /api/v1/events/{id}/evidence` | Supporting and contradicting evidence, score explanation |
| `GET /api/v1/events/{id}/history` | Full change history |
| `GET /api/v1/events/{id}/corrections` | Public correction log |

An event that is not publicly visible returns `404`, identical to one that does not exist —
whether an unpublished event exists is not public information.

## Geographic

| Endpoint | Purpose |
| --- | --- |
| `GET /api/v1/geo/events` | Compact viewport payload for map refreshes |
| `GET /api/v1/geo/geojson` | GeoJSON FeatureCollection |
| `GET /api/v1/geo/clusters` | Server-side clusters for a zoom level (0–8) |
| `GET /api/v1/geo/heatmap` | Binned density, `metric=count|confidence` |
| `GET /api/v1/geo/czml` | CZML document for Cesium time-dynamic playback |

Clustering and heatmap aggregation run in PostgreSQL and return bounded row counts regardless of
how many events match.

## Reference

`GET /api/v1/weapons`, `/weapons/{id}`, `/platforms`, `/platforms/{id}`, `/actors`,
`/actors/{id}`, `/countries`, `/countries/{iso2}`, `/sources`.

## System

`GET /api/v1/system/health`, `/readiness`, `/collectors`, `/statistics`, `/timeline`, `/metrics`.

`/readiness` reports database, PostGIS and Redis separately. Redis being down does not fail
readiness — it degrades live push and shared rate limiting, not correctness.

`/metrics` is Prometheus text format: event counts, queue depth, per-collector health and item
totals.

## Live updates

| Endpoint | Transport |
| --- | --- |
| `WS /api/v1/live` | WebSocket |
| `GET /api/v1/live/sse` | Server-Sent Events fallback |
| `GET /api/v1/live/status` | Freshness and delay policy |

Message types: `event.published`, `event.updated`, `event.corrected`, `event.retracted`,
`event.rejected`, `event.unpublished`, `event.upserted`, `connection.resynchronise`.

Clients should treat `connection.resynchronise` as "refetch current state". After a connection
gap, the authoritative state is what the API says now, not a replayed backlog.

Every live payload carries `last_ingestion_at` and `publication_delay_minutes`, so an interface can
say plainly when data is delayed rather than implying real-time observation.

## Filtering

Accepted by the list, geo, timeline and export endpoints:

| Parameter | Notes |
| --- | --- |
| `min_lat`, `max_lat`, `min_lon`, `max_lon` | Bounding box |
| `center_lat`, `center_lon`, `radius_km` | Radius search (PostGIS, all three required) |
| `country` | ISO 3166-1 alpha-2 |
| `domain` | Event type |
| `status` | Event status |
| `weapon_id`, `weapon_category` | Weapon association |
| `min_confidence`, `max_confidence` | 0–100 |
| `start_date`, `end_date` | ISO 8601 |
| `search` | Title and summary text |
| `include_synthetic` | Default `true` |
| `sort` | `(event_time|created_at|confidence)_(asc|desc)` |
| `page`, `page_size` | `page_size` capped by `MAX_PAGE_SIZE` (default 200) |

Sorting always tie-breaks on `id`, so pagination is stable.

## Exports

`GET /api/v1/export/json`, `/geojson`, `/csv`, `/kml`, and
`GET /api/v1/export/event/{id}/report` for a printable single-event dossier including its
confidence explanation and source-independence summary.

All accept the same filters. Row counts are capped by `MAX_EXPORT_ROWS` (default 10,000).

## Administration

Under `/api/v1/admin`, bearer-token authenticated. Setup, login, review queue, approve, reject,
retract, unpublish, status change, correct, location update, publication delay, weapon
association, manual event creation, collector and source management, and the audit log.

`POST /api/v1/admin/setup` creates the first administrator and refuses to run once any user
exists. There is no default account and no default password.

## Rate limits

Public endpoints are limited per client address (default 120 requests / 60 s). Authentication
endpoints are limited far more tightly (10 / 5 min). Exceeding a limit returns `429` with
`Retry-After`.

Cache responses rather than polling tightly; the underlying data only changes as fast as the
collectors run.

## Errors

| Status | Meaning |
| --- | --- |
| `400` | Invalid parameter value or disallowed status transition |
| `401` | Missing, invalid or expired token |
| `403` | Authenticated but insufficient role |
| `404` | Not found, or not publicly visible |
| `409` | Conflict (e.g. weapon already associated) |
| `422` | Request validation failed |
| `429` | Rate limited |
| `500` | Internal error — generic message only; details are logged with the request ID |

Every response carries `X-Request-ID`, echoed from the request when supplied. Quote it when
reporting a problem.
