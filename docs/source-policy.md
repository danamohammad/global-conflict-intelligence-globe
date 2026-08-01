# Source policy

## What is collected

Only lawfully accessible public sources. Collectors do not bypass paywalls, access controls,
robots restrictions or platform protections, and do not access private channels or groups without
authorisation.

## What is stored

For each report:

- Source title
- Canonical URL
- Publisher
- Author, where available
- Publication date and fetch timestamp
- A short excerpt
- A SHA-256 content hash (for deduplication and copy detection)
- Extracted structured claims (places, weapon mentions, casualty and damage claims, attribution
  phrases, hedging, denials, retractions)

## What is not stored

- Full copyrighted article text, unless a licence explicitly permits it
- Media files of any kind. Only URLs and metadata are retained; nothing is downloaded or
  redistributed
- Personal information about ordinary individuals

## Republication

The platform republishes the title, a short excerpt and the structured claims, always alongside a
link to the original. It is a pointer to reporting, not a replacement for it.

Exports carry attribution, status, confidence, accuracy radius, timestamp and the synthetic flag,
so downstream consumers cannot easily strip the caveats.

## Collector conduct

Every collector:

- Uses retry with exponential backoff and jitter
- Persists a checkpoint so restarts do not re-ingest
- Deduplicates by content hash before writing
- Respects rate limits, and honours ETag / Last-Modified conditional requests where the publisher
  supports them
- Records the fetch timestamp and preserves the original source URL
- Passes every URL through the SSRF guard before requesting it
- Disables itself after repeated authentication failures rather than hammering the source
- Exposes health metrics, and stays visible as "not configured" when it lacks credentials

## Source reliability

Sources carry a reliability tier. A tier affects how a source's reports are weighed; it is never a
substitute for corroboration, and a high-tier source reporting alone still yields a single
independent source family.

Listing a source is not an endorsement of it.

## Credential-bearing collectors

Telegram, Bluesky, Mastodon, YouTube, ACLED, NASA FIRMS, aviation and AIS adapters ship
disabled. Before enabling any of them:

1. Read the provider's current terms of use and licence.
2. Confirm the intended use is permitted, including redistribution of anything derived.
3. Confirm the data cadence being claimed is one the provider actually supports — a batch-updated
   source must not be presented as live.
4. Supply credentials through `.env` only. Never in source, never in a commit.

Telegram session files are encrypted at rest and are git-ignored and docker-ignored.

## Sensor data limitations

Documented because presenting these as more than they are would be misleading:

- **Thermal anomalies (FIRMS)** indicate heat, not attacks. Satellite passes are infrequent,
  reporting is delayed, and fires of every kind are detected. A hotspot is supporting evidence
  only, correlated with an event through explicit logic, and shown as its own map layer.
- **AIS** can be switched off, delayed, spoofed, or simply out of receiver range. Absence proves
  nothing. MMSI is stored only as the provider's terms permit.
- **ADS-B** coverage is incomplete and skewed toward where receivers happen to be. An unidentified
  aircraft is not evidence of a military aircraft.

## Takedowns

See [takedown-policy.md](takedown-policy.md). Source material can be removed while the event and
its audit trail are preserved, so a takedown never silently rewrites history.
