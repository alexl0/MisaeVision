# ROADMAP — MisaeVision (Nov 2026)

Documento de estrategia. Recoge el estado real, los objetivos actuales, el orden de
prioridad y las opciones con pros/contras antes de tocar código. Las tareas concretas
viven en `TODO.md`; este archivo explica **por qué** y **cómo**.

---

## 0. Diagnóstico del estado real (2026-11-02)

### Infraestructura
- **Producción = este PC** (confirmado): PostgreSQL local (`:5432`), uvicorn `:8000`
  sirviendo API + frontend compilado, `cloudflared` con túnel persistente
  `5e8d0ef1-…` → `http://localhost:8000` → `misaevision.com`.
- Vite dev `:5173` también corriendo (proxy `/api` → `:8000`).
- **No hay rastro de OpenShift/Kubernetes/Helm en ninguno de los dos repos.**
  Si producción está realmente en OpenShift, hace falta documentar ese despliegue
  (no está en el código). → *Decisión pendiente D1*.
- Timer diario: `misaevision-daily.timer` (systemd `--user`) → `run_all.py`.

### Base de datos
| Métrica | Valor |
|---|---|
| Productos | 96.550 |
| Filas de precios | **3.346.999** |
| Tamaño BD | 1.088 MB (988 MB solo `prices`) |
| Filas de precio idénticas a la anterior | **3.182.020 (98 %)** |

- Índice existente: `idx_prices_unique_per_day (product_id, store_id, (captured_at::date))`
  → ya es 1 fila/día/producto/tienda, pero se inserta **aunque el precio no cambie**.

### Scrapers (últimos 14 días, logs en `logs/`)
| Scraper | Estado | Precios/día | Diagnóstico |
|---|---|---|---|
| alimerka | ✅ OK | ~7.200 | Correcto |
| mercadona | ✅ OK | ~4.400 | Correcto (~13-16 min) |
| gadisline | ✅ OK | ~12.000 | Correcto |
| masymas | ✅ OK | ~7.000 | Correcto (~27 min) |
| eroski | ⚠️ Lento | ~20-24k | 1,9 h/run; genera muchas filas |
| familia | ⚠️ | ~7.700 | Funciona pero inserta de más |
| **alcampo** | ❌ ROTO | ~150-200 | Solo procesa ~4 de 336 categorías (19.333 productos casi sin actualizar) |
| **bonpreu** | ❌ ROTO | 0 nuevos | `No __INITIAL_STATE__ found` (la web cambió su SSR) |
| **aldi** | ❌ ROTO | 0 | Fechas de oferta obsoletas (carga 2026-06) → 0 productos |
| **lidl_vision** | ❌ ROTO | 0 | `401 Unauthorized` de OpenRouter (API key inválida/caducada) |
| lidl | ⚠️ Mínimo | 5 | Solo 5 productos de portada; 999/1058 con 1 sola fila |

> Percepción del usuario ("unos funcionan y otros no") = **correcta**: alcampo, bonpreu,
> aldi y lidl_vision están caídos; eroski/familia son lentos y derrochan filas.

---

## 1. Objetivos actuales (orden de prioridad)

| # | Objetivo | Prioridad | Por qué |
|---|---|---|---|
| 1 | **Separar entornos prod/dev** | P0 | Bloquea todo lo demás: sin esto, cada cambio puede romper la web pública |
| 2 | **Historial de precios sostenible + migración + gráfica** | P1 | 988 MB y 3,3 M filas para 96k productos; insostenible |
| 3 | **Reparar scrapers caídos** | P1 | Datos obsoletos en la web (alcampo, bonpreu, aldi, lidl_vision) |
| 4 | **Listas de la compra compartidas** | P2 | Feature pedida; requiere diseño de identidad sin login |
| 5 | **Normalización / limpieza de datos** | P3 | Unidades, €/kg, multi-pack (ver TODO.md) |
| 6 | **Operación: backups, monitorización, alertas** | P3 | Evitar sorpresas y pérdida de datos |

