<script>
  import { formatUnitPrice } from '../lib/utils.js'
  let { product, onAdd, onDetail } = $props()
  let price = $derived(product.price ? `${product.price.toFixed(2)}€` : '—')
  let unitPrice = $derived(formatUnitPrice(product.unit_price, product.unit))
  let imgError = $state(false)
  let isPromo = $derived(product.old_price && product.old_price > product.price)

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
      {#if product.source_url}
        <a class="source-link" href={product.source_url} target="_blank" rel="noopener" onclick={(e) => e.stopPropagation()}>🔗</a>
      {/if}
    </div>
    <div class="prices">
      {#if isPromo}
        <span class="old-price">{Number(product.old_price).toFixed(2)}€</span>
      {/if}
      <span class="price">{price}</span>
      {#if unitPrice}
        <span class="unit-price">{unitPrice}</span>
      {/if}
      {#if isPromo}
        <span class="badge badge-promo">Oferta</span>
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
  .meta-row { margin-top: 2px; display: flex; align-items: center; gap: 6px; }
  .brand {
    font-size: 0.8rem;
    color: var(--text-secondary);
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
  .source-link { font-size: 0.75rem; text-decoration: none; }
  .prices { margin-top: 4px; display: flex; align-items: center; gap: 6px; flex-wrap: wrap; }
  .price { font-weight: 700; color: var(--green); font-size: 1.1rem; }
  .old-price { font-size: 0.85rem; color: #999; text-decoration: line-through; }
  .unit-price { font-size: 0.8rem; color: var(--text-secondary); }
  .add-btn { flex-shrink: 0; }
</style>