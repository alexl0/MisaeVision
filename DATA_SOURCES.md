# Fuentes de datos — estudio estratégico (Nov 2026)

Los datos son el core del proyecto. Este documento analiza **de dónde sacar precios**
para cada cadena, qué defensas antibot hay, y qué opciones tenemos. No es asesoría
legal: para uso comercial, consultar a un profesional.

---

## 1. Mapa de cadenas y estado actual

Cuota de mercado en España (Wordpanel/Algori, aprox.): Mercadona 26,7 %,
Carrefour 9,2 %, Lidl 6,7 %, Eroski 4,3 %, DIA 3,7 %, Consum 3,5 %, Alcampo 2,9 %,
Bonpreu 2,5 % (8ª). En Cataluña Bonpreu sube a ~9-14 %.

| Cadena | Cuota ES | Estado en MisaeVision | Defensa |
|---|---|---|---|
| Mercadona | 26,7 % | ✅ API pública (Algolia) | Ninguna |
| Lidl | 6,7 % | ✅ portada + folletos (visión) | MyraCloud (laxo) |
| Eroski | 4,3 % | ✅ SSR (lento, 1,9 h) | Tapestry, sin WAF |
| Alimerka | regional | ✅ Demandware | Ninguna |
| Gadisline | regional | ✅ Next.js + API catálogo | Ninguna |
| Masymas | regional | ✅ SSR | Ninguna |
| Familia | regional | ✅ Tapestry | Ninguna |
| Aldi | ~2 % | ✅ **arreglado** (JSON Next.js) | Ninguna |
| **Alcampo** | 2,9 % | ⚠️ ~4/336 categorías | **AWS WAF** |
| **Bonpreu** | 2,5 % | ⚠️ ~3 categorías/día | **AWS WAF** |
| **Carrefour** | 9,2 % | ❌ bloqueado | **Cloudflare Turnstile** (EmpathyX) |
| **DIA** | 3,7 % | ❌ bloqueado | **Akamai Bot Manager** |
| **Consum** | 3,5 % | ✅ **API REST** (9.325 productos, 2,6 min) | Incapsula (solo cookies del homepage) |
| **Froiz** | regional (Galicia) | ✅ **API EmpathyX** (6.387 productos, ~80 s) | Cloudflare (laxo) |
| Condis | regional | ❌ bloqueado | OAuth2 + EmpathyX |
| El Corte Inglés | — | ❌ bloqueado | Akamai |

**Conclusión incómoda:** las cadenas que ya funcionan son las fáciles; las que faltan
(Carrefour, DIA y en parte Alcampo) son justo las grandes y las mejor protegidas.

> **Consum añadido (2026-11-03)**: su API REST (`/api/rest/V1.0/catalog/product`)
> responde con `requests` tras obtener las cookies de Incapsula del homepage.
> 9.325 productos, 978 ofertas, €/kg-€/l-€/ud. ya calculados, en ~2,6 min.
> Scraper: `consum/scraper.py`. Es la primera cadena grande no-Mercadona con API limpia.
>
> **Froiz añadido (2026-11-03)**: usa **EmpathyX**
> (`api.empathy.co/search/v1/query/froiz/search`), accesible con `requests`.
> Categorías por facet; 6.387 productos, 587 ofertas, €/kg-€/l-€/ud. calculados
> (incluye packs), en ~80 s. Scraper: `froiz/scraper.py`. Cloudflare presente pero sin challenge.

---

## 2. Cómo funcionan las defensas (y por qué es una carrera de armas)

Los supermercados **externalizan** la protección antibot:

- **AWS WAF** (Alcampo, Bonpreu): `challenge` silencioso (HTTP 202 + JS con proof-of-work)
  y `CAPTCHA` (HTTP 405 + puzzle). El token `aws-waf-token` caduca (~5 min por defecto)
  y lleva **huella del navegador + señales de comportamiento**. Si el patrón parece bot,
  escala a CAPTCHA.
- **Cloudflare Bot Management / Turnstile** (Carrefour): fingerprinting TLS/JS, retos
  gestionados y ML.
- **Akamai / Imperva** (DIA, Consum): detección por reputación de IP, fingerprint y
  comportamiento.

No "burlas a Carrefour": intentas pasar un filtro gestionado por Cloudflare/Akamai/Amazon,
con equipos dedicados a detectar exactamente esto. Es posible técnicamente, pero es
**frágil, caro de mantener y con riesgo de términos de uso**.