---

## 2. P0 — Separación de entornos (prod / dev)

### Situación
Todos los conectores tienen el DSN **hardcodeado** a `dbname=misaevision`:
- Público: `main.py`, `group_tree.py`.
- Privado: los 12 scrapers, `matcher/*`, `lib/*`, `_backfill/*` (~15 ficheros).

Por eso cualquier experimento escribe en la BD de producción.

### Objetivo
Poder desarrollar y probar (back, front, migraciones, scrapers) **sin que
`misaevision.com` cambie**, y aplicar a producción solo lo validado.

### Opciones

**Opción A — Dos BD + dos puertos en el mismo PC (sin Docker)**
- Prod: BD `misaevision` + uvicorn `:8000` + cloudflared (intacto).
- Dev: BD `misaevision_dev` + uvicorn `:8001` + Vite `:5173` (proxy → `:8001`).
- DSN por variable de entorno `MISAE_DB_DSN` (con fallback al actual).
- Datos en dev: copia periódica `pg_dump prod | psql dev`.
- Scrapers: el timer diario sigue escribiendo en **prod**; los tests manuales usan
  `MISAE_DB_DSN=…dev`.
- **Pros**: mínimo cambio, rápido, sin overhead, Playwright funciona nativo.
- **Contras**: dos procesos que gestionar (scripts), copia de datos manual.

**Opción B — Docker Compose para dev (postgres + api)**
- **Pros**: aislado, reproducible, borrado limpio.
- **Contras**: Playwright/scrapers en contenedor es incómodo, sembrar BD duplicada,
  más piezas; no aporta mucho frente a A en un solo host.

**Opción C — Producción en OpenShift + dev local**
- **Pros**: prod siempre encendida, no depende del PC de casa; despliegue gestionado.
- **Contras**: hay que containerizar; la BD persistente (PVC) y los scrapers
  (egress + Playwright) son el punto difícil; coste/límites; no está en el repo.
- Solo tiene sentido si **realmente** se quiere salir del PC de casa. → D1.

### Recomendación
**Opción A** ahora mismo (rápida y sin riesgo), con el DSN por entorno preparado para
que una futura Opción C sea solo cambiar `MISAE_DB_DSN` + empaquetar.

### Pasos concretos (Opción A)
1. Añadir `MISAE_DB_DSN` con fallback en `main.py`, `group_tree.py` y todos los
   conectores del repo privado.
2. Script `scripts/dev-db-refresh.sh`: `pg_dump` prod → `createdb/psql` dev.
3. Script `scripts/dev-api.sh`: uvicorn `:8001` con `MISAE_DB_DSN=…dev --reload`.
4. `vite.config.js`: target del proxy configurable (`VITE_API_TARGET`, default `:8000`).
5. Regla de migraciones: **siempre dev primero**, backup de prod, luego aplicar.
6. Documentar en `SETUP.md` la tabla de entornos (prod vs dev).

---

## 3. P1 — Historial de precios sostenible

### Problema
- 3,3 M filas, 988 MB. **98 % son idénticas a la fila anterior.**
- Cada scraper inserta una fila por producto y día aunque el precio no cambie.

### Opciones de esquema

**Opción A — Tabla única `prices` + `last_seen_at` (recomendada)**
- Añadir `last_seen_at timestamptz`.
- Scraper: si el último precio (mismo `product_id`+`store_id`) tiene igual
  `price`/`unit_price`/`is_promotion` → solo `UPDATE last_seen_at`; si cambió → `INSERT`.
- "Precio actual" = última fila (las queries actuales `DISTINCT ON (product_id)
  ORDER BY captured_at DESC` siguen funcionando).
- **Pros**: mínimo cambio, bajo riesgo, historial = solo cambios reales.
- **Contras**: "visto por última vez" queda en columna aparte.

