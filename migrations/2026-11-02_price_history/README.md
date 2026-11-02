# Migración 2026-11-02 — Historial de precios sostenible

**One-time.** Colapsa el historial de precios y añade `last_seen_at`.
Después de ejecutarla, los scrapers deben usar `record_price()` (repo privado)
para insertar solo cuando el precio cambie.

## Qué hace

Antes: una fila por producto+tienda+cada día scrapeado (aunque el precio no cambie).
Después: una fila por **cambio real**.

- `captured_at` = primera vez que se observó ese precio.
- `last_seen_at` = última vez que se volvió a observar igual.
- Se conservan `id`, `created_at` y el resto de columnas de la primera fila del tramo.

## Requisitos

- `pg_dump` de la base de datos (obligatorio antes de `--apply` en producción):

```bash
pg_dump -h localhost -U misae -d misaevision -Fc -f misaevision_$(date +%Y%m%d).dump
```

## Uso

```bash
# 1) Probar en dev (dry-run: construye y verifica, luego hace rollback)
MISAE_DB_DSN="host=localhost dbname=misaevision_dev user=misae password=misae" \
  python3 migrations/2026-11-02_price_history/migrate.py

# 2) Aplicar en dev
MISAE_DB_DSN="host=localhost dbname=misaevision_dev user=misae password=misae" \
  python3 migrations/2026-11-02_price_history/migrate.py --apply

# 3) Aplicar en producción (cuando dev esté validado)
MISAE_DB_DSN="host=localhost dbname=misaevision user=misae password=misae" \
  python3 migrations/2026-11-02_price_history/migrate.py --apply
```

## Verificaciones que hace el script

- Compara el **precio actual** (última fila) de cada producto+tienda antes/después.
  Si hay cualquier diferencia, aborta y hace rollback.
- Imprime cuántas filas se eliminan y el % de reducción.

## Rollback

Restaurar el dump:

```bash
dropdb -h localhost -U misae misaevision
createdb -h localhost -U misae misaevision
pg_restore -h localhost -U misae -d misaevision --no-owner misaevision_YYYYMMDD.dump
```

## Cómo se mantiene a partir de ahora

- Trigger `trg_prices_change_only` en `prices` (`BEFORE INSERT`):
  - Si la fila es idéntica a la última del mismo producto+tienda → actualiza
    `last_seen_at` y **descarta el INSERT**.
  - Si cambia → inserta con `last_seen_at = captured_at`.
- El índice único por día (`idx_prices_unique_per_day`) se elimina: puede haber
  más de un cambio el mismo día.
- Los scrapers **no necesitan lógica nueva**: el trigger garantiza el invariante.
  Solo se sustituyó `ON CONFLICT (…, (captured_at::date))` por `ON CONFLICT DO NOTHING`
  en 4 scrapers (alimerka, mercadona, eroski, gadisline) para no depender del
  índice eliminado.
- Verificado con Lidl: 1ª ejecución inserta 5 precios; 2ª ejecución inserta **0**.

