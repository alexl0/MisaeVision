<script>
  import { formatPrice, formatUnitPrice, promoText } from '../lib/utils.js'
  import { getProduct, getSupermarkets } from '../api.js'
  import { addToCart, watchlist, toggleWatch } from '../stores.js'
  import FilterBar from '../components/FilterBar.svelte'
  import ProductRow from '../components/ProductRow.svelte'
  import PriceChart from '../components/PriceChart.svelte'

  let { onBack, onNavigate, productId } = $props()
  let data = $state(null)
  let imgError = $state(false)
  let showPreview = $state(false)

  let supermarkets = $state([])
  let matchLimit = 20
  let matchesLoaded = $state([])
  let matchTotal = $state(0)
  let initialMatchTotal = $state(0)
  let loadingMatches = $state(false)
  let matchFilters = $state({
    q: '', supermarkets: [], sort_by: 'unit_price', sort_order: 'asc', brand: '', group: '',
  })

  let matchHasMore = $derived(matchesLoaded.length < matchTotal)
  let matchFilterActive = $derived(
    matchFilters.q !== '' || matchFilters.supermarkets.length > 0 ||
    matchFilters.sort_by !== 'unit_price' || matchFilters.sort_order !== 'asc' ||
    matchFilters.brand !== '' || matchFilters.group !== ''
  )

  $effect(() => {
    if (!productId) return
    data = null
    matchFilters = { q: '', supermarkets: [], sort_by: 'unit_price', sort_order: 'asc', brand: '', group: '' }
    matchesLoaded = []
    matchTotal = 0
    initialMatchTotal = 0
    getProduct(productId).then(d => {
      data = d
      matchesLoaded = d.matches || []
      matchTotal = d.match_total || 0
      initialMatchTotal = d.match_total || 0
    }).catch(() => data = { error: 'Error al cargar producto' })
    getSupermarkets().then(d => {
      supermarkets = (d.supermarkets || []).map(s => typeof s === 'string' ? { name: s, count: 0 } : s)
    }).catch(() => {})
  })

  let product = $derived(data?.product)
  let prices = $derived(data?.prices || [])

  /** @type {Record<string, string>} */
  const sourceLabels = {
    mercadona_api: 'Mercadona API',
    alimerka_scraper: 'Alimerka web',
    alcampo_scraper: 'Alcampo web',
    lidl_scraper: 'Lidl web',
    lidl_vision: 'Lidl folleto',
  }
  let src = $derived(product?.source)
  let sourceLabel = $derived(src && src in sourceLabels ? sourceLabels[src] : src)
  let sourceTrust = $derived(product?.source_trust ? `${(product.source_trust * 100).toFixed(0)}%` : null)
  let latestPrice = $derived(prices[0] || null)
  // Precio vigente: el backend prefiere la última fila con oferta no caducada.
  let currentPrice = $derived(data?.current || latestPrice)
  let currentPromo = $derived(currentPrice?.is_promotion
    ? promoText(currentPrice.promotion_start, currentPrice.promotion_end)
    : null)
  // "Visto por última vez": el trigger solo inserta filas cuando cambia el
  // precio, así que last_seen_at es la fecha real de la última comprobación.
  let updatedDate = $derived.by(() => {
    const raw = currentPrice?.last_seen_at || currentPrice?.captured_at
    if (!raw) return null
    const d = new Date(raw)
    return isNaN(d) ? null : d
  })
  let updatedLabel = $derived(updatedDate
    ? updatedDate.toLocaleDateString('es-ES', { day: '2-digit', month: '2-digit', year: 'numeric' })
    : null)
  let staleDays = $derived(updatedDate
    ? Math.floor((Date.now() - updatedDate.getTime()) / 86400000)
    : 0)
  let justAdded = $state(false)

  function handleAdd() {
    if (!product) return
    addToCart({
      ...product,
      price: currentPrice?.price || null,
      unit_price: currentPrice?.unit_price || null,
      chain: currentPrice?.chain || product.chain || product.supermarket,
    })
    justAdded = true
    setTimeout(() => justAdded = false, 800)
  }

  async function fetchMatches(append = false) {
    loadingMatches = true
    const offset = append ? matchesLoaded.length : 0
    try {
      const d = await getProduct(productId, {
        matches_offset: offset,
        matches_limit: matchLimit,
        matches_q: matchFilters.q,
        matches_supermarkets: matchFilters.supermarkets.join(','),
        matches_group: matchFilters.group || undefined,
        matches_sort_by: matchFilters.sort_by,
        matches_order: matchFilters.sort_order,
      })
      if (append) {
        matchesLoaded = [...matchesLoaded, ...(d.matches || [])]
      } else {
        matchesLoaded = d.matches || []
      }
      matchTotal = d.match_total || 0
      data = { ...data, matches: matchesLoaded, match_total: matchTotal }
    } catch (e) {
      // ignore
    } finally {
      loadingMatches = false
    }
  }

  function handleMatchFilterChange(newFilters) {
    matchFilters = newFilters
    fetchMatches(false)
  }

  function loadMoreMatches() {
    fetchMatches(true)
  }
