# Project Decisions

## 2026-12-13 — Operación estable, descatalogados y matcher fiable

### Producción como servicios (y el 1033)
- `cloudflared` corría como **quick tunnel** (`--url`): servía una URL aleatoria y
  `misaevision.com` daba **error 1033** (el túnel con nombre no tenía conexiones).
- Ahora hay dos servicios de usuario: `cloudflared.service` (túnel con nombre,
  `--protocol http2` porque QUIC daba timeouts) y `misaevision-api.service`.
  `linger` activo: arrancan al encender el PC. Unidades en `systemd/` e
  instalador en `scripts/install-services.sh`.

### Runs acotadas
- **Eroski** devuelve 429 y a veces tardaba 6 h: `--max-runtime 10800` (3 h) con
  checkpoint, y continúa al día siguiente. **Familia** 80 min. **Visión** 1,5 h.
  Resultado: la run deja de durar 12 h.
- **Hiperdino** tiene 2-3 categorías rotas en Magento de forma permanente; ya no
  marcan la run como fallida (status ok con warnings si fallan ≤10 %).

### Datos: descatalogados y frescura
- **Productos sin verse en 120 días** se ocultan del buscador: eran 6.670 en
  Alcampo con el precio congelado, y competían por €/kg como si existieran.
- **Ofertas y cestas** solo usan precios vistos en los últimos **45 días**.
- El informe de calidad incluye cuántos descatalogados hay.

### Matcher
- El semanal llevaba 9 h y 300/3.509 llamadas: **GLM devolvía content vacío**
  ~2 de cada 3 veces con pares reales (80 s perdidos por lote).
- Cambiado a **gpt-5.6-luna** (`reasoning_effort: none`), reintento antes de
  partir el lote y fallback al JSON de `reasoning_content`. 8/8 en los casos
  difíciles y ~2-11 s por lote.
- El incremental ya no recalcula la similitud de los 164k productos: solo de los
  **sin grupo** (84k), que era el 99 % del tiempo de CPU (20 min → 3 min).
- El servicio semanal va acotado a **1.200 llamadas**: nunca más runs de días.
- Resultado de la pasada: **1.200 llamadas en 26 min** (0,8/s), cobertura
  **49 % → 55,1 %** (90.705 productos en 30.398 grupos, 99,1 % multi-cadena).
- Limpieza: el modelo a veces inventa el nombre del grupo ("Pan de molde" con
  dos baberos). Ahora cada grupo se parte en **componentes conectados por
  palabras** (ignorando marcas de distribuidor como HiperDino/Hacendado), se
  queda el mayor y se renombra si el nombre no comparte nada: 1.534 miembros y
  1.325 nombres corregidos. Precisión muestreada ~72 % (la mayoría de fallos son
  variantes de marca, no productos distintos).

### Producto
- Ficha: **precio habitual (mediana 90 d), mínimo y "buen momento"** cuando está
  ≥5 % por debajo (o por encima). Es la información que de verdad se usa en
  pescado, carne y fruta.
- Portada simplificada: buscador como acción principal, dos accesos (Mi compra,
  Seguimiento), ganador del mes y ofertas de hoy. Fuera las tarjetas grandes.

## 2026-12-07 (2) — Consistencia de unidades, multiusuario y cesta real

### Unidades: auditoría y reglas nuevas
- **Unidades pegadas al número**: `350gr`, `750gr.`, `6 X 25GRS`, `1 lt` no se
  leían (o se leían a medias). Las barritas Nesquik de SPAR salían a 162 €/kg
  en vez de 27. Añadidos `gr/grs/lt` al parser y recomputadas las filas
  calculadas.
- **Productos al peso**: si el nombre acaba en `kg/kilo/litro`, el precio ya es
  €/kg o €/l (no hay paquete que dividir). 1.189 filas rellenadas.
- **Auditoría final**: 0 `unit_price` sin unidad, 0 precios ≤ 0, 0 €/unidad
  negativos. Los 51 códigos de barras con €/kg distinto entre cadenas son
  diferencias de precio reales o tamaños distintos, no errores de cálculo
  (revisados uno a uno).
- **Búsqueda ordenada por €/kg**: verificado que comida va antes que no-comida
  y que el €/kg es ascendente dentro del mismo tipo.

### Multiusuario (listas compartidas)
- Probado con dos contextos de navegador: crear, abrir el enlace, añadir desde
  el segundo usuario (se ve en el primero a los ~10 s), cambiar cantidades,
  renombrar y abrir un enlace muerto.
- **Enlace caducado**: antes se quedaba en una lista vacía sin explicación.
  Ahora avisa "Esta lista ya no existe o ha caducado" y deja de sincronizar,
  conservando los productos en local.

### Cesta v2 (dos cestas)
- **Compra del mes**: 42 productos con cantidades reales para una familia de 4
  (leche 20 l, huevos 30, pollo 4 kg…) + droguería. Total ~250-330 €/mes.
- **Cesta básica**: 17 productos para comer sano una semana (1 persona), ~14-22 €.
- **Matching más estricto**: límites de palabra y plurales (`repollo` ya no es
  `pollo`, `azúcares` no es `azúcar`, `carcasas` no es `pollo`), rechazo de
  elaborados (`con/sabor/relleno`, tartas, hummus, pizzas, fideos) y suelo de
  0,30× la mediana (0,5× en carne y pescado por las piezas "2-3 kg").
- **Huevos en docenas**: Mercadona y otras los publican por docena; se convierten
  a €/huevo.
- Solo puede **ganar** quien cubre ≥90 % de la cesta; el resto se imputa con la
  mediana y se muestra cuántos productos son estimados.

## 2026-12-07 — Revisión completa: usabilidad, formato y robustez de la cesta

