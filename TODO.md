# TODO

Priorities: **P1** (bloqueante/usabilidad crítica), **P2** (importante), **P3** (mejora), **P4** (futuro/explorar)

> **Plan estratégico y diagnóstico completo: ver [`ROADMAP.md`](ROADMAP.md).**
> Este TODO recoge tareas; el ROADMAP explica el porqué, las opciones y el orden.

## OBJETIVOS ACTUALES (Nov 2026) — orden de trabajo

### Revisión de la app (2026-11-03)
- [x] `/api/stats` cacheado (4,0 s → 0,08 s).
- [x] Etiqueta de orden €/kg → €/kg·l.
- [x] Parser de €/unidad corregido (€/ml, €/g, espacios, miles) + sanity Alimerka.
- [ ] Alcampo/Bonpreu/Lidl: muchos productos con `last_seen_at` > 30 días (WAF/portada). Esperado; mejorar cobertura.
- [ ] Alimerka: ~817 productos con `last_seen_at` > 30 días (categorías no re-scrapeadas).
- [x] Matchings: 54.837/123.826 (44 %) con grupos **precisos** (88 %); run semanal programada.
- [ ] Banner de inicio grande; reducir resolución/peso.
- [x] Stats: precalentado al arrancar y JSON cacheado (85 ms → 2 ms en caché).
- [ ] Extremos de €/kg en formatos pequeños (especias 11-18 g) son legítimos; no tocar.
- [x] Enlace compartido `/l/<token>`: `base: '/'` en Vite (rutas absolutas); arreglado el error MIME. Desplegado y probado en prod.
- [x] Parser de unidades compartido: `resolve_unit_price()` en `lib/unit_price.py` (web vs nombre); Alimerka lo usa.
- [x] **Varias listas por usuario** (“Mis listas”): crear/abrir/renombrar/eliminar, copiar enlace, lista activa visible en la cesta. E2E en dev y prod.
- [x] **SPAR Gran Canaria**: scraper GraphQL (TisaOne), 5.157 productos, 93 % con unidad, 0 errores (~86 s). En prod.
- [x] **Ofertas caducadas**: `CURRENT_PRICE_ORDER` en la API; no se usa como precio actual una fila con `promotion_end` vencido si hay otra válida.
- [x] **Unidades desde el nombre**: `_backfill/units_from_name.py` (483 productos con unidad y €/kg·l·ud. en prod); guardas contra “peso recomendado 15 kg”.
- [x] **Matcher v2**: 54.835 productos / 18.929 grupos, **88,3 % precisión** (v1: 35 %), 99,6 % multi-cadena. Swap hecho; v1 en `product_matchings_backup`.
- [ ] Matcher: subir cobertura (46,6 %) con una 2ª pasada (Jaccard más bajo o candidatos por categoría) y programar una run periódica (p. ej. semanal).
- [x] **Ahorramas** (Demandware, Madrid): 6.041 productos en ~7 min, 92 % con unidad, 100 % con imagen; en `run_all.py`. Parser: packs, miles, €/KILO y conflicto cápsulas.
- [x] **BM Supermercados** (Uvesco): API JSON, 8.117 productos en ~6,5 min, 99 % con unidad, 909 ofertas con fechas; en `run_all.py`.
- [x] **Hiperdino** (Magento GraphQL, Canarias): 9.414 productos, 95 % con unidad, árbol BFS 460 hojas, ~14 min; en `run_all.py`.
- [x] **Operación diaria**: `EnvironmentFile` con las claves en el servicio systemd (Lidl Vision daba 401); Alcampo y Aldi ya usan el código nuevo; **Bonpreu** pasa al scheduler WAF (AWS challenge 202).
- [x] **Backups automáticos**: `scripts/backup-db.sh` + `misaevision-backup.timer` (03:30, retención 14 dumps/30 días, verificado: dump de 29 MB).
- [x] **Auditoría de `unit_price`** (parcial): caso «Espuma de afeitar 300 ml» (0,45 vs 4,50) resuelto: era un valor de junio del parser antiguo. Corregidos packs (`4x100 g`), miles (`1.200 g`) y conflicto cápsulas/lavados. Tras el re-scrape nocturno los avisos bajan de **7.089 a 3.187**; quedan packs ambiguos (`pack 6 ud` con tamaño en el nombre) y no se aplican a ciegas. `--apply` solo para revisión manual.
- [x] **Rendimiento**: search 12→153-282 rps (trigram + lateral), stats 7→266 rps (JSON cacheado), pool de conexiones y 2 workers de uvicorn.
- [x] **Revisión de unidades (2026-11-07)**: BM €/100 ml, SPAR €/ud absurdo, decimal/miles (1.100kg→1,1), packs con palabras (6 sobres 16g→96g), unidad con texto detrás (7,3 KILOS APROX.), Mercadona “Granel” (langostino 1.084→10,95 €/kg), `unit_price=0` (invariante en trigger + 198 filas limpiadas), €/ud rellenado en packs de unidades. 10 tests de parser.
- [x] **Optimizador de cesta en la UI**: botón “Buscar más barato”, ahorro total y alternativa por producto; signo del ahorro corregido. Probado (Aros de cebolla 3,19→1,99 Lidl).
- [x] **Matcher**: limpiados 625 miembros sin relación (0,8 %) y limpieza añadida a la run semanal.
- [x] **Navegación simple**: Mi compra (lista activa), Mis listas (gestor), Seguimiento, Compra del mes y Más; se elimina el lío cesta/listas.
- [x] **La compra del mes**: cesta estándar de 20 productos, normalizada por €/kg·l·ud, ranking entre 14 cadenas con desglose.
- [x] **Ofertas** con descuento real (historial 90d), página, teaser, filtros y no-comida al final; **seguimiento** local y **búsquedas recientes**.
- [x] **Calidad diaria**: informe en `logs/quality/` (sin alertas); invariantes `price > 0` y `unit_price` sin unidad.
- [ ] Precios por provincia: hoy se usa la tienda online/almacén por defecto; valorar multi-localización.
- [x] **Revisión 2026-12-07**: ofertas diversas, buscador en portada, formato español (coma decimal), fecha de comprobación del precio, comida de mascotas excluida, €/kg de productos al peso, y cesta del mes sin derivados ni outliers.
- [x] **Cesta v2**: compra familiar de 42 productos con cantidades reales y cesta básica semanal de 17; matching con plurales y límites de palabra.
- [x] **Multiusuario probado**: dos navegadores, sincronización a 10 s, enlace caducado avisado.
- [x] **Unidades pegadas al número** (`350gr`, `6 X 25GRS`, `1 lt`) y productos al peso.
- [x] **Operación**: servicios systemd (API + túnel), linger, instalador; arreglado el 1033 (quick tunnel → túnel con nombre).
- [x] **Runs acotadas**: Eroski 3 h con checkpoint, Familia 80 min, visión 1,5 h; Hiperdino parcial.
- [x] **Descatalogados**: ocultos del buscador a los 120 días; ofertas/cesta usan precios ≤45 días.
- [x] **Matcher**: gpt-5.6-luna, incremental 4× más rápido y tope de 1.200 llamadas.
- [x] **Ficha**: precio habitual, mínimo 90 d y aviso de buen momento.
- [x] **Portada** simplificada y ganador del mes dinámico.
- [ ] Datos: ruido no-food en €/kg (móviles, maquillaje); ~2.159 avisos de auditoría (casi todos packs ambiguos o valores web erróneos); productos descatalogados con precio congelado.
- [x] **Ofertas en la UI**: precio vigente y vigencia en la ficha; aviso en las filas; las caducadas ya no se marcan (usa `is_promotion` del API).