### Qué se puede y qué no

- Un **navegador real** (Playwright/Chromium) resuelve el `challenge` (202) sin problema.
- El **CAPTCHA** (405) exige interacción humana o un servicio de resolución.
- Aunque resuelvas el CAPTCHA, el token lleva huella y el **Bot Control** analiza
  comportamiento: scraping masivo diario desde la misma IP acaba detectado.

---

## 3. Opciones para obtener datos (con pros/contras)

### A. Scraping directo de las cadenas accesibles (base actual)
- **Pros:** gratis, control total, ya funciona (Mercadona, Alimerka, Gadisline, Masymas,
  Eroski, Familia, Lidl, Aldi).
- **Contras:** no cubre las grandes protegidas.
- **Coste/esfuerzo:** bajo. **Durabilidad:** alta mientras no cambien la web.

### B. Rotación + checkpoint + scraping lento (mitigación WAF)
- Procesar un subconjunto de categorías por ejecución, guardar índice, priorizar ofertas,
  y repartir peticiones a lo largo del día.
- **Pros:** sin CAPTCHA, sin coste, cubre todas las categorías por turnos.
- **Contras:** un producto se refresca cada N días; las ofertas pueden llegar tarde.
  Si el WAF corta a las 3-4 peticiones, el turno debe ser muy pequeño o muy lento.
- **Coste/esfuerzo:** bajo-medio. **Durabilidad:** media (depende del umbral del WAF).

### C. Playwright + resolución del challenge
- Navegador real que resuelve el JS challenge y reutiliza el token.
- **Pros:** pasa el `challenge` (no el CAPTCHA); cubre más que `requests`.
- **Contras:** lento (1-3 s/página), consume RAM, y si escala a CAPTCHA no sirve para cron.
- **Coste/esfuerzo:** medio. **Durabilidad:** media.

### D. Servicios de resolución de CAPTCHA (2Captcha, CapSolver, Anti-Captcha)
- Soportan AWS WAF CAPTCHA (~1,45 $/1000 resoluciones). El token dura ~5 min, así que
  no es 1 resolución por página.
- **Pros:** barato, automatizable, cubre CAPTCHA.
- **Contras:** carrera de armas; el token lleva huella; el comportamiento masivo sigue
  detectándose; posible violación de ToS; dependencia de un tercero.
- **Coste/esfuerzo:** bajo en dinero, medio en integración. **Durabilidad:** baja-media.
- **Recomendación:** no basar el core en esto. Solo como experimento puntual.

### E. Apps móviles + emulador (mitmproxy + Frida/reFlutter)
- La app oficial usa **AWS WAF Mobile SDK**, que obtiene tokens nativos válidos y evita el
  JS challenge. Interceptando su tráfico se ven las APIs reales.
- **Pros:** potencialmente la vía más completa para Carrefour/DIA/Alcampo; tokens válidos.
- **Contras:** ingeniería inversa por app, certificate pinning (Frida/reFlutter), detección
  de root/emulador, mantenimiento alto, riesgo de ToS. No es un cron ligero.
- **Coste/esfuerzo:** alto. **Durabilidad:** media-baja (cada update de app puede romperlo).
- **Recomendación:** I+D puntual para las cadenas que más valor aportan, no dependencia core.

### F. APIs de terceros (Pepesto, RapidAPI/mariodi84, Apify)
- Ya cubren Carrefour ES, Alcampo, DIA, Condis, Mercadona, etc. con datos normalizados.
- **Pros:** rápido, cubre las difíciles, sin pelear con WAF.
- **Contras:** coste recurrente, dependencia de un tercero, posiblemente datos "promedio",
  y va contra el principio "sin dependencias comerciales".
- **Coste/esfuerzo:** bajo esfuerzo, coste mensual. **Durabilidad:** depende del proveedor.
- **Recomendación:** usar como **fallback/seed** temporal para las grandes, no como base.

### G. Crowdsourcing / datos de usuarios (la visión del proyecto)
- Usuarios y comunidad aportan precios de sus tiendas (foto de ticket, precio en lineal,
  scraper local para su supermercado).