### Datos corregidos
- **Comida de mascotas**: el clasificador marcaba `is_food=true` a "Snack gato
  Catisfactions" o "Comida perro Pedigree" (salían en las ofertas de comida).
  Ahora se detecta por categoría (Gatos, Perros, Mascotas…), por marca y por
  palabras (gato/perro/cachorro), excluyendo vinos "Gato Negro"/"Perro Verde"
  y juguetes. 24,7 % del catálogo es no-comida.
- **Vendidos al peso**: "Abadejo kg", "Lima kg" o "CHORIZO … EL KILO" no tenían
  €/kg porque no hay cantidad que dividir: el precio ya es €/kg. Nueva regla
  `per_unit_from_name` + backfill (`--fill-missing-kgl`, 1.189 filas).
- **Unidades kg/l**: 441 productos con unidad incoherente con el nombre se
  alinearon (aceite de 460 ml guardado como kg).

### Compra del mes (más creíble)
- Se descartan **productos derivados**: "Crema de calabacín con queso", "Yogur
  con sabor a plátano", "Tarrito de merluza", "Caldo de pollo" ya no cuentan
  como el producto (regla del ingrediente tras "con/y/sabor a" + lista de
  preparados).
- **Suelo de 0,30× la mediana por producto**: descarta errores de la tienda
  (queso de 2,5 kg por 1,15 €, pollo al horno a 0,80 €/kg). Si una cadena no
  tiene ninguna opción plausible, ese producto se imputa con la mediana.
- Solo pueden ganar cadenas con **≥85 % de la cesta** (Lidl, que es solo
  folletos, no gana por imputación).
- Resultado orientativo: 18 productos, 29-33 € por cadena, ganador variable.

### UI
- **Buscador en la portada** (hero): escribir y Enter lleva a resultados.
- **Ofertas diversas**: se intercalan categorías (una ventana de 4 calendarios
  de adviento ya no ocupa el top). `/api/offers?diverse=false` para el orden puro.
- **Formato español** en toda la UI: coma decimal y punto de miles (0,79 €,
  1.234,56 €); antes se mostraba 0.79€.
- **Frescura visible**: la ficha muestra "Precio comprobado el DD/MM"; si el
  dato tiene >30 días avisa en ámbar. En resultados, "hace N meses" para
  productos que la tienda ya no publica.
- Banner más bajo en móvil (150 px) para que el buscador quede a la vista.

### Operación
- Lidl Vision volvió a funcionar con la suscripción renovada (el 403 era por
  caducidad; la llamada ya envía `x-opencode-session`).
- `daily-report.py` ignoraba la carpeta `logs/quality` al buscar el último run.
- 149 `unit_price` huérfanos limpiados a mano (el trigger solo actúa en INSERT).
- **Productos sin ningún precio** ocultos del buscador (172 de Lidl creados desde
  enlaces de folleto): no aportan nada y antes salían sin precio.
- **Hiperdino**: los 500 de Magento dependen del `pageSize` (100 falla, 50 o 10
  responden). El scraper prueba 100/50/24/10 y recuerda el que funciona:
  recupera 5 de las 8 categorías que fallaban a diario.

## 2026-11-08 (2) — Navegación simple y compra del mes

### Modelo mental de la app (menos conceptos)
- **Mi compra** = la lista activa (antes “Cesta”). Es donde se añaden productos,
  se comparte y se optimiza.
- **Mis listas** = gestor (crear/cambiar/compartir), dentro de Mi compra; fuera
  del menú principal.
- **Seguimiento** = watchlist de precios, página propia.
- **Compra del mes** = benchmark entre cadenas.
- **Más** = Agrupaciones y Estadísticas (páginas técnicas).
- Resultado: 5 destinos claros + “Más”; se elimina la confusión cesta/listas.

### La compra del mes (`scripts/build_basket.py`)
- Cesta estándar de 20 productos comunes (leche, huevos, arroz, aceite…).
- Por cadena se elige el producto **más barato equivalente**, normalizado a una
  cantidad de referencia con `unit_price` (€/kg, €/l, €/ud): así da igual que el
  paquete sea 300 g o 350 g.
- Topes de precio por producto para descartar outliers (café de 200 €/kg, etc.)
  y sinónimos en catalán para Bonpreu.
- Cesta comparable: productos presentes en ≥80 % de las cadenas; los que faltan
  se **imputan con la mediana** para que una cadena no gane por no tener productos.
- Se guarda en `basket_runs` y se sirve en `/api/basket`; se recalcula a diario
  (03:30) y tras cada run. El ranking se muestra con desglose por cadena.

### Variación de precios por tienda/provincia
- Los precios vienen de la **tienda online o almacén por defecto** de cada cadena.
  Mercadona varía por almacén; otras cadenas pueden variar por provincia.
- Para comparar y para las estadísticas es una aproximación buena y transparente;
  se avisa en la propia página de la compra del mes. Multi-localización queda como
  trabajo futuro (requiere simular códigos postales por cadena).

## 2026-11-08 — Ofertas reales, seguimiento y no-alimentación

- **Ofertas**: vista materializada `product_offers` con descuento real:
  `1 − precio/mediana(90d)` además de `old_price`. Un `old_price` >1,2× la
  mediana se considera hinchado y no cuenta; mínimo 8 % / 0,20 €; cap 85 %.
  Página propia **Ofertas** (filtro supermercado y “solo alimentación”), teaser
  en la home; el buscador se queda para buscar.
- **Búsquedas recientes**: localStorage (8), visibles solo con el buscador
  vacío, con botón de borrar.
- **Seguimiento**: watchlist local (producto + precio al guardarlo); botón
  “Seguir precio” en la ficha; sección en “Mis listas” con el precio actual y
  la diferencia. Sin notificaciones (web no puede despertar al móvil).