| # | Objetivo | Prioridad | Estado |
|---|---|---|---|
| 1 | **Separar entornos prod/dev** (BD + puertos + DSN env) | P0 | hecho |
| 2 | **Historial de precios sostenible** (insertar solo al cambiar) + migración + gráfica | P1 | hecho |
| 3 | **Reparar scrapers caídos** (alcampo, bonpreu, aldi, lidl_vision) | P1 | hecho (Alcampo/Aldi nuevos, Lidl vision con claves, Bonpreu WAF) |
| 4 | **Listas de la compra compartidas** (sustituir "carrito") | P2 | hecho (varias listas incluidas) |
| 5 | Normalización / limpieza de datos | P3 | parcial |
| 6 | Operación: backups, monitorización, alertas | P3 | backups hecho; falta alertas |

### Diagnóstico rápido (2026-11-02)
- BD: 96.550 productos, **3.346.999 precios** (988 MB). **98 % de filas idénticas a la anterior.**
- Scrapers OK: alimerka, mercadona, gadisline, masymas. Lentos: eroski, familia.
- Scrapers ROTOS: **alcampo** (~150/19.333 uds/día), **bonpreu** (SSR desaparecido),
  **aldi** (0 productos, fechas viejas), **lidl_vision** (401 OpenRouter).
- Producción = este PC + cloudflared (confirmar OpenShift → decisión D1 del ROADMAP).

### Tareas P0 — Separar entornos
- [x] `MISAE_DB_DSN` con fallback en `main.py`, `group_tree.py` y conectores del repo privado (17 ficheros).
- [x] Crear BD `misaevision_dev` + script `scripts/dev-db-refresh.sh` (dump prod → dev).
- [x] Script `scripts/dev-api.sh` (uvicorn `:8001 --reload` contra dev).
- [x] `vite.config.js`: proxy configurable (`VITE_API_TARGET`, default `:8000`).
- [x] Documentar tabla de entornos en `SETUP.md` (§2b) y `README.md`.
- [x] Verificado: prod `:8000` intacto; dev `:8001` sirve datos de `misaevision_dev`.

