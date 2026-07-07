# Requests — coordination between paid (scrapers) and free (public) sessions

## Pendientes
- [ ] **Frontend: filtrar precios expirados en search** — Cuando un producto tiene `promotion_end` en `prices`, la API de search debería ignorar precios caducados. Actualmente devuelve el último precio insertado aunque la oferta haya expirado. La columna `promotion_start`/`promotion_end` ya existe en `prices`, solo hay que usarla en la query de `main.py:search()`. Consultar con `WHERE (pr.promotion_end IS NULL OR pr.promotion_end >= CURRENT_DATE)`. — @paid 2026-07-07
- [ ] **Frontend: mostrar fechas de oferta en UI** — Si un producto tiene `promotion_start`/`promotion_end`, mostrarlo en ProductDetail y ProductRow como "Oferta válida del X al Y". — @free 2026-07-07
- [ ] **Banner image optimization** — Reducir resolución del banner de inicio y subir a CDN externo (Cloudflare Images, Imgur, etc.) — @user 2026-07-07

## Hecho
- ✅ (nada aún)