- **No-alimentación**: `products.is_food` por palabras clave (22 % no comida).
  Se ordena al final por €/kg, se oculta su €/kg y las ofertas son de comida por
  defecto. Evita que un iPhone a 79.800 €/kg lidere resultados.
- **Calidad**: `scripts/quality_report.py` deja un informe diario en
  `logs/quality/` (sin alertas). Invariantes nuevos: `price > 0` (148 filas
  eliminadas) y limpieza de 542 `unit_price` sin unidad.
- **Post-proceso**: tras los scrapers se clasifica, se refresca la vista y se
  genera el informe; timer extra a las 03:30 para que las ofertas estén listas
  por la mañana aunque Alcampo/Bonpreu sigan con el WAF.
- **Matcher**: la verificación ya no mantiene una transacción abierta durante
  las llamadas al LLM (bloqueaba DDL durante horas).

## 2026-11-07 — Revisión de datos como usuario: bugs de unidades

- **BM** enviaba `unitPriceUnitType: "100 ML"` (€/100 ml) y lo tratábamos como €/l:
  espuma 250 ml 2,09 € salía a 0,84 €/l (correcto 8,40). Mapeados `100 ML`/`100 G`
  (×10) y `LAVADO`; si el tipo es desconocido se calcula por nombre.
- **SPAR** daba “UD sale a 85,45 €” para 25 sobres (dato erróneo de la tienda).
  Si el nombre indica unidades y el valor web se dispara (>5×), se usa precio/nº.
- **Punto decimal vs miles**: `1.100kg` se leía como 1100 kg (Colacao) y
  `1.028 kg` como 1028 kg. Con kg/l el punto es decimal; con g/ml es miles si la
  lectura decimal sería < 100.
- **Packs con palabras**: `pack 6 sobres 16 g` → 96 g (antes 16 g);
  `pack de 12 botellas de 25 cl` → 3 l.
- **Unidad seguida de texto**: `7,3 KILOS APROX.` ahora se parsea (antes None).
- **Mercadona “Granel”**: `unit_price` es el total de una cantidad provisional
  (langostino 1.084,05 €); el precio real es `reference_price` (10,95 €/kg).
  Se detecta por `packaging == "Granel"`/`selling_method == 1`.
- **Matcher**: limpiados 625 miembros sin relación con su grupo (p. ej. una
  gelatina en “Whisky escocés 1 l”), 0,8 %; el servicio semanal ejecuta la
  limpieza tras la verificación.
- **Cesta**: el optimizador del API no estaba expuesto; añadido panel
  “Buscar más barato” y corregido el signo del ahorro (era best − actual).
- Productos con `last_seen_at` antiguo (p. ej. dentífrico de octubre) son
  productos que ya no aparecen en el catálogo; su precio queda congelado.

## 2026-11-04 (noche) — Tres cadenas nuevas, matcher semanal y calidad de unidades

### Cadenas añadidas (todas en prod y en `run_all.py`)
| Cadena | Fuente | Productos | Unidad | Tiempo |
|---|---|---:|---:|---:|
| **Ahorramas** (Madrid) | Demandware SSR (`?start&sz=100`) | 6.041 | 92 % | ~7 min |
| **BM Supermercados** (Uvesco) | API JSON (`/api/rest/V1.0/catalog/product`) | 8.117 | 99 % | ~6,5 min |
| **Hiperdino** (Canarias) | Magento GraphQL (`/graphql`) | 9.414 | 95 % | ~14 min |

- **BM**: la SPA Angular usa una API pública; `centAmount` es el precio y
  `centUnitAmount` el €/kg·l·ud ya normalizado. Las ofertas traen fechas.
- **Hiperdino**: el árbol de `categories(filters:{})` solo devuelve una parte;
  se reconstruye por BFS (538 nodos, 460 hojas) escaneando los top-level por id.
  La caché del árbol (7 días) evita ~650 peticiones diarias. Magento devuelve
  **500 intermitentes** en ~8 categorías; se reintenta con espera creciente y,
  si falla, se queda para el día siguiente (los productos ya existen).
- **Ahorramas**: el tile SSR trae €/kg como “8,85€/KILO”; el parser ahora
  entiende KILO/LITRO/gramos.

### Calidad de unidades (caso “Espuma de afeitar 300 ml”)
- El valor 0,45 €/l venía de junio (parser antiguo). El código actual calcula 4,5.
- **Bug real corregido en `parse_quantity`**: ignoraba los packs (`4x100 g` → 0,1
  en vez de 0,4) y los miles (`1.200 g` → 0,0012 kg). También la guarda de
  web vs nombre no corregía el caso exacto de 10×.
- **Conflicto de unidades**: si la web da €/kg y el nombre son cápsulas/lavados,
  se calcula €/unidad desde el número (“20 cápsulas”, “30 lavados”) o se omite;
  antes podía mostrar 48,66 €/cápsula.
- `_backfill/audit_unit_price.py` (dry-run) + `tests/test_unit_price.py` (10 casos).
- Tras el re-scrape nocturno hay que repetir la auditoría para ver el residual.

### OpenRouter sin saldo → todo a OpenCode Go
- La 2ª pasada del matcher se cortó con **402 Payment Required** (saldo agotado).
- El matcher se reanuda con Go + **glm-5.3-flash** (40 pares/9 s, 8/8 en casos
  difíciles) y el checkpoint evita repetir pares.
- **Lidl Vision** también pasa a Go con `qwen3.8-flash` (`MISAE_VISION_*`), probado
  en una página real: 8 productos, 8 con precio. Sin OpenRouter no hay 402.
- El servicio diario que ya estaba corriendo (00:07) mantiene el env anterior;
  desde la próxima run usará Go para visión.

### Automatización
- `misaevision-matcher.timer`: run **semanal** (domingos 04:00) del matcher
  incremental (solo productos sin grupo) en `product_matchings`.
