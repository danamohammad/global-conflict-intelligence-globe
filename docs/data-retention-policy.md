# Data retention policy

## Retention periods

| Data | Retention | Rationale |
| --- | --- | --- |
| Events | Indefinite | The historical record is the product |
| Event versions and corrections | Indefinite, append-only | The audit trail must outlive the data it describes |
| Raw reports | Indefinite by default | Needed to recompute confidence and re-examine clustering |
| Raw report excerpts | Removable on request | See [takedown-policy.md](takedown-policy.md) |
| Collector checkpoints | Until reset by an operator | Operational state only |
| Audit log | Indefinite | Accountability |
| Database backups | 14 days by default (`BACKUP_RETENTION_DAYS`) | Balances recovery against holding copies |
| Application logs | Container lifetime unless shipped elsewhere | Contain request IDs, not credentials |

## Soft deletion

Events are never hard-deleted through the application. Rejection archives; retraction marks the
event retracted and keeps it publicly visible. Both preserve the version history.

The only supported hard deletion is source material removed under the takedown policy, which
preserves the event and its audit trail.

## What is deliberately not retained

- Media files — never downloaded in the first place
- Full copyrighted article text
- Personal information about ordinary individuals
- Credentials of any kind in logs. Secrets are redacted from structured logging, and Telegram
  session material is never logged

## Backups

`scripts/backup.sh` writes compressed dumps to `./backups`, which is git-ignored and
docker-ignored. Dumps contain the full event database and every stored source URL, so:

- Encrypt before copying off the device (the script prints a `gpg` command).
- Verify restores with `scripts/restore-test.sh`, which restores the newest dump into a scratch
  database and counts rows. An untested backup is not a backup.

## Operator responsibilities

Retention periods above are defaults for this codebase. An operator deploying publicly should
review them against whatever legal regime applies to them, and should document any deviation
alongside this file rather than editing it silently.