- **Pros:** escalable a cualquier cadena/país, alineado con el proyecto, no depende de WAF.
- **Contras:** necesita masa crítica, moderación y antipoisoning; calidad variable.
- **Coste/esfuerzo:** medio-alto. **Durabilidad:** alta (es el foso defensivo).
- **Recomendación:** construir desde ya el modelo de datos y la confianza (`source_trust`).

### H. Datos abiertos oficiales
- CNMC/Administración publican datos de algunos mercados, pero **no precios de alimentación
  por producto**. Útil para contexto, no para el core.
- **Coste/esfuerzo:** bajo. **Durabilidad:** alta, pero cobertura irrelevante aquí.

---

## 4. Recomendación por fases

### Fase 1 — Consolidar lo accesible (ya)
- Mantener Mercadona, Alimerka, Gadisline, Masymas, Eroski, Familia, Lidl.
- **Aldi arreglado** (310 ofertas, sin Playwright).
- Arreglar cobertura/calidad de `unit_price` en las cadenas accesibles.

### Fase 2 — Mitigar WAF en Alcampo/Bonpreu (siguiente)
- Implementar **rotación de categorías + checkpoint + pausas** (opción B).
- **Priorizar la sección de ofertas** (refresco diario) y dejar el catálogo completo en
  rotación (cada N días).
- Medir el umbral real del WAF (1 petición cada X s) antes de fijar el ritmo.
- Si el umbral es demasiado bajo, evaluar Playwright para el challenge (opción C).

### Fase 3 — Cubrir las grandes que faltan (Carrefour, DIA, Consum)
- Evaluar en paralelo:
  1. **I+D de app móvil** (opción E) para una cadena concreta (empezar por Carrefour o DIA).
  2. **API de terceros** (opción F) como puente temporal, midiendo coste y calidad.
  3. **Crowdsourcing** (opción G) como solución a largo plazo.
- Decidir con datos: coste, cobertura, frescura y mantenimiento.

### Fase 4 — Crowdsourcing como foso
- Modelo de aportes, confianza y moderación; scrapers comunitarios por cadena/país.

---

## 5. Respuestas directas a las dudas

- **¿Bonpreu es grande?** Nacional ~2,5 % (8ª), pero ~9-14 % en Cataluña y 2.611 M€.
  Es fuerte regionalmente. Para un MVP nacional, **depriorizable**; mejor crowdsourcing.
- **¿Se pueden resolver CAPTCHAs con IA/OpenRouter?** Hay servicios especializados
  (~1,45 $/1000). Pero el token AWS WAF lleva huella y el Bot Control analiza comportamiento;
  scraping masivo diario acaba detectado. No es una base sostenible.
- **¿Emulador Android con las apps?** Técnicamente viable (mitmproxy + Frida/reFlutter),
  y las apps usan tokens nativos del WAF. Pero pinning, root/emulador detection y
  mantenimiento por app lo hacen caro y frágil. I+D, no core.
- **¿Estamos burlando a Amazon/Cloudflare?** Sí, efectivamente se compite contra su
  bot management. Es una carrera de armas; no conviene depender de ganarla.
- **¿Scraping lento durante todo el día?** Buena idea (opción B) si el umbral del WAF lo
  permite. Requiere medir el ritmo sostenible y priorizar ofertas.

---

## 6. Legal / ético (resumen, no asesoría)

- Scraping de **datos públicos no personales** (precios) es generalmente admisible en
  España/EU, pero **respeta los términos de uso y `robots.txt`**.
- **No saturar** servidores (un exceso puede considerarse denegación de servicio).
- **No recoger datos personales** (RGPD); aquí solo precios.
- **No redistribuir contenido protegido** (fotos/descripciones) sin permiso; enlazar o usar
  thumbnails con moderación.
- Eludir CAPTCHAs/WAF puede violar los términos de uso del sitio. Es un riesgo jurídico y
  de reputación para un proyecto open source; documentarlo y evitarlo como dependencia core.

---

## 7. Próximos experimentos concretos

1. Medir el umbral del WAF de Alcampo y Bonpreu (peticiones hasta 202, con distintos
   intervalos) y decidir el ritmo de la opción B.
2. Implementar rotación + checkpoint + prioridad de ofertas.
3. Investigar la API de una app móvil (empezar por Carrefour o DIA) con mitmproxy/Frida.
4. Evaluar Pepesto/RapidAPI como fallback temporal para Carrefour/DIA (coste/calidad).
5. Diseñar el modelo de crowdsourcing (aportes, `source_trust`, moderación).