- `misaevision-backup.timer`: dump diario a las 03:30 con retención.
- `tests/api_smoke.py`: health, búsqueda, detalle, stats, matchings, cesta y listas.
- `scripts/freshness.py`: frescura por cadena (`last_seen_at`).

## 2026-11-04 — SPAR Gran Canaria (scraper GraphQL)

- `www.spargrancanariaonline.es` es **TisaOne** (Next.js + Apollo). El catálogo está
  en un GraphQL **mismo origen** (`/api/graphql`) que responde a `requests` sin auth,
  cookies ni navegador. Introspection desactivada, pero las operaciones se deducen
  del `apolloState` de las páginas (no hace falta renderizar).
- `store_id` se autodetecta del `__NEXT_DATA__` de la portada (`props.storeId`).
- `products(input:{language, store_id, tree:"NAVEO", meta:{pagination}})` devuelve
  todo el catálogo paginado: **5.157 productos en 52 páginas de 100 (~86 s)**.
- `prices.comparisonPrices` trae la unidad de comparación (KGM/LTR/UD) y su cantidad:
  €/kg, €/l y €/ud. **exactos**; se pasan por `resolve_unit_price()` como red de seguridad.
- Categorías: `categories[]` con `parentExtId` → jerarquía completa en `categories`.
- `gtin` → `barcode`; `source_url` apunta al buscador por GTIN (la URL de producto
  necesita slug, que el listado no devuelve).
- Calidad en dev/prod: 93 % con unidad, **0 precios con `unit_price` y sin unidad**,
  0 errores. Extremos de €/kg en no-food (insecticidas) son legítimos.
- SPAR es una franquicia: esto cubre **Gran Canaria**. Las demás regionales
  (Sureste → `tienda.upper.es`, Comerzzia/Liferay) son sitios y plataformas distintos.

### Ofertas caducadas y precio actual
- La API elegía siempre la última fila de `prices`, aunque su `promotion_end`
  hubiera vencido → una oferta vieja se mostraba como precio actual.
- Nuevo `CURRENT_PRICE_ORDER`: primero filas con promo vigente o sin promo,
  luego la más reciente; si todas vencieron se usa la última (mejor que nada).
- Aplicado en `search`, detalle + alternativas, `cart/optimize`, matchings y listas.
- `is_promotion` usa `>= CURRENT_DATE` (el día de fin sigue siendo válido).

### Unidades desde el nombre (backfill)
- `_backfill/units_from_name.py`: rellena `products.unit` y el `unit_price` del
  último precio cuando el nombre indica tamaño de forma fiable.
- Guardas: exige cantidad en kg/l o “N uds”; descarta “peso recomendado”,
  “máximo”, “talla”… Resultado: **483 productos** con unidad y €/kg·l·ud.
- Se mantiene como herramienta puntual: los scrapers ya envían la unidad.

### Rendimiento y prueba de carga (2026-11-04)
- `/api/search` usaba `unaccent(...) ILIKE` (scan completo, ~90 ms/palabra) y una
  CTE `DISTINCT ON` sobre toda `prices` (~250 ms). Ahora:
  - condiciones con `immutable_unaccent(lower(col)) LIKE` → índice GIN trigram;
  - precios con `LATERAL` por producto en vez de la CTE global;
  - índices trigram en `name`, `brand` y `supermarket` (el `OR` necesita los tres).
- `/api/stats` devolvía 1,07 MB y se reserializaba en cada request (~85 ms, GIL).
  Ahora se cachea el JSON ya codificado, con `stale-while-revalidate` y
  precalentado al arrancar (`startup`), y `Cache-Control: max-age=60`.
- **Pool de conexiones** `ThreadedConnectionPool(2, 30)` con wrapper que devuelve
  la conexión al pool en `close()`; fallback a conexión directa si el pool falla.
- uvicorn con **2 workers** en prod.
- Antes/después (25 concurrentes, 300 peticiones):

| Endpoint | antes | después |
|---|---:|---:|
| search | 12 rps / 1,6 s p50 | **153-282 rps / 79-154 ms** |
| detalle | 108 rps / 203 ms | **160 rps / 145 ms** |
| stats | 7 rps / 1,7 s | **266 rps / 79 ms** |
| health | 654 rps | 685 rps |

### Matcher v2: resultado y swap
- Run completa: 198.882 pares, 4.958 llamadas (~1,5 h con 4 workers, DeepSeek 4.1 Flash).
- **88,3 %** de grupos multi-cadena intercambiables (auditoría de 60); la v1 daba **35 %**.
- 54.835 productos en 18.929 grupos; 99,6 % multi-cadena; sin grupos gigantes (7 omitidos >60).
- Cobertura 46,6 % (antes 65,6 %, pero con grupos incorrectos). Se acepta el trade-off:
  mejor sin alternativa que con una equivocada.
- Swap atómico a `product_matchings`; copia de la v1 en `product_matchings_backup`.
- Lección: el juez de calidad debe declarar la marca irrelevante; si no, penaliza
  marcas y subestima la precisión (73,3 % vs 88,3 % real).

### Ofertas en la UI y backups automáticos
- La ficha de producto no mostraba el precio actual (solo el historial) y la
  vigencia de la oferta solo salía en un tooltip. Ahora:
  - `/api/products/{id}` devuelve `current` (última fila con oferta vigente).
  - La ficha muestra precio actual, tachado, €/kg·l y “Oferta del X al Y”.
  - Las filas de resultado muestran “Oferta del X al Y”/“Oferta hasta el X”.
  - `isPromo` usa `is_promotion` del API: una promo caducada ya **no** se marca.
