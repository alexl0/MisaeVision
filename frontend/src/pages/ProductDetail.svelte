<script>
  import { formatUnitPrice } from '../lib/utils.js'
  import { getProduct, getSupermarkets } from '../api.js'
  import { addToCart } from '../stores.js'
  import ProductRow from '../components/ProductRow.svelte'

  let { onBack, onNavigate, productId } = $props()
  let data = $state(null)
  let imgError = $state(false)
  let showPreview = $state(false)

  let matchQ = $state('')
  let matchSupermarkets = $state([])
  let supermarkets = $state([])
  let matchSortBy = $state('unit_price')
  let matchSortAsc = $state(true)
  let matchOffset = $state(0)
  let matchLimit = 20
  let matchesLoaded = $state([])
  let matchTotal = $state(0)
  let loadingMatches = $state(false)

  let matchHasMore = $derived(matchesLoaded.length < matchTotal)

  $effect(() => {
    if (!productId) return
    data = null
    matchQ = ''
    matchSupermarkets = []
    matchSortBy = 'unit_price'
    matchSortAsc = true
    matchOffset = 0
    matchesLoaded = []
    matchTotal = 0
    getProduct(productId).then(d => {
      data = d
      matchesLoaded = d.matches || []
      matchTotal = d.match_total || 0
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

  function handleAdd() {
    if (!product) return
    addToCart({
      ...product,
      price: latestPrice?.price || null,
      unit_price: latestPrice?.unit_price || null,
      chain: latestPrice?.chain || product.chain || product.supermarket,
    })
  }

  function matchFilterKey() {
    return JSON.stringify({ q: matchQ, supermarkets: matchSupermarkets, sort_by: matchSortBy, order: matchSortAsc ? 'asc' : 'desc' })
  }

  function matchesHaveFilters() {
    return matchQ || matchSupermarkets.length > 0 || matchSortBy !== 'unit_price' || !matchSortAsc
  }

  async function fetchMatches(append = false) {
    loadingMatches = true
    const offset = append ? matchesLoaded.length : 0
    try {
      const d = await getProduct(productId, {
        matches_offset: offset,
        matches_limit: matchLimit,
        matches_q: matchQ,
        matches_supermarkets: matchSupermarkets.join(','),
        matches_sort_by: matchSortBy,
        matches_order: matchSortAsc ? 'asc' : 'desc',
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

  function doMatchSearch() {
    fetchMatches(false)
  }

  function loadMoreMatches() {
    fetchMatches(true)
  }

  function toggleMatchSupermarket(name) {
    if (matchSupermarkets.includes(name)) {
      matchSupermarkets = matchSupermarkets.filter(s => s !== name)
    } else {
      matchSupermarkets = [...matchSupermarkets, name]
    }
    fetchMatches(false)
  }

  function toggleMatchSort() {
    matchSortAsc = !matchSortAsc
    fetchMatches(false)
  }

  function clearMatchFilters() {
    matchQ = ''
    matchSupermarkets = []
    matchSortBy = 'unit_price'
    matchSortAsc = true
    fetchMatches(false)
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
          <button class="btn btn-primary add-btn" onclick={handleAdd}>
            + Añadir a la cesta
          </button>
        </div>
      </div>

      <h2>Historial de precios</h2>
      <div class="price-list">
        {#each prices as p}
          <div class="price-row">
            <span class="chain">{p.chain}</span>
            {#if p.old_price && Number(p.old_price) > Number(p.price)}
              <span class="old-price">{Number(p.old_price).toFixed(2)}€</span>
            {/if}
            <span class="price">{Number(p.price).toFixed(2)}€</span>
            {#if p.unit_price}
              <span class="unit-price">{formatUnitPrice(p.unit_price, product?.unit)}</span>
              <span class="badge badge-up-source badge-{p.unit_price_source || 'unknown'}">{p.unit_price_source === 'web' ? 'Web' : p.unit_price_source === 'calculated' ? 'Calc' : ''}</span>
            {/if}
            {#if p.is_promotion}
              <span class="badge badge-promo">Oferta</span>
            {/if}
            <span class="date">{new Date(p.captured_at).toLocaleDateString()}</span>
          </div>
        {/each}
      </div>

      {#if matchTotal > 0}
        <h2>Recomendados en otros supermercados ({matchTotal})</h2>

        <div class="match-filters">
          <input class="filter-input" type="search" placeholder="Buscar producto…" bind:value={matchQ} onkeydown={(e) => { if (e.key === 'Enter') doMatchSearch() }} />

          <details class="sup-details">
            <summary class="sup-summary">
              <span class="summary-inner">Supermercados {#if matchSupermarkets.length > 0}({matchSupermarkets.length}){/if}</span>
            </summary>
            <div class="supermarket-checks">
              {#each supermarkets as s}
                <label class="check-label">
                  <input type="checkbox" checked={matchSupermarkets.includes(s.name)} onchange={() => toggleMatchSupermarket(s.name)} />
                  <span class="check-name">{s.name}</span>
                </label>
              {/each}
            </div>
          </details>

          <div class="sort-bar">
            <span class="sort-label">Ordenar:</span>
            <button class="sort-btn" class:active={matchSortBy === 'unit_price'} onclick={() => { matchSortBy = 'unit_price'; fetchMatches(false) }}>
              €/kg {matchSortBy === 'unit_price' ? (matchSortAsc ? '↑' : '↓') : ''}
            </button>
            <button class="sort-btn" class:active={matchSortBy === 'price'} onclick={() => { matchSortBy = 'price'; fetchMatches(false) }}>
              Precio {matchSortBy === 'price' ? (matchSortAsc ? '↑' : '↓') : ''}
            </button>
          </div>

          {#if matchesHaveFilters()}
            <button class="btn btn-outline btn-sm" onclick={clearMatchFilters}>✕ Limpiar</button>
          {/if}
        </div>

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

  .match-filters {
    display: flex;
    gap: 8px;
    align-items: center;
    flex-wrap: wrap;
    margin-bottom: 10px;
    padding: 8px 12px;
    background: var(--card);
    border-radius: 8px;
    border: 1px solid var(--border);
  }
  .filter-input {
    flex: 1;
    min-width: 120px;
    padding: 4px 8px;
    border: 1px solid var(--border);
    border-radius: 6px;
    background: var(--bg);
    font-size: 0.85rem;
    color: var(--text);
  }
  .filter-input:focus {
    outline: none;
    border-color: var(--green);
  }
  .sup-details {
    font-size: 0.8rem;
  }
  .sup-details summary::-webkit-details-marker { display: none; }
  .sup-details summary { list-style: none; cursor: pointer; user-select: none; }
  .sup-summary {
    display: flex;
    align-items: center;
    gap: 4px;
    padding: 2px 8px;
    border: 1px solid var(--border);
    border-radius: 6px;
    font-size: 0.8rem;
    color: var(--text);
    background: var(--bg);
  }
  .sup-summary:hover { border-color: var(--green); }
  .summary-inner { white-space: nowrap; }
  .supermarket-checks {
    position: absolute;
    top: 100%;
    left: 0;
    margin-top: 4px;
    background: var(--card);
    border: 1px solid var(--border);
    border-radius: 8px;
    padding: 6px 10px;
    z-index: 10;
    display: flex;
    flex-direction: column;
    gap: 4px;
    min-width: 150px;
    box-shadow: var(--shadow);
  }
  .sup-details { position: relative; }
  .check-label {
    display: flex;
    align-items: center;
    gap: 6px;
    font-size: 0.8rem;
    cursor: pointer;
    color: var(--text);
  }
  .check-label input { accent-color: var(--green); }
  .check-name { text-transform: capitalize; }
  .sort-bar {
    display: flex;
    align-items: center;
    gap: 6px;
  }
  .sort-label { font-size: 0.75rem; color: var(--text-secondary); white-space: nowrap; }
  .sort-btn {
    font-size: 0.75rem; padding: 2px 8px; border: 1px solid var(--border); border-radius: 4px;
    background: var(--bg); cursor: pointer; color: var(--text-secondary);
  }
  .sort-btn.active { background: var(--accent); color: #fff; border-color: var(--accent); }
  .sort-btn:hover:not(.active) { background: var(--bg-secondary); }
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
</style>
