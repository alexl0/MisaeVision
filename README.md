# MisaeVision

Comparador de precios de supermercados **open source**. Busca un producto o arma
la lista de la compra y la app te dice dónde está más barato y cuál es la mejor
combinación entre supermercados.

**En producción**: [misaevision.com](https://misaevision.com) · 16 cadenas ·
~165.000 productos · sin cuentas, sin anuncios, sin apps de tiendas.

## Qué hace

- **Buscar y comparar**: búsqueda por nombre, marca o supermercado, filtros y
  orden por €/kg · €/l · €/ud. (los productos no alimentarios van al final y se
  les oculta el €/kg, que no tiene sentido).
- **Ficha de producto**: precio vigente, oferta con fechas, historial en
  gráfica, **precio habitual y mínimo de los últimos 90 días** con aviso de
  “buen momento” cuando está por debajo de la mediana.
- **Ofertas reales**: descuento calculado contra el precio anterior **y** contra
  la mediana de 90 días. Si el precio anterior está inflado (>1,2× la mediana)
  no cuenta. Mínimo 8 % / 0,20 €, máximo 85 %.
- **La compra del mes**: dos cestas comparadas en las 16 cadenas — una familiar
  de 42 productos (mes, familia de 4) y una básica de 17 (semana, 1 persona).
  Se normaliza por kg/l/ud, se descartan productos derivados y precios
  implausibles, y solo puede ganar quien cubre ≥90 % de la cesta.
- **Mi compra**: lista con total por supermercado, **optimizador** (“buscar más
  barato”) y **listas compartidas por enlace** para editar entre varios sin
  crear cuentas.
- **Seguimiento**: guardas productos y ves si han subido o bajado desde que los
  añadiste.
- **Búsquedas recientes** en el navegador (localStorage), sin servidor.

## Stack

| Componente | Elección | Razón |
|---|---|---|
| Backend | Python + FastAPI | Async, Swagger automático (`/api/docs`). |
| Base de datos | PostgreSQL + `pg_trgm` | Concurrente, estándar, búsqueda por trigramas. |
| Frontend | Svelte 5 + Vite | MIT, compila a JS vanilla sin runtime. |
| Infra | PC local + Cloudflare Tunnel | 32 GB RAM, sin VPS, sin Docker. |
| Datos | Scrapers propios (repo privado) | APIs públicas, SSR y folletos con visión. |
| IA | LLM como juez (matcher) | Solo verifica equivalencias; los precios siempre salen de SQL. |

## Cadenas (diciembre 2026)

| Cadena | Productos | Método |
|---|---:|---|
| Alcampo | 28.468 | SSR `__INITIAL_STATE__` + scheduler WAF |
| Eroski | 28.315 | Apache Tapestry SSR (checkpoint, tope 3 h) |
| Gadisline | 13.370 | Next.js + API de catálogo |
| Hiperdino | 9.894 | Magento GraphQL |
| Consum | 9.864 | API REST |
| BM Supermercados | 9.428 | API JSON |
| Bon Preu / Esclat | 9.249 | Next.js + scheduler WAF |
| Familia Online | 9.190 | Apache Tapestry SSR |
| Alimerka | 8.684 | Demandware (auto-login) |
| Masymas | 8.003 | SSR |
| Ahorramas | 7.338 | Demandware SSR |
| Froiz | 6.596 | EmpathyX |
| SPAR Gran Canaria | 5.690 | GraphQL |
| Lidl | 5.349 | SSR + folletos con visión (flyer-only) |
| Mercadona | 5.141 | API pública (Algolia) |
| Aldi | 1.247 | JSON de ofertas |
| **Total** | **165.826** | |

Los precios son los de la tienda online / almacén por defecto de cada cadena:
pueden variar según provincia o centro (se indica en la propia web).

## Datos: cómo se mantienen

- **Run diaria** de las 16 cadenas (00:20) con topes de tiempo por scraper para
  que nunca bloquee la noche; los scrapers con WAF tienen checkpoint.
- **Historial change-only**: un trigger solo inserta una fila en `prices` si
  cambia el precio; si no, actualiza `last_seen_at`.
- **Invariantes en la BD**: `price > 0`, `unit_price > 0`, `unit_price` solo
  con unidad canónica (kg, l, ud., docena, m, lavado, cápsulas).
- **Calidad diaria**: `scripts/quality_report.py` deja un informe en
  `logs/quality/` (productos, precios, frescura, ofertas, descatalogados).
- **Ofertas, cestas y descatalogados**: vista materializada `product_offers`,
  productos sin ver en 120 días ocultos, ofertas y cestas solo con precios de
  los últimos 45 días.
- **Matcher semanal** de productos equivalentes (cobertura ~55 %, 99 %
  multi-cadena) con limpieza determinista de grupos.
- **Backups diarios** de PostgreSQL con retención.

## Arranque rápido

En el equipo de producción la app corre como **servicios de usuario de systemd**
(arrancan al encender el PC, sin iniciar sesión, gracias a `linger`):

```bash
# Instalar y arrancar API + túnel (idempotente)
./scripts/install-services.sh
systemctl --user status misaevision-api.service cloudflared.service

# Logs del túnel
journalctl --user -u cloudflared -f
```

Manual (para depurar):

```bash
# Backend
source venv/bin/activate && uvicorn main:app --host 0.0.0.0 --port 8000 --workers 2

# Túnel con nombre (el que sirve misaevision.com)
cloudflared --protocol http2 tunnel --config ~/.cloudflared/config.yml run

# Frontend (desarrollo, hot reload)
cd frontend && npm run dev

# Build frontend (producción)
cd frontend && npm run build
```

> **Ojo**: `cloudflared tunnel --url http://localhost:8000` crea un *quick
> tunnel* con una URL aleatoria de `trycloudflare.com`; **no** sirve
> `misaevision.com` y da error 1033. Para producción usa el túnel con nombre
> (`--config ~/.cloudflared/config.yml`) o el servicio `cloudflared.service`.

### Si `misaevision.com` da error 1033

```bash
cloudflared tunnel list          # la columna CONNECTIONS no debe estar vacía
systemctl --user restart cloudflared.service
curl -s -o /dev/null -w "%{http_code}\n" https://misaevision.com/api/health
```

### Entorno de desarrollo

```bash
scripts/dev-db-refresh.sh   # copia prod → misaevision_dev
scripts/dev-api.sh          # API en :8001 contra la BD dev
scripts/dev-frontend.sh     # Vite en :5173 → proxy a :8001
```

> `MisaeVision-dev/` **no es otro repositorio**: es un *worktree* de este mismo
> repo (`git worktree list`). El repo privado de scrapers
> (`MisaeVision-scrapers/`) tiene su propio README corto que apunta aquí.

## Documentación

| Archivo | Propósito |
|---|---|
| [SETUP.md](SETUP.md) | Instalación completa y **reinstalación en otro PC** (§10) |
| [ARCHITECTURE.md](ARCHITECTURE.md) | Diseño del sistema y modelo de datos |
| [DECISIONS.md](DECISIONS.md) | Decisiones de ingeniería y por qué |
| [TASKS.md](TASKS.md) | Backlog y deuda técnica |
| [HISTORY.md](HISTORY.md) | Narrativa del proyecto |
| [REFERENCE.md](REFERENCE.md) | Proyectos y APIs relacionados |
| [REQUESTS.md](REQUESTS.md) | Coordinación con la sesión de scrapers |

## Licencia

[MIT](LICENSE). Proyecto comunitario y sin ánimo de lucro. El código de la app
es abierto; los scrapers viven en un repositorio privado para no facilitar que
las cadenas los bloqueen.