- **Backups**: `scripts/backup-db.sh` (`pg_dump -Fc`) + `misaevision-backup.timer`
  a las 03:30 (retención 14 dumps / 30 días, `RandomizedDelaySec=15m`).
  Verificado: 29 MB comprimidos; el servicio usa `~/.config/misaevision/env`.

### Operación diaria (2026-11-04)
- El servicio systemd no tenía las claves → `lidl_vision` daba 401. Se añade
  `EnvironmentFile=%h/.config/misaevision/env` (600) y se recarga systemd.
- Alcampo y Aldi fallaban en la run diaria porque usaban **código viejo**
  (Playwright/SSR); el código nuevo ya está desplegado y probado:
  Aldi 310 ofertas, Alcampo scheduler con checkpoint.
- **Bonpreu** devolvía `202` vacío (`x-amzn-waf-action: challenge`) en 146/150
  categorías. Pasa al scheduler WAF compartido: checkpoint, backoff, prioridad
  de ofertas y ciclo nuevo al completar. `run_all.py` lo marca `waf: true`.

## 2026-11-03 — Varias listas, helper de unidades y matcher incremental

### Varias listas por usuario (“Mis listas”)
- El backend ya soporta N listas (token por lista). Faltaba la colección en el cliente.
- **Cliente**: store `lists` persistido en `localStorage` (`[{token, name, updated_at}]`), tope 30.
  El token sigue siendo el único secreto; el nombre se guarda también en el servidor.
- **Página Mis listas**: crear, abrir (activa), copiar enlace, renombrar (`PATCH`) y eliminar (`DELETE`).
- **Al abrir `/l/<token>`** la lista se añade automáticamente a “Mis listas”.
- **Cambiar de lista** vacía la cesta local antes de cargar la nueva (evita sincronizar
  artículos de la lista anterior en la nueva).
- **Sincronización**: se deja de reintentar tras 5 fallos seguidos (lista borrada/caducada o red).
- E2E en dev y prod: crear 2 listas, añadir distinto producto, renombrar, abrir cada una,
  abrir el enlace en contexto limpio, eliminar. Sin errores.

### Helper de unidades
- `resolve_unit_price(name, price, web)` en `lib/unit_price.py` (repo privado): elige valor web
  o calculado por nombre; si difieren >10× usa el nombre (bug de display de la tienda).
- Alimerka lo usa; el resto de scrapers puede adoptarlo cambiando solo la extracción del string.

### Matcher
- Estudio en `MisaeVision-scrapers/MATCHER.md`.
- Nuevo `matcher/groups.py`: escribe en **`product_matchings`** (la tabla que lee la API),
  buckets sin marca, prompt estricto tipo+tamaño, incremental (`--all/--replace` opcional),
  reintentos y coste por llamada. Modelo `deepseek/deepseek-v4.1-flash`.
- Run incremental lanzada en prod para los ~37 k sin grupo (incluye Consum/Froiz).
- Tags trimestrales: opción futura (B), no implementada.

## 2026-11-03 — Migración a producción (hecha)

- **Backup**: `backups/misaevision_20261103_1258.dump` (200 MB comprimido).
- **Historial de precios**: 3.409.204 → 174.233 filas (−94,9 %), 0 discrepancias; trigger change-only + guarda de unidad.
- **Unidades**: 516 derivadas, 11.935 `unit_price` anulados; **0 con unidad vacía**.
- **Listas**: tablas `lists`/`list_items` creadas en prod; API y frontend nuevos sirviendo en `misaevision.com`.
- **Consum** (9.325) y **Froiz** (6.387) poblados en prod: **112.287 productos / 189.945 precios / 157 MB**.
- Dev sigue separado (`misaevision_dev`, `:8001`, `:5173`); el scheduler de Alcampo corre en dev.
- El **timer diario** de prod usa ya el pipeline nuevo (incluye WAF Alcampo con `waf: true`).
- **Rollback**: restaurar el dump (`dropdb/createdb/pg_restore`) y volver a `main` anterior si hiciera falta.

## 2026-11-03 — Scheduler WAF, auditoría de datos y diseño de listas

### Scheduler WAF (Alcampo) — implementado
- `lib/waf.py` + `alcampo/scraper.py`: checkpoint, backoff adaptativo, caché de categorías, prioridad de ofertas y `--status`.
- Medición real: **~9,5 peticiones/hora** (el WAF es más agresivo y adaptativo que la primera medición de 3/5 min). 10 h → 95 categorías; ciclo completo ~1,5 días. **Ofertas a diario**.
- `run_all.py` soporta scrapers WAF (`waf: true`, `--waf-runtime` 9 h, `--waf-max-requests`); **un solo timer**.
- **Paginación aparcada**: la página SSR trae 284 IDs pero solo 50 detalles; el resto exige una API interna (`nextPageToken`, `/api/product-listing-pages`) detrás del mismo WAF. Se acepta **50/categoría** + ofertas completas. Reescalar paginación no compensa (~2.000 peticiones → semanas).
- **Bonpreu**: misma plataforma/WAF; adaptar el scheduler cuando Alcampo lleve ~1 semana estable. Regional, prioridad baja.

### Consum añadido (API REST)
- `tienda.consum.es` es una SPA Angular con Incapsula; su API REST (`/api/rest/V1.0/catalog/product`) responde con `requests` tras obtener las cookies del homepage.
- **9.325 productos, 978 ofertas**, €/kg-€/l-€/ud. ya calculados (`unitPriceUnitType`), en **~2,6 min**. Sin WAF ni CAPTCHA.
- Scraper `consum/scraper.py` + entrada en `run_all.py` (timeout 900 s).
- Primera cadena grande no-Mercadona con API limpia; sube la cobertura nacional.