### Tareas P1 — Historial de precios
- [ ] Decidir esquema (ROADMAP D3): Opción A `last_seen_at` (recomendada).
- [ ] Backup `pg_dump` antes de migrar.
- [ ] Migración: colapsar tramos idénticos consecutivos + `last_seen_at`.
- [ ] Helper `lib/price_history.py::record_price()` en repo privado.
- [ ] Sustituir INSERTs en los 12 scrapers.
- [ ] Gráfica (step chart) en `ProductDetail.svelte`.

### Tareas P1 — Scrapers caídos (repo privado)
- [x] **aldi**: reescrito con el JSON de Next.js (`__NEXT_DATA__`); 310 ofertas, sin Playwright.
- [x] **alcampo**: scheduler WAF (`lib/waf.py` + checkpoint + backoff + prioridad de ofertas). ~9,5 peticiones/h; ciclo ~1,5 días. Corriendo en dev.
- [x] **run_all.py**: soporte de scrapers WAF (`waf: true`, `--waf-runtime`, `--waf-max-requests`); un solo timer.
- [ ] alcampo: paginación (50/categoría por ahora; API interna tras WAF). **Aparcado**.
- [ ] bonpreu: adaptar el scheduler cuando Alcampo lleve ~1 semana estable (misma plataforma/WAF).
- [ ] lidl_vision: `OPENROUTER_API_KEY` 401 (usuario; no urgente).
- [ ] eroski/familia: revisar duplicación de filas y duración.
- [x] **consum**: API REST (`/api/rest/V1.0/catalog/product`) con cookies de Incapsula; 9.325 productos, 978 ofertas, €/kg-€/l-€/ud. web, ~2,6 min. Añadido a `run_all.py`.
- [x] **froiz**: API EmpathyX (`api.empathy.co/search/v1/query/froiz/search`); 6.387 productos, 587 ofertas, €/kg-€/l-€/ud. calculados (packs incluidos), ~80 s. Añadido a `run_all.py`.
- [ ] nuevas cadenas: probe de SPAR (Froiz y Consum ya hechos).
- [ ] Carrefour/DIA: spike de app móvil (requiere al usuario + emulador). Más adelante.

### Tareas P1 — Auditoría de datos (hecha 2026-11-03)
- [x] Auditoría dev: 122 MB, 176k precios, 0 duplicados de clave completa, unidades canónicas.
- [x] **Corregir `unit_price` sin unidad (dev)**: causa en el INSERT de Alcampo (`price` como `unit_price`); limpieza `_backfill/unit_price_cleanup.py` (516 derivados, 12.301 anulados); trigger guard (sin unidad → unit_price NULL); frontend no muestra €/kg sin unidad. Re-audit: 0 filas.
- [ ] Aplicar la limpieza y el trigger guard a **producción** cuando se migre (el trigger ya está en `schema.sql`/migración).
- [ ] Filtrar ruido no-food que genera €/kg absurdos (iPhone 89.800 €/kg, maquillaje 24.142 €/kg).
- [ ] Mejorar `parse_unit_label`/`parse_quantity` para pesos en medio del nombre ("1 Bloque 500G Colores...") — hoy solo detecta la unidad al final.
- [ ] Futuro: índice `pg_trgm` + GIN para búsqueda de productos.

### Tareas P2 — Listas compartidas
- [x] Diseño acordado (ver DECISIONS 2026-11-03): token de capacidad 128 bits (hash en BD), sin cuentas, polling 10 s, 90 días reiniciables, sin contraseña, IndexedDB local.
- [x] Tablas `lists` + `list_items` (quantity, checked, added_by).
- [x] Endpoints: crear lista, obtener por token, upsert/borrar ítem.
- [x] UI: botón “Compartir lista”, enlace `/l/<token>`, polling 10 s, nombre de dispositivo, “Añadido por”.
- [x] Probado E2E con dos contextos de navegador (crear, unirse, editar, sincronizar).
- [x] Rate limit de creación: 10 listas/hora/IP (en memoria; `cf-connecting-ip`). 11ª → 429.
- [x] Modo “educado” en scrapers `requests`: `PoliteSession` (jitter + Retry-After) en mercadona, alimerka, eroski/familia, lidl, bonpreu, consum y froiz. Playwright (gadisline, masymas) ya navega como navegador.
- [ ] Varias listas por usuario (“Mis listas”).
- [ ] SSE (futuro), cron de expiración (limpieza oportunista ya en create).
- [ ] QR (baja prioridad), PWA/offline.

---

## Backlog detallado (heredado)

