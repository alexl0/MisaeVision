# MisaeVision

Comparador de precios de supermercados open source. El usuario busca productos y arma una lista de la compra; la app encuentra la combinación más barata entre supermercados.

## Estado actual (Junio 2026)

**En desarrollo.** Backend funcional con 23.233 productos de 4 supermercados. Frontend Svelte 5 recién creado (búsqueda, detalle, cesta). Próximo paso: optimizador de cesta + matching semántico entre supermercados.

## Stack

| Componente | Elección | Razón |
|------------|----------|-------|
| Backend | Python + FastAPI | Conocimiento del usuario. Scrapers en Python. Async. Swagger automático. |
| Base de datos | PostgreSQL | Concurrente, estándar, probado. |
| Frontend | Svelte 5 + Vite | MIT. Compila a JS vanilla (sin runtime). Sin vendor lock. |
| Infra | PC local + Cloudflare Tunnel | Core Ultra 7 + 32GB RAM. Túnel gratuito (Apache 2.0). Sin VPS. |
| Fuente de datos | Scrapers propios | Mercadona API libre, Alimerka Demandware, Alcampo SSR, Lidl + folletos. |

## DB actual

| Supermercado | Productos | Método |
|-------------|-----------|--------|
| Alcampo | 10.859 | SSR (`__INITIAL_STATE__`) |
| Alimerka | 7.349 | Demandware (auto-login) |
| Mercadona | 4.323 | API pública (Algolia) |
| Lidl | 702 | Homepage SSR + visión Qwen VL en folletos |
| **Total** | **23.233** | |

## Arranque rápido

```bash
# Backend
source venv/bin/activate && uvicorn main:app --host 0.0.0.0 --port 8000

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