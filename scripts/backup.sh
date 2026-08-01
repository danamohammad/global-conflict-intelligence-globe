#!/bin/sh
# Compressed PostgreSQL backup into ./backups.
#
# Verify a backup before trusting it: ./scripts/restore-test.sh actually
# restores the newest dump into a scratch database and counts the rows. A
# backup that has never been restored is not a backup.
set -e

BACKUP_DIR="${BACKUP_DIR:-./backups}"
RETENTION_DAYS="${BACKUP_RETENTION_DAYS:-14}"
DB_USER="${POSTGRES_USER:-gcig}"
DB_NAME="${POSTGRES_DB:-gcig}"
STAMP="$(date -u +%Y%m%dT%H%M%SZ)"
TARGET="${BACKUP_DIR}/gcig-${STAMP}.sql.gz"

mkdir -p "$BACKUP_DIR"

echo "==> Dumping database ${DB_NAME}"
docker compose exec -T postgres pg_dump \
    --username "$DB_USER" \
    --dbname "$DB_NAME" \
    --clean --if-exists --no-owner --no-privileges \
    | gzip -9 > "$TARGET"

SIZE="$(du -h "$TARGET" | cut -f1)"
echo "==> Wrote ${TARGET} (${SIZE})"

echo "==> Pruning backups older than ${RETENTION_DAYS} days"
find "$BACKUP_DIR" -name 'gcig-*.sql.gz' -mtime "+${RETENTION_DAYS}" -print -delete || true

cat <<'NOTE'

Off-device copies are NOT automatic. These dumps contain the full event
database and every stored source URL. Before copying them anywhere, encrypt
them, for example:

    gpg --symmetric --cipher-algo AES256 backups/gcig-<stamp>.sql.gz

then copy only the resulting .gpg file. See docs/deployment.md.
NOTE
