#!/usr/bin/env bash
# Daily PostgreSQL backup with retention.
#
# - Dump in custom format (-Fc) so it can be restored with pg_restore.
# - Keeps the last $KEEP files and deletes anything older than $KEEP_DAYS.
# - Fails loudly if the dump is empty or pg_dump fails (systemd records it).
#
# Usage:
#   scripts/backup-db.sh                # prod (misaevision)
#   MISAE_BACKUP_DB=misaevision_dev ... # another database
#
# Environment (all optional):
#   MISAE_BACKUP_DIR   destination (default ~/misaevision-backups)
#   MISAE_BACKUP_DB    database name (default misaevision)
#   MISAE_BACKUP_KEEP  number of dumps to keep (default 14)
#   MISAE_BACKUP_DAYS  max age in days (default 30)
#   PGPASSWORD         database password (or ~/.pgpass)
set -euo pipefail

DIR="${MISAE_BACKUP_DIR:-$HOME/misaevision-backups}"
DB="${MISAE_BACKUP_DB:-misaevision}"
KEEP="${MISAE_BACKUP_KEEP:-14}"
DAYS="${MISAE_BACKUP_DAYS:-30}"
HOST="${MISAE_DB_HOST:-localhost}"
USER="${MISAE_DB_USER:-misae}"

mkdir -p "$DIR"
STAMP="$(date +%Y%m%d_%H%M)"
OUT="$DIR/${DB}_${STAMP}.dump"
TMP="$OUT.part"

echo "→ pg_dump $DB → $OUT"
pg_dump -h "$HOST" -U "$USER" -Fc -f "$TMP" "$DB"
SIZE=$(stat -c%s "$TMP")
if [ "$SIZE" -lt 100000 ]; then
    echo "ERROR: dump demasiado pequeño ($SIZE bytes)" >&2
    rm -f "$TMP"
    exit 1
fi
mv "$TMP" "$OUT"
echo "  ok: $(du -h "$OUT" | cut -f1)"

# Retention: age first, then keep only the newest $KEEP.
find "$DIR" -name "${DB}_*.dump" -type f -mtime +"$DAYS" -print -delete || true
ls -1t "$DIR/${DB}_"*.dump 2>/dev/null | tail -n +"$((KEEP + 1))" | while read -r old; do
    echo "  borrando $old"
    rm -f "$old"
done

echo "→ backups en $DIR:"
ls -1lh "$DIR/${DB}_"*.dump 2>/dev/null | tail -5
