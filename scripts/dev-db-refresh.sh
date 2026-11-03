#!/usr/bin/env bash
# Copia la BD de producción (misaevision) a la BD de desarrollo (misaevision_dev)
# y re-aplica la migración de historial de precios si existe.
# Uso:   scripts/dev-db-refresh.sh
# Requiere que el rol tenga CREATEDB (el usuario `misae` es superusuario).
#
# Variables opcionales: PROD_DB, DEV_DB, DB_HOST, DB_USER, PGPASSWORD, DUMP, PYTHON
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
PROD_DB="${PROD_DB:-misaevision}"
DEV_DB="${DEV_DB:-misaevision_dev}"
DB_HOST="${DB_HOST:-localhost}"
DB_USER="${DB_USER:-misae}"
export PGPASSWORD="${PGPASSWORD:-misae}"
DUMP="${DUMP:-/tmp/misaevision-${PROD_DB}.dump}"
PYTHON="${PYTHON:-$ROOT/venv/bin/python3}"
[ -x "$PYTHON" ] || PYTHON=python3

echo "→ Dump de '${PROD_DB}' en ${DUMP} ..."
pg_dump -h "$DB_HOST" -U "$DB_USER" -d "$PROD_DB" -Fc -f "$DUMP"

echo "→ Recreando '${DEV_DB}' ..."
dropdb   -h "$DB_HOST" -U "$DB_USER" --if-exists "$DEV_DB"
createdb -h "$DB_HOST" -U "$DB_USER" "$DEV_DB"

echo "→ Restaurando en '${DEV_DB}' ..."
RESTORE_LOG="/tmp/misaevision-restore.log"
set +e
pg_restore -h "$DB_HOST" -U "$DB_USER" -d "$DEV_DB" --no-owner --no-privileges "$DUMP" >"$RESTORE_LOG" 2>&1
RC=$?
set -e
if [ "$RC" -ne 0 ]; then
    # pg_dump 18 emite "SET transaction_timeout" que PostgreSQL 16 no conoce.
    # Es un aviso benigno; solo fallamos si hay OTROS errores.
    ERRS=$(grep -c 'ERROR' "$RESTORE_LOG" || true)
    KNOWN=$(grep -c 'transaction_timeout' "$RESTORE_LOG" || true)
    if [ "$ERRS" -gt "$KNOWN" ]; then
        echo "✗ pg_restore falló (rc=$RC). Ver $RESTORE_LOG"
        grep 'ERROR' "$RESTORE_LOG" | grep -v 'transaction_timeout' | head
        exit 1
    fi
    echo "  (aviso benigno transaction_timeout ignorado)"
fi

# Validación: mismo número de productos que producción
PROD_N=$(psql -h "$DB_HOST" -U "$DB_USER" -d "$PROD_DB" -tAc "SELECT COUNT(*) FROM products")
DEV_N=$(psql -h "$DB_HOST" -U "$DB_USER" -d "$DEV_DB" -tAc "SELECT COUNT(*) FROM products")
if [ "$PROD_N" != "$DEV_N" ]; then
    echo "✗ Conteo distinto: prod=$PROD_N dev=$DEV_N"
    exit 1
fi

# La copia trae el esquema de producción. Si aún no tiene `last_seen_at`,
# aplicar la migración; si ya viene migrada, no repetirla.
HAS_LS=$(psql -h "$DB_HOST" -U "$DB_USER" -d "$DEV_DB" -tAc \
  "SELECT COUNT(*) FROM information_schema.columns WHERE table_name='prices' AND column_name='last_seen_at'")
if [ "$HAS_LS" != "1" ]; then
    MIG="$ROOT/migrations/2026-11-02_price_history/migrate.py"
    if [ -f "$MIG" ]; then
        echo "→ Migrando historial de precios en '${DEV_DB}' ..."
        MISAE_DB_DSN="host=${DB_HOST} dbname=${DEV_DB} user=${DB_USER} password=${PGPASSWORD}" \
            "$PYTHON" "$MIG" --apply
    fi
else
    echo "→ '${DEV_DB}' ya tiene last_seen_at; no se re-migra"
fi

echo "✓ '${DEV_DB}' lista (copia de '${PROD_DB}', ${DEV_N} productos). Dump en ${DUMP}"