### Froiz añadido (EmpathyX)
- `supermercado.froiz.com` (Nuxt) usa **EmpathyX**: `api.empathy.co/search/v1/query/froiz/search`, accesible con `requests`.
- Categorías desde el facet `facetCategory`; query = primera palabra + `filter=filterCategory:<id>`; paginación `start`/`rows`.
- **6.387 productos, 587 ofertas**, €/kg-€/l-€/ud. calculados (ratio de pack: 4x125 g, pack-3…), en **~80 s**. Cloudflare presente pero sin challenge.
- Scraper `froiz/scraper.py` + `run_all.py`.

### Auditoría de datos (dev)
- BD: **122 MB** (antes 1.088 MB); `prices` 176.442 filas; **0 duplicados de clave completa** (el trigger funciona).
- Unidades canónicas: kg 42.288, l 26.917, ud. 13.892; vacías 10.688, NULL 3.563.
- **Inconsistencia corregida (dev)**: 12.817 productos con `unit_price` y sin unidad. Causa raíz: el `INSERT` de Alcampo hacía `unit_price = price` cuando no había unidad, y el frontend asumía `kg`. Fix: (1) el INSERT ya no usa `price` como `unit_price`; (2) `_backfill/unit_price_cleanup.py` deriva la unidad del nombre (516) o anula el `unit_price` (12.301, más 83 posteriores); (3) el trigger `prices_change_only` anula `unit_price` si el producto no tiene unidad (invariante global); (4) el frontend no muestra €/kg si no hay unidad. Re-audit: **0 filas**.
- Extremos: iPhone 89.800 €/kg, maquillaje 24.142 €/kg → ruido no alimentario; filtrar categorías no-food.
- Mercadona: impecable (todas las unidades, 9.170 precios `web`).

### Listas compartidas (diseño acordado)
- **Servidor con token de capacidad** de 128 bits; en BD se guarda SHA-256; URL `/l/<token>`; **sin cuentas**.
- Local-first en **IndexedDB**; lista compartida en servidor.
- **Polling cada 10 s** con `?since=` y pausa al ocultar la pestaña; **SSE** anotado para futuro si escala.
- **Sin contraseña**: el token es el secreto.
- **Expiración 90 días**, reiniciada con cada actualización.
- **Sin export/import**: el enlace es la llave de recuperación (avisar en la UI).
- Nombres de dispositivo opcionales para listas compartidas (>2 personas).
- Futuro: QR (prioridad baja), PWA/offline, alertas de precio. **Descartado**: escáner de barras, reportes de comunidad, multi-idioma.

### Listas compartidas — MVP implementado (dev)
- Tablas `lists` (token_hash SHA-256, expires_at 90 días) + `list_items` (quantity, checked, added_by).
- Endpoints: `POST /api/lists`, `GET /api/lists/{token}`, `POST /api/lists/{token}/items`, `DELETE …/items/{product_id}`.
- Frontend: botón “Compartir lista”, enlace `/l/<token>`, polling cada 10 s (solo con pestaña visible), cambios locales sincronizados, nombre de dispositivo opcional y “Añadido por”.
- Probado E2E: crear, abrir en otro contexto, editar y ver el cambio a los 10 s, sin errores.
- **Rate limit**: máx. 10 listas/hora/IP (en memoria; usa `cf-connecting-ip` detrás del túnel). Probado: la 11ª → 429.
- Pendiente: SSE, cron de expiración (limpieza oportunista ya en create). **Varias listas hechas el 2026-11-03.**

### Repo privado de scrapers
- Se mantiene **privado** para no revelar técnicas y que las cadenas no las corrijan. Tradeoff: menos contribución comunitaria; el repo público documenta arquitectura e interfaz, pero los scrapers concretos no se publican.

### Base de datos
- **PostgreSQL** (no MySQL). `pg_trgm` + GIN para búsqueda de productos como optimización futura. Elasticsearch no aporta para este caso.

## 2026-11-02 — Replanificación: entornos, historial de precios, scrapers

### Producción = PC local (confirmado)
- Producción corre en este PC: PostgreSQL local + uvicorn `:8000` + cloudflared → `misaevision.com`.
- **No existe despliegue en OpenShift/K8s** en ninguno de los dos repos. Descartado por ahora.
- Si en el futuro se quiere salir del PC de casa, se valorará containerizar + OpenShift (ROADMAP §2 opción C).

### Historial de precios: Opción A (tabla única + `last_seen_at`)
- Se mantiene la tabla `prices`; se añade `last_seen_at`.
- Los scrapers insertan fila **solo si cambia** `(price, old_price, unit_price, is_promotion, promotion_end)`;
  si no cambia, solo actualizan `last_seen_at`.
- Motivo: el 98 % de las 3,25 M filas consecutivas son idénticas. Se pasa de ~3,35 M filas a ~67 k.
- Alternativas descartadas: `current_prices`+`price_history` (más cambios en API/scrapers) y SCD2 (complejidad).
- **Implementación del invariante: trigger `trg_prices_change_only`** en `prices` (`BEFORE INSERT`).
  Si la fila nueva es idéntica a la última del mismo producto+tienda, actualiza `last_seen_at`
  y descarta el INSERT; si cambia, inserta. Ventaja: ningún scraper (ni futuro) puede
  romper la regla. Se elimina el índice único por día y 4 scrapers pasan de
  `ON CONFLICT (…, captured_at::date)` a `ON CONFLICT DO NOTHING`.
- **Migración one-time**: `migrations/2026-11-02_price_history/migrate.py`. En dev:
  3.345.999 → 173.356 filas (−94,8 %), 0 discrepancias en el precio actual.


