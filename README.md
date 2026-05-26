# MisaeVision

Comparador de precios de supermercados open source. El usuario introduce una lista de la compra y la app encuentra la combinación más barata entre supermercados, considerando ofertas y promociones.

## Estado actual

**Planificación** — investigación completada. Próximo paso: construir el pipeline de datos backend (FastAPI + PostgreSQL) que consuma la API de mariodi84 para poblar nuestra propia base de datos.

## Stack previsto

- **Backend:** Python + FastAPI + PostgreSQL
- **Frontend:** PWA primero, luego Flutter si hay tracción
- **Infra:** PC local (Core Ultra 7, 32GB RAM, 5TB HDD) + Cloudflare Tunnel
- **Fuente de datos:** mariodi84 RapidAPI (seed) + scrapers propios después

## Docs

| Archivo | Propósito |
|---------|-----------|
| CONTEXT.md | Metodología de planificación con IA |
| ARCHITECTURE.md | Diseño del sistema |
| AGENTS.md | Instrucciones para agentes de IA |
| DECISIONS.md | Decisiones de ingeniería |
| HISTORY.md | Narrativa del proyecto |
| TASKS.md | Tareas y backlog |
| REFERENCE.md | Inventario de proyectos, APIs y herramientas existentes |
