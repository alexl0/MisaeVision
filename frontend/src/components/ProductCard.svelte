<script>
  let { product, onAdd, onDetail } = $props()
  let price = $derived(product.price ? `${product.price.toFixed(2)}€` : '—')
  let unitPrice = $derived(
    product.unit_price ? `${product.unit_price.toFixed(2)}€/${product.unit || 'kg'}` : ''
  )
  let imgError = $state(false)

  /** @type {Record<string, string>} */
  const sourceLabels = {
    mercadona_api: 'Mercadona API',
    alimerka_scraper: 'Alimerka web',
    alcampo_scraper: 'Alcampo web',
    lidl_scraper: 'Lidl web',
    lidl_vision: 'Lidl folleto',
  }
  let sourceLabel = $derived(sourceLabels[product.source] || product.source)
</script>

<div class="card" onclick={() => onDetail?.(product)} onkeydown={(e) => { if (e.key === 'Enter') onDetail?.(product) }} role="button" tabindex="0">
  {#if product.thumbnail_url && !imgError}
    <img
      class="thumb"
      src={product.thumbnail_url}
      alt=""
      loading="lazy"
      onerror={() => imgError = true}
    />
  {/if}
  <div class="info">
    <h3>{product.name}</h3>
    <div class="meta-row">
      {#if product.brand}
        <span class="brand">{product.brand}</span>
      {/if}
      <span class="source">{sourceLabel}</span>
    </div>
    <div class="prices">
      <span class="price">{price}</span>
      {#if unitPrice}
        <span class="unit-price">{unitPrice}</span>
      {/if}
    </div>
  </div>
  <button class="btn btn-primary btn-sm add-btn" onclick={(e) => { e.stopPropagation(); onAdd(product) }}>
    + Añadir
  </button>
</div>

<style>
  .card {
    display: flex;
    align-items: center;
    gap: 12px;
    background: var(--card);
    border-radius: var(--radius);
    padding: 10px 16px;
    box-shadow: var(--shadow);
    cursor: pointer;
    transition: transform 0.1s;
  }
  .card:hover { transform: translateY(-1px); }
  .thumb {
    width: 56px;
    height: 56px;
    object-fit: contain;
    border-radius: 8px;
    flex-shrink: 0;
    background: #fff;
  }
  .info {
    flex: 1;
    min-width: 0;
  }
  h3 {
    margin: 0;
    font-size: 1rem;
    font-weight: 600;
    white-space: nowrap;
    overflow: hidden;
    text-overflow: ellipsis;
  }
  .meta-row { margin-top: 2px; }
  .brand {
    font-size: 0.8rem;
    color: var(--text-secondary);
    margin-right: 8px;
  }
  .source {
    display: inline-block;
    font-size: 0.7rem;
    color: #fff;
    background: #78909c;
    padding: 1px 6px;
    border-radius: 4px;
    font-weight: 600;
  }
  .prices { margin-top: 4px; }
  .price { font-weight: 700; color: var(--green); font-size: 1.1rem; }
  .unit-price { font-size: 0.8rem; color: var(--text-secondary); margin-left: 8px; }
  .add-btn { flex-shrink: 0; }
</style>