## IA gratis

## P2 — Funcionalidad

### [P2] Orden de resultados
Debería ir primero cualquier precio €/kg o €/l antes que €/ud, aunque sea menor el de €/ud. Busco café, y eso no funciona así ahora.

### [P2] Formato inconsistente de precios
- **Fix**: `normalizeUnit()` mapea sinónimos comunes (cápsulas→ud, kilo→kg, litro→l, ml→l, g→kg, etc.) para que el display sea consistente.
- **Archivo**: `frontend/src/lib/utils.js`
- **Limitación**: solo arregla sinónimos léxicos. Scrapers que guardan unidades internas (`fop.price.per.kg`, `dc`, `200 g`) necesitan arreglo en los propios scrapers.

### [P4] Refinar grupos del matcher
- **Grupos por marca vs categoría**: ej. "Campurrianas" y "Mini Campurrianas" son marcas, no categorías. Los grupos deberían ser sobre "lo que realmente es el producto" (galletas, aceite, etc.), no la marca.
- **Categorías duplicadas**: "Lima uñas" / "Limas uñas" (singular/plural), "Hamburguesa vegetal" / "Hamburguesa vegana". Unificar.
- **Jerarquías inconsistente**: "Harina de trigo" y "Harina" deberían estar relacionados.
- **Aceite de girasol alto oleico**: ¿merece grupo propio o va en "Aceite de girasol"?
- **Evaluar fase 3**: después de que termine fase 2, ver qué % de productos quedan sin asignar y decidir si usar trigramas de PostgreSQL (`pg_trgm`) o una pasada extra de LLM.
- **Problema concreto**: "Carne picada mixta", "Carne picada de pollo", "Carne picada", "Carne picada de pavo" son grupos distintos. Productos como "EL POZO Bandeja con preparado de carne picada mixta..." de Alcampo no tiene grupo asignado. Y "Bandeja de preparado de carne picada mixta ROLER" debería tener "Carne picada mixta" pero tiene "Carne picada".
- **Propuesta para fase 3**: pasar batches ordenados alfabéticamente (en lugar de por categoría) para que el LLM pueda unificar variantes cercanas. Quizá en este caso esté bien que haya "Carne picada de ternera", "Carne picada mixta", etc. Pero si se puede meter en una de esas algún producto, no meterlo en "Carne picada" asecas. dejarlo para cosas que no se sepa mejor no?

### [P4] Sistema de tags para búsqueda semántica
Valorar si merece la pena tener una tabla `product_tags` generada por LLM. Ej.: "POLLO 100% BURGER MEAT 280 G." no contiene la palabra "hamburguesa" pero un tag "hamburguesa" haría que apareciera al buscar eso.
- Pros: mejora búsqueda, recomendaciones para productos sin matching.
- Contras: coste LLM adicional, mantenimiento, complejidad.
- Alternativa más barata: usar `pg_trgm` + embeddings simples.

### [P4] Optimización del matcher LLM (NO PRIORITARIO)
El matcher devuelve UUIDs largos en cada batch. Se podría ahorrar tokens si devolviera solo los group names en orden (1 por línea, mismo orden que la entrada). Pero el coste actual (~$0.44 por ejecución completa) ya es muy barato.

## IA de pago

## P2 — Funcionalidad

### [P2] Normalización completa de `products.unit` — diseño e implementación
- **Diagnóstico**: Estado actual en BD (2026-07-07):
  | Categoría | Valores | Productos | Causa |
  |---|---|---|---|
  | ✅ Normalizados | `kg`, `l`, `ud.`, `lavado`, `cápsulas`, `m` | ~40.000 | Scrapers correctos |
  | 🔴 Códigos BonPreu | `fop.price.per.kg`, `.each`, `.100ml`, `.dozen`, `.meter` | ~3.785 | `guess_unit_label()` no se aplica |
  | 🔴 `ud` (sin punto) | `ud` | 762 | Alcampo guarda sin normalizar |
  | 🔴 `dc`/`dz` (Mercadona) | `dc` | 8 | Docena de huevos, raw API |
  | 🔴 Cantidades Lidl Vision | `200 g`, `75 cl`, `1 kg`, `4 x 120 g`, ... (209 valores distintos) | ~502 | LLM guarda `unit_size` raw |
  | 🔴 `75 cl` (Lidl Vision) | `75 cl` | 19 | Sin normalizar cl→l |
  | ❌ NULL/Eroski | NULL | 25.179 | INSERT no incluye `unit` |
  | ❌ NULL/Familia | NULL | 8.022 | INSERT no incluye `unit` |
  | ❌ NULL/Alcampo | NULL | 6.539 | Fallback no encuentra label |
  | ❌ NULL/Gadisline | NULL | 1.561 | Fallback no encuentra label |
  | ❌ NULL/Masymas | NULL | 834 | Fallback no encuentra label |
  | ❌ NULL/Lidl | NULL | 96 | Fallback no encuentra label |
  | ❌ NULL/Alimerka | NULL | 50 | Fallback no encuentra label |