**Opción B — `current_prices` + `price_history` (dos tablas)**
- `current_prices` PK(product,store) con `first_seen_at`/`last_seen_at`.
- `price_history` solo cambios.
- **Pros**: "precio actual" trivial (96k filas), historial limpio.
- **Contras**: más cambios en API y en los 12 scrapers; dos tablas a sincronizar.

**Opción C — SCD2 con `valid_from`/`valid_to`**
- **Pros**: rangos temporales explícitos.
- **Contras**: updates en cada cambio, más complejo.

### Recomendación
**Opción A** para el cambio inmediato (bajo riesgo, encaja con las queries actuales).
Si en el futuro se necesita rendimiento o semántica temporal explícita, migrar a B.

### Migración (Opción A)
1. **Backup**: `pg_dump -Fc` a fichero fechado.
2. Crear `prices_new` (mismo esquema + `last_seen_at`).
3. Recorrer por `(product_id, store_id)` ordenado por `captured_at`; conservar solo
   filas cuyo `(price, old_price, unit_price, is_promotion, promotion_end)` cambie;
   `last_seen_at` = último `captured_at` del tramo idéntico.
4. Intercambiar tablas (`ALTER TABLE … RENAME`), recrear índices.
5. Verificar recuentos y que `/api/search` y `/api/products/{id}` responden igual.

### Cambio en scrapers (repo privado)
- Helper compartido `lib/price_history.py` → `record_price(conn, product, store, …)`
  que implementa "insertar solo si cambió, si no actualizar `last_seen_at`".
- Sustituir el `INSERT INTO prices` de los 12 scrapers por `record_price(...)`.

### Frontend — gráfica
- Sustituir la lista fea de `ProductDetail.svelte` por una **gráfica de escalones**
  (step chart) con puntos y tooltip.
- Sin dependencias (SVG propio) para mantener el ethos "cero runtime"; alternativa
  `chart.js` si se prefiere rapidez de desarrollo.
- Datos: filas de `prices` (solo cambios) → eje X `captured_at`, eje Y `price`
  (o `unit_price`), marca de ofertas.

---

## 4. P1 — Reparar scrapers (repo privado, sesión de pago)

> **Estudio completo de fuentes y antibots: ver [`DATA_SOURCES.md`](DATA_SOURCES.md).**

| Scraper | Acción |
|---|---|
| aldi | ✅ **arreglado** (JSON Next.js `__NEXT_DATA__`, 310 ofertas, sin Playwright) |
| alcampo | ⚠️ AWS WAF: ~4/336 categorías. Rotación + checkpoint + prioridad de ofertas |
| bonpreu | ⚠️ AWS WAF: ~3 categorías/día. Depriorizable (regional) o rotación |
| carrefour | ❌ Cloudflare Turnstile. Evaluar app móvil / API de terceros |
| dia | ❌ Akamai. Evaluar app móvil / API de terceros |
| eroski/familia | Funcionan pero lentos (1,9 h / 15 min) |
| lidl_vision | ❌ 401 OpenRouter (clave API) — último |

> Esto es trabajo de la **sesión de pago** (`MisaeVision-scrapers`).

---

## 5. P2 — Listas de la compra compartidas

Concepto: sustituir "carrito" por **"listas de la compra"** (se pueden tener varias).

- Crear lista → nombre; compartir → URL `misaevision.com/listas/<id>`.
- Abrir el link → la lista aparece en "Mis listas" (sin botón de unirse).
- Identidad: UUID anónimo por dispositivo en `localStorage`; sin login.
- Sync: polling suave (10 s) mientras la lista está abierta.
- Privacidad: quien tiene el link ve/edita (tipo "anyone with link").
- Abuso: Cloudflare Rate Limit en creación + cron de limpieza de listas vacías >30 días.
- Datos: `lists(id, name, created_at, updated_at)` + `list_items(list_id, product_id,
  quantity, added_by, added_at)` + `list_members(list_id, device_id, display_name)`.
