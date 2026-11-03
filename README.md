# MisaeVision

Comparador de precios de supermercados open source. El usuario busca productos y arma una lista de la compra; la app encuentra la combinación más barata entre supermercados.

## Estado actual (Noviembre 2026)

**Funcional y en producción** (`misaevision.com`): **141.357 productos de 16 cadenas**.
Incluye búsqueda con filtros, ficha con precio vigente e historial, ofertas con
vigencia, cesta optimizada entre supermercados, listas compartidas por enlace
(sin cuentas) y agrupación de productos equivalentes con verificación por LLM.
Scrapers diarios, backups automáticos y matcher semanal programados.

## Stack

| Componente | Elección | Razón |
|------------|----------|-------|
| Backend | Python + FastAPI | Conocimiento del usuario. Scrapers en Python. Async. Swagger automático. |
| Base de datos | PostgreSQL | Concurrente, estándar, probado. |
| Frontend | Svelte 5 + Vite | MIT. Compila a JS vanilla (sin runtime). Sin vendor lock. |
| Infra | PC local + Cloudflare Tunnel | Core Ultra 7 + 32GB RAM. Túnel gratuito (Apache 2.0). Sin VPS. |
| Fuente de datos | Scrapers propios | APIs públicas (Mercadona, Consum, Froiz, SPAR, BM, Hiperdino), SSR (Alcampo, Eroski, Familia, Bonpreu, Ahorramas) y folletos (Lidl). |

## DB actual (Nov 2026)

| Cadena | Productos | Método |
|---|---:|---|
| Eroski | 27.236 | Apache Tapestry SSR |
| Alcampo | 19.358 | SSR `__INITIAL_STATE__` + scheduler WAF |
| Gadisline | 13.121 | Next.js + API de catálogo |
| Hiperdino | 9.414 | Magento GraphQL |
| Consum | 9.325 | API REST |
| Familia | 8.816 | Apache Tapestry SSR |
| Alimerka | 8.295 | Demandware (auto-login) |
| BM Supermercados | 8.117 | API JSON |
| Masymas | 7.750 | SSR |
| Froiz | 6.387 | EmpathyX |
| Bon Preu | 6.053 | Next.js + scheduler WAF |
| Ahorramas | 6.041 | Demandware SSR |
| SPAR Gran Canaria | 5.157 | GraphQL |
| Mercadona | 4.912 | API pública (Algolia) |
| Lidl | 1.065 | SSR + folletos con visión |
| Aldi | 310 | JSON de ofertas |
| **Total** | **141.357** | |

## Arranque rápido

```bash
# Backend
source venv/bin/activate && uvicorn main:app --host 0.0.0.0 --port 8000 --workers 2

# Frontend (desarrollo, hot reload)
cd frontend && npm run dev

# Build frontend (producción)
cd frontend && npm run build

# Túnel público
cloudflared tunnel --url http://localhost:8000
```

### Entorno de desarrollo (sin tocar producción)

```bash
scripts/dev-db-refresh.sh   # copia prod → misaevision_dev
scripts/dev-api.sh          # API en :8001 contra la BD dev
scripts/dev-frontend.sh     # Vite en :5173 → proxy a :8001
```

Ver `SETUP.md` §2b para la tabla completa de entornos.

## Docs

| Archivo | Propósito |
|---------|-----------|
| ARCHITECTURE.md | Diseño del sistema |
| AGENTS.md | Instrucciones para agentes de IA |
| DECISIONS.md | Decisiones de ingeniería |
| HISTORY.md | Narrativa del proyecto |
| TASKS.md | Tareas y backlog |
| SETUP.md | Guía de instalación completa |
| REFERENCE.md | Proyectos relacionados |