- **Diseño**: Una función central `normalize_unit()` en `lib/unit_price.py` que todo scraper llama antes del INSERT.
  - **Canonical**: `kg`, `l`, `ud.`, `docena`, `m`, `lavado`, `cápsulas`
  - **Orden para frontend**: `docena` (1º) → `kg`/`l` (2º) → `ud.`/`lavado`/`cápsulas`/`m` (3º, per-unit)
  - **Multi-pack**: `N x M g/ml/cl` → total = N×M, escalar unit_price
  - **`cl`**: `75 cl` → `0.75 l`, escalar unit_price ÷0.75
  - **`Aprox.`**: ignorar prefijo "Aprox."
  - **Fallback**: si no se puede normalizar, `parse_unit_label(name)` (lo que ya existe)
- **Implementación**: Ver [P3] Diseño de `normalize_unit()` más abajo.

---

## P3 — Mejoras

### [P3] Diseño de `normalize_unit()` — función central en `lib/unit_price.py`

```python
CANONICAL_UNITS = {"kg", "l", "ud.", "docena", "m", "lavado", "cápsulas"}

def normalize_unit(raw: str, *, name: str = "", price: float = 0,
                   unit_price: float | None = None) -> dict:
    """
    Normaliza cualquier formato de unidad a un label canónico.
    Devuelve: {"unit_label": str, "unit_price": float | None, "quantity": float | None}
    
    - quantity: la cantidad en la unidad canónica (ej: 0.75 para 75cl → l)
    - Si quantity != None, unit_price debe recalcularse como price / quantity
    """
```

**Pipeline de normalización** (en orden):

1. **BonPreu fop.code** → mapping directo:
   ```python
   FOP_MAP = {
       "fop.price.per.kilogram": ("kg", None),
       "fop.price.per.litre": ("l", None),
       "fop.price.per.each": ("ud.", None),
       "fop.price.per.100grams": ("kg", 10),     # precio ×10
       "fop.price.per.100.millilitres": ("l", 10),
       "fop.price.per.dozen": ("docena", None),
       "fop.price.per.meter": ("m", None),
   }
   ```

2. **Mercadona codes**: `dc`/`dz` → `docena`, `lv` → `lavado`

3. **Cantidad + unidad** (regex `(\d+[.,]?\d*)\s*(g|kg|ml|l|cl)\b`):
   - Extraer quantity y unit
   - `cl` → `l` (quantity ÷ 100)
   - `g` → `kg` (quantity ÷ 1000)
   - `ml` → `l` (quantity ÷ 1000)
   - Si quantity > 1 y unit es kg/l, quantity ya está bien

4. **Multi-pack** (`N x M unit` o `M unit pack N` → total = N×M)

5. **`ud`/`uds`/`unidad`** → `ud.`

6. **Fallback**: `parse_unit_label(name)` si name está disponible

**Scrapers que modifican**:
| Scraper | Cambio |
|---------|--------|
| **BonPreu** | `guess_unit_label()` → `normalize_unit(api_code)` |
| **Mercadona** | Pasar `raw_unit` por `normalize_unit()` |
| **Lidl Vision** | `normalize_unit(unit_size, name=name, price=price)` |
| **Lidl scraper** | Ya correcto (usa parse_unit_label) |
| **Alcampo** | `ud` sin punto → `normalize_unit(unit_label)` |
| **Eroski/Familia** | AÑADIR `unit` al INSERT SQL |
| **Gadisline/Masymas** | Garantizar fallback a `parse_unit_label` |

### [P3] Migración one-time SQL
```sql
-- 1. BonPreu fop.codes
UPDATE products SET unit = 'kg' WHERE unit = 'fop.price.per.kg';
UPDATE products SET unit = 'l' WHERE unit = 'fop.price.per.litre';
UPDATE products SET unit = 'ud.' WHERE unit = 'fop.price.per.each';
UPDATE products SET unit = 'l' WHERE unit = 'fop.price.per.100ml';
UPDATE products SET unit = 'l' WHERE unit = 'fop.price.per.100.millilitres';
UPDATE products SET unit = 'docena' WHERE unit = 'fop.price.per.dozen';
UPDATE products SET unit = 'm' WHERE unit = 'fop.price.per.meter';

-- 2. Mercadona dc → docena
UPDATE products SET unit = 'docena' WHERE unit = 'dc';

-- 3. ud (sin punto) → ud.
UPDATE products SET unit = 'ud.' WHERE unit = 'ud';

-- 4. Lidl Vision raw quantities → kg/l (solo label, no escalamos precio aquí)
UPDATE products SET unit = 'kg' WHERE supermarket='lidl' AND source='lidl_vision'
  AND unit ~ '^\d+[.,]?\d*\s*g\b' AND unit !~ '(ml|cl)\b';
UPDATE products SET unit = 'l' WHERE supermarket='lidl' AND source='lidl_vision'
  AND unit ~ '^\d+[.,]?\d*\s*(ml|cl|l)\b';

-- 5. 75 cl → l
UPDATE products SET unit = 'l' WHERE unit ILIKE '%cl%';

-- 6. Eroski/Familia: unit faltante → parsear del nombre (se hace en scraper)
```

