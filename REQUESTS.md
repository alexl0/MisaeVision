# Requests — coordination between paid (scrapers) and free (public) sessions

## Pendientes
- [x] **Frontend: filtrar precios expirados en search** — Cuando un producto tiene `promotion_end` en `prices`, la API de search debería ignorar precios caducados. Actualmente devuelve el último precio insertado aunque la oferta haya expirado. La columna `promotion_start`/`promotion_end` ya existe en `prices`, solo hay que usarla en la query de `main.py:search()`. Consultar con `WHERE (pr.promotion_end IS NULL OR pr.promotion_end >= CURRENT_DATE)`. — @paid 2026-07-07 → **hecho 2026-11-04** (`CURRENT_PRICE_ORDER` en search, detalle, cart, matchings y listas).
- [x] **Frontend: mostrar fechas de oferta en UI** — Si un producto tiene `promotion_start`/`promotion_end`, mostrarlo en ProductDetail y ProductRow como "Oferta del X al Y" / "Oferta hasta el X". — @free 2026-07-07 → **hecho 2026-11-04** (precio vigente arriba en la ficha + aviso visible en filas; las caducadas ya no se marcan).
- [ ] **Banner image optimization** — Reducir resolución del banner de inicio y subir a CDN externo (Cloudflare Images, Imgur, etc.) — @user 2026-07-07

## Hecho
- ✅ (nada aún)