</script>

<div class="page">
  <button class="btn btn-outline btn-sm back" onclick={onBack}>← Volver</button>

  {#if !data}
    <p class="hint">Cargando…</p>
  {:else if data.error}
    <p class="hint">{data.error}</p>
  {:else}
    <div class="detail">
      <div class="hero">
        {#if product.thumbnail_url && !imgError}
          <!-- svelte-ignore a11y_no_noninteractive_element_to_interactive_role -->
          <img
            class="thumb"
            src={product.thumbnail_url}
            alt={product.name}
            onclick={() => showPreview = true}
            onerror={() => imgError = true}
            role="button"
            tabindex="0"
            onkeydown={(e) => { if (e.key === 'Enter') showPreview = true }}
          />
        {/if}
        <div class="hero-info">
          <h1>{product.name}</h1>
          {#if currentPrice?.price}
            <div class="hero-price">
              {#if currentPrice.is_promotion && currentPrice.old_price && Number(currentPrice.old_price) > Number(currentPrice.price)}
                <span class="hero-old">{formatPrice(currentPrice.old_price)}€</span>
              {/if}
              <span class="hero-now">{formatPrice(currentPrice.price)}€</span>
              {#if currentPrice.unit_price && product.unit && product.is_food !== false}
                <span class="hero-unit">{formatUnitPrice(currentPrice.unit_price, product.unit)}</span>
              {/if}
              {#if currentPrice.is_promotion}
                <span class="badge badge-promo">Oferta</span>
              {/if}
            </div>
            {#if currentPromo && currentPromo !== 'Oferta'}
              <div class="hero-promo">{currentPromo}</div>
            {/if}
            {#if updatedLabel}
              <div class="hero-updated" class:stale={staleDays > 30}>
                Precio comprobado el {updatedLabel}
                {#if staleDays > 30}
                  · hace {staleDays} días, puede haber cambiado
                {/if}
              </div>
            {/if}
            {#if data?.history}
              {@const h = data.history}
              {@const cur = Number(currentPrice?.price || 0)}
              <div class="price-history">
                <span class="ph-item">Habitual <strong>{formatPrice(h.median)}€</strong></span>
                <span class="ph-item">Mínimo 90 d <strong>{formatPrice(h.min)}€</strong></span>
                {#if cur > 0 && h.median > 0}
                  {@const diff = (h.median - cur) / h.median}
                  {#if diff >= 0.05}
                    <span class="ph-badge good">Buen momento · {Math.round(diff * 100)} % por debajo</span>
                  {:else if diff <= -0.05}
                    <span class="ph-badge bad">{Math.round(-diff * 100)} % por encima de lo habitual</span>
                  {:else}
                    <span class="ph-badge neutral">En su precio habitual</span>
                  {/if}
                {/if}
              </div>
            {/if}
          {/if}
          <div class="detail-meta">
            {#if product.brand}
              <div class="meta-line"><span class="label">Marca:</span> {product.brand}</div>
            {/if}
            <div class="meta-line"><span class="label">Fuente:</span> <span class="source">{sourceLabel}</span></div>
            {#if sourceTrust}
              <div class="meta-line"><span class="label">Confianza:</span> {sourceTrust}</div>
            {/if}
            {#if product.category_name}
              <div class="meta-line"><span class="label">Categoría:</span> {product.category_name}</div>
            {/if}
            {#if product.chain || product.supermarket}
              <div class="meta-line"><span class="label">Supermercado:</span> {product.chain || product.supermarket}</div>
            {/if}
            {#if product.unit}
              <div class="meta-line"><span class="label">Unidad:</span> {product.unit}</div>
            {/if}
            {#if product.barcode}
              <div class="meta-line"><span class="label">Código:</span> {product.barcode}</div>
            {/if}
            {#if product.source_url}
              <a class="source-link" href={product.source_url} target="_blank" rel="noopener">🔗 Ver en web</a>
            {/if}
          </div>
          <div class="hero-actions">
            <button class="btn btn-primary add-btn" class:added={justAdded} onclick={handleAdd}>
              {justAdded ? '✓ Añadido' : '+ Añadir a mi compra'}
            </button>
            <button class="btn btn-outline watch-btn"
                    onclick={() => toggleWatch(product, currentPrice?.price)}>
              {$watchlist.some(w => w.id === product.id) ? '★ Siguiendo' : '☆ Seguir precio'}
            </button>
          </div>
        </div>
      </div>

      <h2>Historial de precios</h2>
      <PriceChart prices={prices} unit={product?.unit} />
      {#if prices.length}
        <details class="changes">
          <summary>Ver cambios ({prices.length})</summary>
          <div class="price-list">
            {#each prices as p}
              <div class="price-row">
                <span class="chain">{p.chain}</span>
                {#if p.old_price && Number(p.old_price) > Number(p.price)}
                  <span class="old-price">{formatPrice(p.old_price)}€</span>
                {/if}
                <span class="price">{formatPrice(p.price)}€</span>
                {#if p.unit_price && product?.unit && product?.is_food !== false}
                  <span class="unit-price">{formatUnitPrice(p.unit_price, product?.unit)}</span>
                  <span class="badge badge-up-source badge-{p.unit_price_source || 'unknown'}">{p.unit_price_source === 'web' ? 'Web' : p.unit_price_source === 'calculated' ? 'Calc' : ''}</span>
                {/if}
                {#if p.is_promotion}
                  <span class="badge badge-promo">Oferta</span>
                {/if}
                {#if p.promotion_start && p.promotion_end}
                  <span class="promo-dates">{new Date(p.promotion_start).toLocaleDateString()}–{new Date(p.promotion_end).toLocaleDateString()}</span>
                {/if}
                <span class="date">
                  {new Date(p.captured_at).toLocaleDateString()}{#if p.last_seen_at && new Date(p.last_seen_at).toDateString() !== new Date(p.captured_at).toDateString()} – {new Date(p.last_seen_at).toLocaleDateString()}{/if}
                </span>
              </div>
            {/each}
          </div>
        </details>
      {/if}

      {#if initialMatchTotal > 0}
        <h2>Recomendados en otros supermercados ({matchTotal})</h2>

        <FilterBar {supermarkets} bind:filters={matchFilters} onChange={handleMatchFilterChange} />

        {#if loadingMatches}
          <p class="hint">Buscando…</p>
        {:else if matchesLoaded.length === 0 && matchFilterActive}
          <p class="hint">Sin resultados con esos filtros.</p>
        {:else if matchesLoaded.length === 0}
          <p class="hint">Sin recomendaciones disponibles.</p>
        {:else}
          <div class="matches">
            {#each matchesLoaded as m}
              <ProductRow product={m} {onNavigate} onAdd={addToCart} size="compact" />
            {/each}
          </div>

          {#if matchHasMore}
            <div class="load-more-wrap">
              <button class="btn btn-primary load-more" onclick={loadMoreMatches} disabled={loadingMatches}>
                {loadingMatches ? 'Cargando…' : `Cargar más (${matchesLoaded.length} de ${matchTotal})`}
              </button>
            </div>
          {/if}
        {/if}
      {/if}
    </div>
  {/if}

  {#if showPreview && product?.thumbnail_url}
    <div class="preview-overlay" onclick={() => showPreview = false} onkeydown={(e) => { if (e.key === 'Escape') showPreview = false }} role="button" tabindex="0">
      <img class="preview-img" src={product.thumbnail_url} alt={product.name} />
      <button class="preview-close" onclick={() => showPreview = false}>✕</button>
    </div>
  {/if}
</div>

<style>
  .back { margin-bottom: 16px; }
  .hint { text-align: center; color: var(--text-secondary); margin-top: 48px; }
  .detail { display: flex; flex-direction: column; gap: 8px; }
  .hero {
    display: flex;
    gap: 16px;
    align-items: flex-start;
  }
  .thumb {
    width: 120px;
    height: 120px;
    object-fit: contain;
    border-radius: 12px;
    flex-shrink: 0;
    background: #fff;
    box-shadow: var(--shadow);
    cursor: pointer;
    transition: transform 0.15s;
  }
  .thumb:hover { transform: scale(1.05); }
  .hero-info { flex: 1; }
  h1 { margin: 0 0 8px; font-size: 1.4rem; }
  .detail-meta { display: flex; flex-direction: column; gap: 3px; }
  .meta-line { font-size: 0.85rem; color: var(--text); }
  .label { color: var(--text-secondary); font-weight: 500; }
  .source {
    display: inline-block;
    font-size: 0.75rem;
    color: #fff;
    background: #78909c;
    padding: 2px 8px;
    border-radius: 4px;
    font-weight: 600;
  }
  h2 { margin: 16px 0 8px; font-size: 1.1rem; }
  .changes { margin-top: 12px; }
  .changes summary { cursor: pointer; font-size: 0.85rem; color: var(--text-secondary); margin-bottom: 8px; }
  .price-list { display: flex; flex-direction: column; gap: 6px; }
  .price-row {
    display: flex;
    align-items: center;
    gap: 12px;
    padding: 8px 12px;
    background: var(--card);
    border-radius: 8px;
    box-shadow: var(--shadow);
    flex-wrap: wrap;
  }
  .chain { font-weight: 600; flex: 1; min-width: 80px; }
  .price { font-weight: 700; color: var(--green); }
  .old-price { font-size: 0.85rem; color: #999; text-decoration: line-through; margin-right: 6px; }
  .unit-price { font-size: 0.8rem; color: var(--text-secondary); }
  .promo-dates { font-size: 0.75rem; color: #e65100; background: #fff3e0; padding: 1px 6px; border-radius: 4px; }
  .date { font-size: 0.8rem; color: var(--text-secondary); }
  .source-link {
    display: inline-block;
    font-size: 0.8rem;
    color: var(--green);
    text-decoration: none;
    margin-top: 4px;
  }
  .source-link:hover { text-decoration: underline; }
  .add-btn { margin-top: 12px; }
  .matches { display: flex; flex-direction: column; gap: 6px; }
  .load-more-wrap { text-align: center; margin-top: 12px; }
  .load-more { padding: 8px 24px; }

  .badge-up-source {
    font-size: 0.65rem;
    padding: 1px 5px;
    border-radius: 4px;
    font-weight: 600;
  }
  .badge-web { background: #e3f2fd; color: #1565c0; }
  .badge-calculated { background: #fff3e0; color: #e65100; }
  .preview-overlay {
    position: fixed;
    inset: 0;
    background: rgba(0,0,0,0.8);
    display: flex;
    align-items: center;
    justify-content: center;
    z-index: 100;
    cursor: pointer;
  }
  .preview-img {
    max-width: 90vw;
    max-height: 90vh;
    object-fit: contain;
    border-radius: 8px;
    background: #fff;
  }
  .preview-close {
    position: absolute;
    top: 16px;
    right: 16px;
    background: rgba(0,0,0,0.5);
    color: #fff;
    border: none;
    border-radius: 50%;
    width: 40px;
    height: 40px;
    font-size: 1.2rem;
    cursor: pointer;
    display: flex;
    align-items: center;
    justify-content: center;
  }
  .preview-close:hover { background: rgba(0,0,0,0.8); }
  .hero-price { display: flex; align-items: baseline; gap: 10px; flex-wrap: wrap; margin: 6px 0 2px; }
  .hero-now { font-size: 1.9rem; font-weight: 800; color: var(--green); }
  .hero-old { font-size: 1rem; color: var(--text-secondary); text-decoration: line-through; }
  .hero-unit { font-size: 0.85rem; color: var(--text-secondary); }
  .hero-promo { font-size: 0.8rem; font-weight: 600; color: #c62828; margin-bottom: 8px; }
  .hero-updated { font-size: 0.75rem; color: var(--text-secondary); margin-bottom: 8px; }
  .hero-updated.stale { color: #b26a00; }
  .price-history {
    display: flex; flex-wrap: wrap; align-items: center; gap: 8px 14px;
    margin: 8px 0 4px; font-size: 0.78rem; color: var(--text-secondary);
  }
  .ph-item strong { color: var(--text); }
  .ph-badge { border-radius: 12px; padding: 2px 9px; font-size: 0.72rem; font-weight: 700; }
  .ph-badge.good { background: var(--green-light, #e8f5e9); color: var(--green); }
  .ph-badge.bad { background: #fdecea; color: #c62828; }
  .ph-badge.neutral { background: var(--bg-secondary); color: var(--text-secondary); }
  .hero-actions { display: flex; gap: 8px; flex-wrap: wrap; }
  .watch-btn { font-size: 0.85rem; }
</style>
