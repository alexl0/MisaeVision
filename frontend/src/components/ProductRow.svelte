<script>
  import { formatPrice, formatUnitPrice, promoText } from '../lib/utils.js'
  import StoreIcon from './StoreIcon.svelte'
  const sourceLabels = {
    mercadona_api: 'Mercadona API',
    alimerka_scraper: 'Alimerka web',
    alcampo_scraper: 'Alcampo web',
    lidl_scraper: 'Lidl web',
    lidl_vision: 'Lidl folleto',
  }
  let { product, onNavigate = undefined, onAdd = undefined, size = 'compact', showSource = false } = $props()
  let imgError = $state(false)
  let justAdded = $state(false)
  // `is_promotion` ya viene calculado por el API con la fecha de fin; no
  // deducir una oferta de old_price > price (sería una oferta caducada).
  let isPromo = $derived(product.is_promotion === true ||
    (product.is_promotion == null && product.old_price && Number(product.old_price) > Number(product.price)))
  let promoRange = $derived(isPromo && product.promotion_end
    ? promoText(product.promotion_start, product.promotion_end)
    : null)
  let sourceLabel = $derived(showSource ? (sourceLabels[product.source] || product.source) : null)
  // Productos que la tienda ya no muestra: conservamos el último precio, pero
  // avisamos para que nadie planifique la compra con un dato viejo.
  let staleMonths = $derived.by(() => {
    const raw = product.last_seen_at
    if (!raw) return null
    const days = Math.floor((Date.now() - new Date(raw).getTime()) / 86400000)
    return days >= 60 ? Math.round(days / 30) : null
  })

  function handleAdd(e) {
    e.stopPropagation()
    onAdd(product)
    justAdded = true
    setTimeout(() => justAdded = false, 800)
  }
</script>

<div
  class="row"
  class:size-compact={size === 'compact'}
  class:size-normal={size === 'normal'}
  class:size-large={size === 'large'}
  role="button"
  tabindex="0"
  onclick={() => onNavigate?.(product)}
  onkeydown={(e) => { if (e.key === 'Enter') onNavigate?.(product) }}
>
  {#if product.thumbnail_url && !imgError}
    <img class="thumb" src={product.thumbnail_url} alt="" loading="lazy" onerror={() => imgError = true} />
  {/if}
  <div class="info">
    <span class="name">{product.name}</span>
    <span class="meta">
      {#if product.brand}
        <span class="brand">{product.brand}</span>
      {/if}
      <StoreIcon name={product.chain || product.supermarket || ''} />
      {product.chain || product.supermarket}
      {#if showSource && sourceLabel}
        <span class="source-badge">{sourceLabel}</span>
      {/if}
      {#if product.confidence != null}
        · confianza {(Number(product.confidence) * 100).toFixed(0)}%
      {/if}
      {#if product.match_group}
        <span class="group-badge">{product.match_group}</span>
      {/if}
      {#if product.unit && !product.unit_price}
        · {product.unit}
      {/if}
      {#if staleMonths}
        <span class="stale" title="La tienda no muestra este producto desde hace tiempo">
          · hace {staleMonths} {staleMonths === 1 ? 'mes' : 'meses'}
        </span>
      {/if}
    </span>
    {#if promoRange}
      <span class="promo-line">{promoRange}</span>
    {/if}
  </div>
  <div class="right">
    <div class="prices">
      {#if isPromo}
        <span class="old-price">{formatPrice(product.old_price)}€</span>
      {/if}
      {#if product.price}
        <span class="price">{formatPrice(product.price)}€</span>
      {/if}
      {#if product.unit_price && product.unit && product.is_food !== false}
        <span class="unit-price">{formatUnitPrice(product.unit_price, product.unit)}</span>
      {/if}
      {#if isPromo}
        <span class="badge badge-promo" title={promoRange || ''}>Oferta</span>
      {/if}
    </div>
  </div>
  {#if onAdd}
    <button class="btn btn-primary btn-sm add-btn" class:added={justAdded} onclick={handleAdd}>
      {justAdded ? '✓' : '+'}
    </button>
  {/if}
</div>

<style>
  .row {
    display: flex;
    align-items: center;
    gap: 10px;
    padding: 8px 12px;
    background: var(--card);
    border-radius: var(--radius);
    cursor: pointer;
    transition: transform 0.1s;
    box-shadow: var(--shadow);
  }
  .row:hover { transform: translateY(-1px); }
  .size-compact .thumb { width: 36px; height: 36px; }
  .size-normal .thumb { width: 48px; height: 48px; }
  .size-large .thumb { width: 56px; height: 56px; border-radius: 8px; }
  .thumb {
    object-fit: contain;
    border-radius: 6px;
    flex-shrink: 0;
    background: #fff;
  }
  .info {
    flex: 1;
    min-width: 0;
  }
  .name {
    display: block;
    font-size: 0.85rem;
    font-weight: 600;
    white-space: nowrap;
    overflow: hidden;
    text-overflow: ellipsis;
  }
  .promo-line {
    display: block;
    margin-top: 2px;
    font-size: 0.7rem;
    font-weight: 600;
    color: #c62828;
  }
  .meta {
    display: block;
    font-size: 0.75rem;
    color: var(--text-secondary);
    margin-top: 1px;
  }
  .brand {
    font-weight: 500;
    margin-right: 4px;
  }
  .right {
    display: flex;
    align-items: center;
    gap: 8px;
    flex-shrink: 0;
  }
  .prices {
    display: flex;
    align-items: center;
    gap: 6px;
  }
  .price {
    font-weight: 700;
    color: var(--green);
    font-size: 0.9rem;
  }
  .old-price {
    font-size: 0.85rem;
    color: #999;
    text-decoration: line-through;
  }
  .unit-price {
    font-size: 0.75rem;
    color: var(--text-secondary);
  }
  .add-btn { flex-shrink: 0; transition: transform 0.1s, background 0.15s; }
  .add-btn.added { background: var(--green-dark, #2e7d32); transform: scale(1.15); }
  .source-badge {
    display: inline-block;
    font-size: 0.7rem;
    color: #fff;
    background: #78909c;
    padding: 1px 6px;
    border-radius: 4px;
    font-weight: 600;
    vertical-align: middle;
  }
  .stale { color: #b26a00; }
  .group-badge {
    display: inline-block;
    font-size: 0.68rem;
    color: var(--green);
    background: var(--green-light);
    padding: 0 5px;
    border-radius: 3px;
    font-weight: 500;
    vertical-align: middle;
    max-width: 140px;
    overflow: hidden;
    text-overflow: ellipsis;
    white-space: nowrap;
  }
</style>