### [P3] Productos sin peso en nombre (azafrán, especias, etc.)
- **Alimerka**: el último `<li>` del div `.description-and-detail` siempre es el peso. Ej: "400 mg". Se puede scrapear directamente sin LLM.
- **Eroski/Familia**: peso solo en imagen del producto (parte trasera). Necesita LLM.
- **Alcampo**: a veces en nombre ("3.75 gramos"), a veces no.
- **Propuesta**: Primero scrapear Alimerka (fácil, deterministico). Luego batch de productos sin unit_price calculable → LLM con la imagen.
- **Marcar productos**: `unit_price_source = 'none'` cuando no podemos calcular. Luego el frontend sabe que no tiene €/kg real.
- **Futuro**: tabla `product_details` con peso bruto extraído, para no depender de LLM cada vez.

### [P3] Ordenación: per-unit al final
- `is_per_unit()` ya existe en `unit_price.py`: devuelve True para `ud.`, `lavado`, `cápsulas`, `m`
- Añadir `docena` → False (va primero)
- Frontend: al ordenar por €/kg, los per-unit van después. Verificar que se usa.

### [P3] Gadisline: multi-pack en `extract_unit_price_from_name`
- Producto "Leche entera DELEITE A2 pack 6 x 200 ml": detecta solo 200ml
- Ampliar `parse_quantity()` para detectar `N x M unit` y `M unit pack N`

### [P3] Lidl vision: normalizar unit_price del LLM
- LLM devuelve "0.94€/4 x 2 l" → debe ser 0.94€/l o 0.47€/l
- Dos opciones: (1) mejorar prompt, (2) post-procesar
- Hacer ambas: mejorar prompt + post-procesar con `normalize_unit()`

### [P3] Optimización del historial de precios
- Antes de insertar precio, comprobar si el último precio del mismo producto+store es idéntico
- Si es igual, saltar INSERT
- Se reduce historial a cambios reales

### [P3] Revisar cobertura de históricos por supermercado
- Alimerka y Mercadona tienen históricos recientes
- Alcampo tiene algunos
- BonPreu, Eroski, Familia, Gadisline, Lidl, Masymas: ¿los scrapers se ejecutan? Ver logs

---

## P4 — Matcher y datos (explorar/diseñar)



---

### Tareas para la sesión de pago (scrapers)
- [ ] El scraper de mercadona no detecta ofertas. ¿Se puede sacar de su API?
- [ ] Alimerka: revisar unit_price de productos `10022444` (web: 20,12 €/kg) y `10030027` (web: 1,25 €/ud.)
- [ ] Verificar que todos los systemd timers están activos (ya cambiado a `--user` single timer)
- [ ] Confirmar que `run_all.py` funciona correctamente con todos los scrapers

---



### Otras notas que tomé
- [ ] El scraper de mercadona no detecta ahora mismo si un producto está en oferta. No se puede coger de su api de algún sitio? Por que hay veces que hay ofertas en el mercadona, y el scraper te trae el precio, pero no la oferta ni el precio anterior ni nada. no se si eso se puede sacar de su api. Y si ya sabemos las fechas de la oferta ya sería buenísimo, pero bueno eso ya es demasiado, sería opcional eso.
- [ ] El azafrán, por ejemplo: "AZAFRÁN MOLIDO 4 SOBRES" del supermercado Alimerka, es tán caro por kg que no tienen ni la decencia de poner los g en el título. Hay que rebuscarlos en la información del producto, donde pone:
 Información del producto Alimerka
    ALIMERKA
    ALIMERKA
    Azafrán molido
    Condiciones de conservación: Conservar en lugar fresco y seco.
    Estado de preparación: La información del nutriente se aplica cuando el producto está preparado
    Tamaño de la ración: 100 GRM
    Nombre del operador: Azafranes La Barraca S.L.
    Dirección del operador: Pol. Ind. El Fondonet, C/La Serreta 49 - 03660 Novelda- Alicante
    400 mg