- Requiere el entorno dev (P0) para desarrollarlo sin tocar prod.

---

## 6. P3 — Normalización / limpieza (ver TODO.md)

Pendiente de la otra línea de trabajo:
- `products.unit` canónico (`kg`, `l`, `ud.`, `docena`, `m`, `lavado`, `cápsulas`).
- €/kg real en casos sin peso en el nombre (azafrán, multi-pack, `4 x 90 ml`, etc.).
- `unit_price_source` (`web` / `calculated` / `none`) para que el front distinga.
- Per-unit siempre al final al ordenar por €/kg (ya hecho en API).

---

## 7. P3 — Operación

- **Backups automáticos** de PostgreSQL (diario, retención N días) + copia externa.
- Monitorización del `run_all.py`: aviso si un scraper falla N días seguidos
  (bonpreu/alcampo llevan fallando sin que nadie se enterara).
- Alerta de API key de OpenRouter caducada.
- `.env` para secretos (OpenRouter key, DSN) fuera del repo.

---

## 8. Decisiones tomadas (2026-11-02)

- **D1 — Producción = este PC.** Confirmado. No hay OpenShift. Descartado por ahora.
- **D2 — Datos dev = copia periódica de prod.** Scrapers diarios escriben en prod;
  tests manuales con `MISAE_DB_DSN=…dev`.
- **D3 — Historial de precios: Opción A** (tabla única `prices` + `last_seen_at`).
- **D4 — Gráfica: SVG propio** (cero dependencias), pendiente de implementar.
- **D5 — PC de casa**: se mantiene por ahora; OpenShift queda como opción futura.

## 9. Progreso

- ✅ **Migración a producción (2026-11-03)**: historial 3,41 M → 174 k filas; unidades limpias; listas en prod; Consum + Froiz poblados; `misaevision.com` con el build nuevo. Backup previo guardado.
- ✅ **P0 separación de entornos** (2026-11-02).
- ✅ **P1 historial de precios** en dev: migración 3,35 M → 173 k filas (−94,8 %), trigger change-only, gráfica. Pendiente: aplicar a prod.
- ✅ **Aldi arreglado**: JSON de Next.js, 310 ofertas, sin Playwright.
- ✅ **Alcampo: scheduler WAF** con checkpoint, backoff y prioridad de ofertas. ~9,5 peticiones/h; ciclo ~1,5 días; ofertas a diario. `run_all.py` adaptado (un solo timer).
- ✅ **Auditoría de datos** (dev): 122 MB, 0 duplicados de clave completa, unidades canónicas. Pendiente: coherencia `unit_price` sin unidad (corregida en dev; trigger guard).
- ✅ **Consum añadido**: API REST limpia (9.325 productos, 978 ofertas, €/kg-€/l-€/ud. web) en ~2,6 min, sin WAF. Scraper `consum/scraper.py` + `run_all.py`.
- ✅ **Froiz añadido**: API EmpathyX (6.387 productos, 587 ofertas, €/kg-€/l-€/ud. calculados con packs) en ~80 s. Scraper `froiz/scraper.py` + `run_all.py`.
- ⏸️ **Paginación Alcampo**: aparcada (API interna tras WAF; 50/categoría por ahora).
- ⏳ **Bonpreu**: adaptar scheduler cuando Alcampo lleve ~1 semana estable.
- 📝 **Listas compartidas**: diseño acordado (token de capacidad, polling, 90 días). **MVP implementado y probado E2E** (crear, compartir, unirse, editar, sincronizar). Pendiente: varias listas, SSE, rate limit.
- 🔎 **Nuevas cadenas**: probar Consum/SPAR/Froiz (spike de viabilidad).
- ⏭️ Siguiente: implementar listas compartidas + corregir `unit_price` sin unidad.
