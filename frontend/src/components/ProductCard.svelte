<script>
  let { product, onAdd, onDetail } = $props()
  let price = $derived(product.price ? `${product.price.toFixed(2)}€` : '—')
  let unitPrice = $derived(
    product.unit_price ? `${product.unit_price.toFixed(2)}€/${product.unit || 'kg'}` : ''
  )
</script>

<div class="card" onclick={() => onDetail?.(product)} onkeydown={(e) => { if (e.key === 'Enter') onDetail?.(product) }} role="button" tabindex="0">
  <div class="info">
    <h3>{product.name}</h3>
    {#if product.brand}
      <span class="brand">{product.brand}</span>
    {/if}
    <span class="supermarket">{product.supermarket}</span>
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
    justify-content: space-between;
    gap: 12px;
    background: var(--card);
    border-radius: var(--radius);
    padding: 14px 16px;
    box-shadow: var(--shadow);
    cursor: pointer;
    transition: transform 0.1s;
  }
  .card:hover { transform: translateY(-1px); }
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
  .brand, .supermarket {
    font-size: 0.8rem;
    color: var(--text-secondary);
    margin-right: 8px;
  }
  .prices { margin-top: 4px; }
  .price { font-weight: 700; color: var(--green); font-size: 1.1rem; }
  .unit-price { font-size: 0.8rem; color: var(--text-secondary); margin-left: 8px; }
  .add-btn { flex-shrink: 0; }
</style>