### Separación de entornos: Opción A (dos BD + puertos, sin Docker)
- Prod: BD `misaevision`, uvicorn `:8000`, cloudflared (intacto).
- Dev: BD `misaevision_dev`, uvicorn `:8001`, Vite `:5173` con proxy a `:8001`.
- DSN por variable `MISAE_DB_DSN` (fallback al actual) en `main.py`, `group_tree.py` y scrapers.
- Datos en dev = copia periódica de prod (`scripts/dev-db-refresh.sh`).
- Scrapers diarios siguen escribiendo en prod; tests manuales usan `MISAE_DB_DSN=…dev`.
- Motivo: mínimo cambio, bajo riesgo, Playwright nativo. Docker no aporta ventaja en un solo host.

## 2026-06-15 — Dual-repo split
- Public repo `MisaeVision` + private repo `MisaeVision-scrapers`
- All `sources/` code (scrapers, matchers, libs) moved to private repo
- Public repo has no `sources/` directory — API only reads DB, no runtime dep on scrapers
- Private repo preserves full git history via `git subtree split`
- Public repo history cleaned via `git filter-repo --path sources/ --invert-paths`
- Symlink NOT needed — scrapers are standalone scripts run from their own repo
- opencode configs: public = free model, private = paid model, `MisaeVision-global/` = paid (both)
- `SYSTEM.md` deleted — scraper internals belonged in private repo's GUIDE.md

## 2026-05-22
- Documentation structure: CONTEXT.md defines AI-planning methodology
- Uses opencode as primary AI agent + GStack for planning/review
- Model: OpenRouter + DeepSeek V4 Pro via XMR→USDC bridge

## 2026-05-23
- AGENTS.md = compact handoff summary. Keep all .md compact, no AI slop.
- GStack skills loaded by agent on-demand via skill tool
- Caveman REJECTED — incompatible opencode plugin format, installer bug
- AI provider: OpenRouter + DeepSeek V4 Pro via XMR→USDC (final). Zero-retention paid tier.

## 2026-05-24: Architecture decisions

### Project scope: Global, community-driven, open source
- NOT a startup. No monetization, no ads. Pure open source.
- Community maintains scrapers for their local supermarkets.

### Data strategy
- TEMPORARY DEPENDENCY: mariodi84 RapidAPI for seed data ($0/mo BASIC covers dev)
- FUTURE: own scrapers using supermarket public APIs (Mercadona Algolia, Alimerka Demandware, etc.)
- No commercial API dependencies long-term

### No fork exists — none suitable
- soysuper.com → private, closed source
- pepesto.com → paid API, not OS
- All OS projects are single-country, single-person, or dead.

## 2026-05-26: Pre-implementation decisions

### Stack
- **Backend**: Python + FastAPI
- **Database**: PostgreSQL
- **Frontend**: PWA first → Flutter later
- **Infra**: Local PC + Cloudflare Tunnel

### Content moderation
- NO user-uploaded images (EU DSA liability)
- User identity: phone number → SHA256 hash

### MVP scope
- Build pipeline: RapidAPI → PostgreSQL → FastAPI API → PWA frontend
- Skip scraper adapter interface (premature)
- Skip community features until app works

### Language
- Agent responses in English (~30-40% token savings). User writes in Spanish.
- Documentation stays in Spanish.

## 2026-05-28: Product matching + Dia/Carrefour/Lidl/Alcampo decisions

### Product matching strategy
- NOT real-time LLM on client. Instead: a `matchings` table maintained periodically by server-side LLM.
- Price comparison: always show €/kg as primary metric.

### Dia scraper deferred (Akamai Bot Manager)
- All endpoints return 404 even with session cookies. Deferred indefinitely.

### Lidl scraper (limited)
- Only ~9 homepage deals. Full catalogue requires JS rendering investigation.

### Alcampo scraper (viable, complex)
- AWS CloudFront, SSR with `__INITIAL_STATE__`. Viable but complex.

## 2026-06-01: Frontend + deployment decisions

### Frontend: Svelte 5 instead of Flutter/PWA
- **REJECTED**: Flutter (Google-controlled), app stores (gatekeepers), React/Angular (vendor lock)
- **CHOSEN**: Svelte 5 + Vite — MIT license, compiles to vanilla JS (no runtime), no corporate owner
- npm allowed for build step (supply chain risk accepted — this is not a crypto app)
- No app stores at all (not Google Play, not Apple, not even F-Droid)

### Infrastructure
- `cloudflared` installed (Apache 2.0 client)
- Quick Tunnel for development (`cloudflared tunnel --url http://localhost:8000`)
- Future: Njalla .xyz domain (XMR payment, ~15€/yr) when ready for permanent URL

### Lidl flyers: real images instead of screenshots
- Changed from Playwright screenshots to real imgproxy JPEG download
- 20× smaller files (4.7MB vs 95MB per flyer), better OCR quality
- Tokens per page dropped from 2675 to 1193 (55% reduction)

### Lidl vision: Qwen VL 8B
- First pass: 615 products from 3 flyers for $0.033 total
- Cost: ~$0.06/month for weekly flyers
- Default model: Qwen VL 8B (best OCR quality/price ratio)

### Provider: removed :DeepInfra suffix
- :DeepInfra was timing out on long responses
- Removed suffix so OpenRouter routes automatically

### API restructuring
- All endpoints moved under `/api/` prefix (e.g. `/api/search`)
- FastAPI serves frontend static files at `/*`
- Single port (8000), single process

### Sudo policy
- User does NOT provide sudo password to opencode
- Agent prints exact sudo commands, user runs them

## 2026-06-08

### unit_price fallback: name-based extraction
- All scrapers audited for unit_price behavior
- **Eroski/Familia**: Added `extract_unit_price_from_name()` fallback when `quantity-text` class is missing from HTML. Logs `[FALLBACK]` to distinguish from web-sourced values.
- **Aldi**: Added same fallback for products without base price string.
- **Masymas**: Already had fallback (working).
- **Backfill script**: `sources/backfill_unit_price.py` — reads existing DB prices with NULL/0 unit_price, computes from product name, updates in place. 8,198 prices backfilled (eroski: 7,855, familia: 343). 103,551 skipped (no unit pattern in name, mostly non-food).

