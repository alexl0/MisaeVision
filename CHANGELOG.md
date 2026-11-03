# Changelog

## v0.1.0 — 2026-11-03

Primera versión estable desplegada en `misaevision.com`.

### Datos
- **11 cadenas**, ~112.000 productos y ~190.000 precios (solo cambios).
- Historial de precios: **3,41 M → 174 k filas** (−94,9 %); `last_seen_at` +
  trigger `prices_change_only` (sin filas duplicadas).
- Unidades canónicas y `unit_price` solo cuando hay unidad conocida.
- Nuevas cadenas: **Consum** (9.325) y **Froiz** (6.387) vía API limpia.
- Parser de precio unitario corregido (€/ml, €/g, espacios, miles) y comprobación
  de coherencia en Alimerka.
- Scrapers con pausas + jitter (`PoliteSession`); scheduler WAF para Alcampo.

### App
- Gráfica de historial de precios (step chart) en la ficha de producto.
- Listas de la compra compartidas por enlace `/l/<token>` (sin cuentas), polling
  cada 10 s y límite de creación.
- Filtros por supermercado/categoría/marca, agrupaciones y estadísticas (cacheadas).
- Entornos separados prod/dev (`MISAE_DB_DSN`, `:8000` / `:8001`).

### Infra
- Producción: PostgreSQL + FastAPI + Cloudflare Tunnel en el PC local.
- Backup de BD previo a la migración y guía de rollback.