eso está en un div con class="description-and-detail"
Para este tipo de productos de los que no disponemos de datos para hayar el €/kg solamente con el nombre y el precio normal, deberíamos marcarlos de alguna manera, o dejarlos con €/ud o lo que sea, pero vaya la idea es que una LLM pueda recorrer manualmente todos estos productos, escanear su descripción, e ir rellenando todos estos casos especiales, calculando el €/kg de verdad. O bueno, ahora que me estoy fijando, siempre dentro de ese div, el último list item siempre es el peso del producto. Por lo tanto, sabiendo eso, al menos en alimerka, no hace falta LLM.
Luego por ejemplo en "Azafrán en rama POTE, caja 4 sobres" del supermercado Eroski, si que hace falta una LLM ya que el peso no está ni siquiera en la descripción, ya que no hay descripción. Y habría que sacarlo de la segunda imágen, donde aparece la parte trasera del producto, contenido neto total: 400mg. por lo tanto, 2,75€ el precio del producto, y en este caso el "1 UNIDAD A 0,69 €" que no nos sirve para nada, pues nos daría teniendo en cuenta 2,75€ y 400mg, pues 6875€/kg. Eso es lo que el usuario se merece ver, la realidad. Para poder comparar bien el precio real de los alimentos.
- [ ] Hay muchos casos parecidos, pero vuelvo a lo mismo: Producto: "Semillas ecológicas para sembrar perejil de la variedad hoja grande HA-HUERTO Y JARDIN 3.75 gramos." del supermercado Alcampo, precio €/kg mal calculado por que en web pone: (1,49 € Unidad) y en nuestra app pone 1.49€/kg. Hay muchísimos casos así y hay que valorar si hacer un normalizador comúna a todos los scrapers, o si ya lo hay y hay que añadir estos casos. El usuario se merece saber que está pagando 2516€/kg.
- [ ] Revisar logs de todos los scrapers (systemd journal + logs propios) para detectar errores
- [ ] Verificar que los systemd timers están activos y ejecutándose
- [ ] Investigar por qué BonPreu, Eroski, Familia, Gadisline, Masymas no tienen históricos recientes
- [ ] Ejemplo concreto: "GALLETAS 755 G." de Alimerka solo tiene 1 registro (6/16/2026). ¿Error del scraper o producto ya no existe?
- [ ] Alimerka: revisar unit_price de productos `10022444` (web: 20,12 €/kg) y `10030027` (web: 1,25 €/ud.) mirar a ver si en esos dos el precio€/kg está bien. por que vaya lio, en uno pone en la página (20,12 €/kg) y en otro en la página (1,25 €/ud.) Hay que mirar a ver para manejar lo de €/ud. Lo que se comenta más adelante en p3, si pone (1,25 €/ud.) y en el título: "HELADO CONO PACK 4", pues en este caso en el título no pone el peso. en otros casos si, por lo que se puede de alguna manera parsear. pero claro, aquí no lo pone, así que en estos casos yo creo que habría que dejar el 1,25€/ud, eso si, en los sitios donde esté ordenado por €/kg, ponerlo siempre al final. Primero los €/kg de verdad y luego los €/unidad. Luego ya se mirará si hay manera de que los usuarios puedan modificarlo y evitar el mal uso y el data poisoning y todo eso. O al menos poner que el €/kg es de la fuente "Usuarios" y no "Web". Ya se verá.
Por ejemplo, en "Helado Cono de chocolate con barquillo CORNETTO, pack 4x90 ml" del supermercado Familia, pues sería 4x90 ml. Es decir, que de ahí se puede sacar el €/l. o €/kg que viene siendo lo mismo. Actualmente pone en la web: "1 UNIDAD A 0,75 €" pero nuestro scraper lo interpreta como 0.75€/kg.
- [ ] Lidl vision: normalizar unit_price — LLM devuelve "0.94€/4 x 2 l" en lugar de €/l estándar
- [ ] Lidl vision: mejorar prompt para que siempre devuelva €/kg o €/l normalizado
- [ ] **Normalizar `products.unit` en scrapers**: consulta SQL para ver valores actuales:
  ```sql
  SELECT unit, COUNT(*) as cnt
  FROM products
  WHERE unit IS NOT NULL AND unit != ''
  GROUP BY unit
  ORDER BY cnt DESC;
  ```
  Problemas detectados:
  - BonPreu guarda `fop.price.per.kg`, `fop.price.per.each`, `fop.price.per.100ml`, `fop.price.per.dozen`, `fop.price.per.meter` en lugar de `kg`, `ud`, `l`, etc.
  - Mercadona guarda `dc` (docena) en huevos
  - Lidl guarda cantidades enteras como unidad (`200 g`, `600 g`, `250 ml`, `1 kg`, `3 variedades. 255 g`) en lugar de solo la etiqueta
  - `75 cl` debería normalizarse a `l` (con conversión de precio: 75cl = 0.75l)

