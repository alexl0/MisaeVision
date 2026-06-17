<script>
  import { formatUnitPrice, formatPrice, pct } from '../lib/utils.js'
  import { onMount } from 'svelte'
  import { getProduct } from '../api.js'
  import { addToCart } from '../stores.js'

  let { onBack, onNavigate, productId } = $props()
  let data = $state(null)
  let imgError = $state(false)
  let showPreview = $state(false)

  onMount(async () => {
    try {
      data = /** @type {any} */ (await getProduct(productId))
    } catch (e) {
      data = /** @type {any} */ ({ error: 'Error al cargar producto' })
    }
  })

  let product = $derived(data?.product)
  let prices = $derived(data?.prices || [])
  let matches = $derived(data?.matches || [])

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

      {#if matches.length > 0}
        <h2>Recomendados en otros supermercados (por €/kg)</h2>
        <div class="matches">
          {#each matches as m}
            <div class="match-row" onclick={() => onNavigate(m)} onkeydown={(e) => { if (e.key === 'Enter') onNavigate(m) }} role="button" tabindex="0">
              {#if m.thumbnail_url}
                <img class="match-thumb" src={m.thumbnail_url} alt="" loading="lazy" onerror={(e) => e.target.style.display='none'} />
              {/if}
              <div class="match-info">
                <span class="match-name">{m.name}</span>
                <span class="meta">{m.chain || m.supermarket} {#if m.confidence != null}· confianza {pct(m.confidence)}{/if}</span>
              </div>
              <span class="price">{Number(m.price).toFixed(2)}€</span>
              {#if m.unit_price}
                <span class="unit-price">{formatUnitPrice(m.unit_price, m.unit)}</span>
              {/if}
              <button class="btn btn-sm btn-outline" onclick={(e) => { e.stopPropagation(); addToCart(m) }}>+</button>
            </div>
          {/each}
        </div>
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
  .meta-row { margin-bottom: 4px; }
  .meta {
    display: inline-block;
    color: var(--text-secondary);
    font-size: 0.85rem;
    margin-right: 8px;
  }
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
  .match-row {
    display: flex;
    align-items: center;
    gap: 10px;
    padding: 8px 12px;
    background: var(--card);
    border-radius: 8px;
    box-shadow: var(--shadow);
    cursor: pointer;
    transition: transform 0.1s;
  }
  .match-row:hover { transform: translateY(-1px); }
  .match-thumb { width: 36px; height: 36px; object-fit: contain; border-radius: 6px; flex-shrink: 0; background: #fff; }
  .match-info { flex: 1; min-width: 0; }
  .match-name {
    display: block;
    font-size: 0.85rem;
    font-weight: 600;
    white-space: nowrap;
    overflow: hidden;
    text-overflow: ellipsis;
  }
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