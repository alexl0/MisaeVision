# TODO

Priorities: **P1** (bloqueante/usabilidad crítica), **P2** (importante), **P3** (mejora), **P4** (futuro/explorar)

---

## ✅ Completado

### [P1] Categorías en search no filtran al hacer clic
- **Causa**: `CategoryNode.svelte:28` — `if (selectedId)` impedía que `onSelect` se llamara cuando no había ninguna categoría seleccionada. El primer clic nunca seleccionaba nada, solo expandía/colapsaba.
- **Fix**: Eliminado el `if (selectedId)` para que `onSelect` se llame siempre.
- **Archivo**: `frontend/src/components/CategoryNode.svelte`

### [P1] Search: el espacio se borra automáticamente
- **Causa**: `SearchBar.svelte:7` — `onchange(value.trim())` en el timeout de 300ms. Al ser `bind:value` bidireccional, el input se sobrescribía con el valor sin espacio.
- **Fix**: Eliminado `.trim()` del timeout. El trim solo se hace en Enter.
- **Archivo**: `frontend/src/components/SearchBar.svelte`

### [P1] Búsqueda demasiado estricta
- **Causa**: `main.py:42` — `q.split()` preservaba guiones/puntuación. "Coca-cola" buscaba `%Coca-cola%` literal, sin encontrar productos con "coca cola" (sin guión).
- **Fix**: Normalizar la query reemplazando `[-/\\_()+.,;:!?"'«»]` con espacios antes de split.
- **Archivo**: `main.py`
- **Verificación**: "Coca-cola" y "coca cola" devuelven ambos 230 resultados idénticos.

---

## P2 — Funcionalidad

### [P2] Persistencia de cesta (localStorage)
Al hacer F5 se pierde la cesta. Migrar el store de Svelte (`cart`) a `localStorage` para que sobreviva a recargas. También elimina el problema de perder la cesta al navegar por el SPA (aunque ya debería persistir en memoria dentro de la sesión SPA de todos modos).

### [P2] Feedback visual al añadir a cesta
Al hacer clic en "+" no hay confirmación visual. Propuesta: cambiar el botón brevemente a una palomita (✓) o animación. El usuario ya ajustará cantidades dentro de la cesta.

### [P2] Formato inconsistente de precios
Mezcla de formatos: `0.21€/ud` (punto decimal) y `0,21€/cápsulas` (coma). Los scrapers usan formatos distintos. Normalizar en el backend: siempre punto decimal para almacenamiento, y formatear en frontend según locale.

---

## P3 — Datos e infraestructura

### [P3] Optimización del historial de precios
Actualmente se inserta un precio cada vez que se scrapea, aunque no haya cambiado. Propuesta: antes de insertar, comprobar si el último precio del mismo producto+supermercado+store es idéntico (price + unit_price). Si es igual, saltar el INSERT. Así se reduce el historial a cambios reales y se deduce el precio entre fechas por continuidad.

### [P3] Gadisline: unit_price incorrecto en multi-pack
Producto "Leche entera DELEITE A2 pack 6 x 200 ml": el precio real es 1.49€/l, pero la app muestra 8.95€/l. El scraper detecta solo 200ml en lugar de 6×200ml = 1.2L. Revisar `extract_unit_price_from_name` para que detecte formatos de multi-pack (`N x M ml/g`).

### [P3] Revisar cobertura de históricos por supermercado
Alimerka y Mercadona tienen históricos recientes. Alcampo tiene algunos. BonPreu, Eroski, Familia, Gadisline, Lidl, Masymas no. ¿Los scrapers se están ejecutando correctamente? Averiguar: ¿los systemd timers están activos? ¿Los logs muestran ejecución? ¿Los scrapers tienen `clean_old_prices` con commit?

---

## P4 — Matcher y datos (explorar/diseñar)

### [P4] Refinar grupos del matcher
- **Grupos por marca vs categoría**: ej. "Campurrianas" y "Mini Campurrianas" son marcas, no categorías. Los grupos deberían ser sobre "lo que realmente es el producto" (galletas, aceite, etc.), no la marca. La marca ya se puede filtrar aparte.
- **Categorías duplicadas**: "Lima uñas" / "Limas uñas" (singular/plural), "Hamburguesa vegetal" / "Hamburguesa vegana". Unificar.
- **Jerarquías inconsistente**: "Harina de trigo" y "Harina" deberían estar relacionados.
- **Aceite de girasol alto oleico**: ¿merece grupo propio o va en "Aceite de girasol"?
- **Evaluar fase 3**: después de que termine fase 2, ver qué % de productos quedan sin asignar y decidir si usar trigramas de PostgreSQL (`pg_trgm`) o una pasada extra de LLM.

### [P4] Sistema de tags para búsqueda semántica
Valorar si merece la pena tener una tabla `product_tags` generada por LLM. Ej.: "POLLO 100% BURGER MEAT 280 G." no contiene la palabra "hamburguesa" pero un tag "hamburguesa" haría que apareciera al buscar eso.
- Pros: mejora búsqueda, recomendaciones para productos sin matching.
- Contras: coste LLM adicional, mantenimiento, complejidad.
- Alternativa más barata: usar `pg_trgm` + embeddings simples.

### [P4] Optimización del matcher LLM (NO PRIORITARIO)
El matcher devuelve UUIDs largos en cada batch. Se podría ahorrar tokens si devolviera solo los group names en orden (1 por línea, mismo orden que la entrada). Pero el coste actual (~$0.44 por ejecución completa) ya es muy barato. Dejarlo para más adelante.

---

## Otras notas

### Tareas para el usuario (no IA)
- [ ] Reducir resolución del banner de la página de inicio
- [ ] Subir banner a CDN/almacenamiento externo (Cloudflare Images, Imgur, etc.) para no servirlo desde el PC

### Tareas para la sesión de pago (scrapers)
- [ ] Revisar logs de todos los scrapers (systemd journal + logs propios) para detectar errores
- [ ] Verificar que los systemd timers están activos y ejecutándose
- [ ] Investigar por qué BonPreu, Eroski, Familia, Gadisline, Masymas no tienen históricos recientes
- [ ] Ejemplo concreto: "GALLETAS 755 G." de Alimerka solo tiene 1 registro (6/16/2026). ¿Error del scraper o producto ya no existe?

---

## Historial de cambios
- 2026-07-06: Versión inicial organizada desde el volcado del usuario