Además, si busco "champú" en nuestra app, hay un montonazo de ellos que pone el €/l mal, ya sea por que en la página de su supermercado lo pone por 100ml y no lo parsea bien, o por lo que sea. revisar e investigar.
No puede ser que por ejemplo "Champú familiar EROSKI BASIC, bote 1 litro" de familia tenga de precio 1.40€ y 0.14€/kg.
Mirar a ver, no se si tratarlo en un scraper individual, o hacer algo común para todos. al fin y al cabo en todos los supermercados te suelen poner precios por 100ml, y eso está muy mal por que obfusca las cosas al comprador y no nos permiten ordenar bien. Tiene que ser todo €/l o €/kg o €/m o lo que sea pero estandarizado.

#### [P3] Optimización del historial de precios
Actualmente se inserta un precio cada vez que se scrapea, aunque no haya cambiado. Propuesta: antes de insertar, comprobar si el último precio del mismo producto+supermercado+store es idéntico (price + unit_price). Si es igual, saltar el INSERT. Así se reduce el historial a cambios reales y se deduce el precio entre fechas por continuidad.

#### [P3] Gadisline: unit_price incorrecto en multi-pack
Producto "Leche entera DELEITE A2 pack 6 x 200 ml": el precio real es 1.49€/l, pero la app muestra 8.95€/l. El scraper detecta solo 200ml en lugar de 6×200ml = 1.2L. Revisar `extract_unit_price_from_name` para que detecte formatos de multi-pack (`N x M ml/g`).

#### [P3] Revisar cobertura de históricos por supermercado
Alimerka y Mercadona tienen históricos recientes. Alcampo tiene algunos. BonPreu, Eroski, Familia, Gadisline, Lidl, Masymas no. ¿Los scrapers se están ejecutando correctamente? Averiguar: ¿los systemd timers están activos? ¿Los logs muestran ejecución? ¿Los scrapers tienen `clean_old_prices` con commit?

#### [P3] Alimerka: unit_price incorrecto en productos concretos
Ejemplos de Alimerka:
- `https://www.alimerkaonline.es/10022444.html` — página dice 20,12 €/kg, app muestra otro valor
- `https://www.alimerkaonline.es/10030027.html` — página dice 1,25 €/ud., app muestra otro valor
- Las recomendaciones (matching) de estos productos también tienen €/kg mal, por ejemplo:
"CONO DE VAINILLA Y CHOCOLATE 120 G. PACK 6" tiene 2.40€ 0.40€/kg lo cual está mal, por que en la página web pone: (0,40 €/ud.) y no lo está teniendo en cuenta. Pone en el título:  120 G. PACK 6 por lo que deduzco que son 6 conos de 120g cada uno, es decir, 720g en total. por lo que el precio por kg debería de calcularse. habría que ver si merece la pena hacer un normalizador, o si ya hay alguno para otros scrapers de otros supermercados que se pueda aprovechar, o si es mejor hacer un normalizador para cada supermercado, no lo se. yo creo que en uno podemos meter todas las peculiaridades de cada supermercado no? así cuando hagamos scrapers de nuevos supermercados podemos llamarle y no tener que hacer todo desde el principio. quizá en otro supermercado en vez de  120 G. PACK 6 ponga 120g 6 pack o algo así, pero bueno, sería añadir otra norma más. No lo se.
- Revisar: ¿el scraper está parseando bien el `unit_price` de la web? ¿Los recomendados del matcher heredan precios incorrectos?

#### [P3] Lidl vision: unit_price no normalizado
Producto "COCA COLA Coca Cola zero zero" muestra: `0.94€/4 x 2 l`. El LLM de visión extrae el texto literal del flyer sin normalizar. Debería ser `0.94€/l` (o similar). Dos opciones:
1. Mejorar el prompt del LLM de visión para que siempre devuelva €/kg o €/l normalizado.
2. Post-procesar en el scraper para detectar y normalizar formatos raros.




## Tareas para el usuario (no IA)
- [ ] Reducir resolución del banner de la página de inicio
- [ ] Subir banner a CDN/almacenamiento externo (Cloudflare Images, Imgur, etc.) para no servirlo desde el PC




## Historial de cambios
- 2026-11-02: Replanificación completa → `ROADMAP.md` con diagnóstico real (BD 3,3M filas, 98% sin cambios; scrapers caídos), objetivos priorizados y opciones prod/dev. TODO reorganizado por objetivos.
- 2026-07-06: Versión inicial organizada desde el volcado del usuario
- 2026-07-07: Diseño completo de normalización de `products.unit` tras análisis BD real
- 2026-07-07: Implementación de `normalize_unit()` + migración SQL + scrapers actualizados
- 2026-07-07: Añadido lidl_flyers + lidl_vision a run_all.py
- 2026-07-07: API: filtrado de ofertas expiradas (promotion_end > NOW())