### Frontend: three UX changes
1. **Default sort by €/kg**: `Search.svelte` default sort changed from `name` → `unit_price` ASC, backend returns NULLS LAST so products without unit_price appear at bottom.
2. **Checkbox supermarket filter**: replaced single-select dropdown with multi-select checkboxes. Backend accepts comma-separated `supermarkets` param → SQL `IN` clause.
3. **Image preview**: ProductDetail thumbnail is clickable → full-screen overlay with close button.

### Masymas systemd timer
- Service + timer files created at `systemd/misaevision-masymas.{service,timer}`
- Scheduled at 06:00 alongside Alimerka

### Eroski 403 blocking
- Eroski started returning 403 for categories ~73+ during re-scrape. Unknown if temporary rate limit or permanent bot detection. First 72 categories worked fine. Scraper continues to skip blocked categories; backfill script handles missing unit_prices without re-scraping.

## 2026-06-09: Infrastructure + category refactor

### Domain: misaevision.com via Njalla (15€/yr, XMR)
- Njalla chosen as registrar for privacy (no KYC, XMR payment, Nevis jurisdiction).
- `.com` at 15€/year (cheaper than `.xyz` at 30€).
- **Risk accepted**: Njalla is the technical owner, but domain can be transferred out when needed.
- Cloudflare configured for DNS + DDoS protection + SSL (free tier).
- Tunnel: `cloudflared` persistent tunnel using `misaevision.com`.
- Spamhaus concern: only affects email, not web traffic. Irrelevant for this project.

### Codeberg for git backup (private repo)
- Codeberg (Forgejo) chosen over GitHub (Microsoft) and GitLab (not self-hosted).
- Scrapers are PRIVATE to prevent supermarkets from detecting and blocking.
- Woodpecker CI available for future automation.
- Repo pushed with `--force` to overwrite Codeberg's default README.

### Category system
- `sources/category.py`: shared `ensure(conn, name, parent_id, supermarket)` helper.
- Every scraper now inserts its hierarchy into `categories` table.
- Products store `category_id` FK for relational lookups.
- `/api/search` accepts `?category_id=` filter parameter.
- Design: per-supermarket hierarchies (no cross-supermarket normalization yet).
- Future possibility: use the matcher to infer normalized categories across supermarkets.

### File reorganization
- All scrapers moved to per-supermarket subdirectories under `sources/`.
- `eroski_base.py` extracted as shared Eroski/Familia module.
- Cache/log/checkpoint files move alongside their scraper dirs.
- All systemd `.service` files updated.

### Eroski category filter
- `ALLOWED_TOP_CATEGORIES` blocks electronics, furniture, DIY, toys, stationery.
- 1,531 → 930 categories (601 filtered).
- 105,626 non-food products cleaned from DB.

## 2026-06-10: Shared unit_price module

### Problem
`extract_unit_price_from_name` was copy-pasted across 4 files, and unit_price handling was inconsistent across all 10 scrapers.

### Solution: shared `sources/unit_price.py`
- Single module with all unit price logic (parsing, normalization, label detection)
- Key functions: `parse_web_unit_price()`, `extract_unit_price_from_name()`, `parse_unit_label()`, `normalize_100g_value()`
- All unit prices normalized to €/kg or €/l (exception: per-unit items use €/ud.)

### What changed per scraper
- **Alimerka**: 57 lines removed, uses shared module
- **Eroski**: bug in `parse_unit_price` fixed (`.replace(".", "")` destroyed decimal numbers)
- **Bon Preu**: `/100g` and `/100ml` now correctly normalized to kg/l (multiply by 10)
- **Lidl**: now has real unit_price via name-based fallback (was just copying raw price)
- **Alcampo**: name-based fallback when SSR unit_price absent; `products.unit` now populated
- **Gadisline**: `products.unit` now populated via `parse_unit_label()`
- **Aldi/Masymas**: duplicate functions removed
- **backfill_unit_price.py**: uses shared import

### Anti-patterns documented
`sources/GUIDE.md` documents all known pitfalls: `/100ml` conversion, per-unit detection, Eroski decimal separator bug, unit label terminology.

## 2026-06-17 — LLM product matcher

### Model: DeepSeek V4 Flash (paid, production)
- Free OpenRouter models (Qwen 2.5 Coder, Meta-Llama, Nemotron) unusable due to extreme rate limits (429 errors)
- DeepSeek V4 Flash: ~$0.44 for 79 batches of 1,000 products, ~2h 17min for 74,998 products
- Output: JSON array format `[[idx, "group"], ...]` — parsed with regex fallback
- **No prompt caching**: DeepSeek on OpenRouter does not support it

### Table schema: simple, no confidence
- `product_matchings(product_id UUID PK REFERENCES products, group_name TEXT)` — single column
- No confidence column (LLM doesn't express confidence in its grouping)
- No match_method column — method is implicit: if it's in this table, it was LLM-matched

### Integration strategy: fallback, not replacement
- LLM matching is the LAST fallback after `matchings_product_matcher`, `matchings_splink`, `matchings`
- All endpoints (`/api/products/{id}`, `/api/cart/optimize`) check legacy tables first, fall back to `product_matchings`
- `product_matcher` table still used for its higher precision on simple name matches
- LLM groups are coarser (canonical product type, not brand+SKU) — better for cross-supermarket comparison

### Parallelization
- 3 workers via ThreadPoolExecutor, each with own DB connection
- Checkpoint every 5 batches to `matchers/llm_matcher_checkpoint.json`
- Failed batches saved to `matchers/llm_matcher_failed.json`