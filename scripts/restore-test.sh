#!/bin/sh
# Restore the newest backup into a scratch database and verify it.
#
# This is the step that turns "we take backups" into "our backups work". It
# never touches the live database: it creates gcig_restore_test, restores into
# it, counts rows, then drops it.
set -e

BACKUP_DIR="${BACKUP_DIR:-./backups}"
DB_USER="${POSTGRES_USER:-gcig}"
SCRATCH_DB="gcig_restore_test"

NEWEST="$(ls -1t "${BACKUP_DIR}"/gcig-*.sql.gz 2>/dev/null | head -n 1 || true)"
if [ -z "$NEWEST" ]; then
    echo "No backups found in ${BACKUP_DIR}. Run ./scripts/backup.sh first."
    exit 1
fi

echo "==> Testing restore of ${NEWEST}"

cleanup() {
    docker compose exec -T postgres psql -U "$DB_USER" -d postgres \
        -c "DROP DATABASE IF EXISTS ${SCRATCH_DB};" >/dev/null 2>&1 || true
}
trap cleanup EXIT

cleanup
docker compose exec -T postgres psql -U "$DB_USER" -d postgres \
    -c "CREATE DATABASE ${SCRATCH_DB};" >/dev/null

gunzip -c "$NEWEST" | docker compose exec -T postgres \
    psql -U "$DB_USER" -d "$SCRATCH_DB" -q >/dev/null

EVENTS="$(docker compose exec -T postgres psql -U "$DB_USER" -d "$SCRATCH_DB" \
    -tAc "SELECT count(*) FROM events;" | tr -d '[:space:]')"
REPORTS="$(docker compose exec -T postgres psql -U "$DB_USER" -d "$SCRATCH_DB" \
    -tAc "SELECT count(*) FROM raw_reports;" | tr -d '[:space:]')"

echo "==> Restore verified: ${EVENTS} events, ${REPORTS} raw reports"
echo "==> Dropping scratch database"
