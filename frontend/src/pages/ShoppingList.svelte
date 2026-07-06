<script>
  import { cart, page, addToCart, removeFromCart, updateQuantity, clearCart } from '../stores.js'
  import StoreIcon from '../components/StoreIcon.svelte'

  let { onNavigate } = $props()

  let items = $derived($cart)
  let total = $derived(items.reduce((s, i) => s + (i.price || 0) * i.quantity, 0))
  let imgErrors = $state({})
  let groupByStore = $state(true)

  let byStore = $derived.by(() => {
    const groups = {}
    for (const item of items) {
      const store = item.chain || item.supermarket || 'Otro'
      if (!groups[store]) groups[store] = { store, items: [], subtotal: 0 }
      groups[store].items.push(item)
      groups[store].subtotal += (item.price || 0) * item.quantity
    }
    return Object.values(groups).sort((a, b) => b.subtotal - a.subtotal)
  })

  function handleImgError(id) {
    imgErrors[id] = true
  }
</script>

<div class="page">
  <h1>Cesta de la compra</h1>

  {#if items.length === 0}
    <p class="empty">La cesta está vacía. Busca productos para añadirlos.</p>
    <button class="btn btn-primary" onclick={() => page.set('search')}>
      Buscar productos
    </button>
  {:else}
    <div class="view-toggle">
      <span class="toggle-label">Agrupar por supermercado:</span>
      <button class="toggle-btn" class:active={groupByStore} onclick={() => groupByStore = true}>Sí</button>
      <button class="toggle-btn" class:active={!groupByStore} onclick={() => groupByStore = false}>No</button>
    </div>

    {#if groupByStore}
      {#each byStore as g}
        <div class="store-group">
          <div class="store-header">
            <StoreIcon name={g.store} />
            <span class="store-name">{g.store}</span>
            <span class="store-subtotal">{g.subtotal.toFixed(2)}€</span>
          </div>
          <div class="store-items">
            {#each g.items as item (item.id)}
              <div class="item" onclick={() => onNavigate(item)} onkeydown={(e) => { if (e.key === 'Enter') onNavigate(item) }} role="button" tabindex="0">
                {#if item.thumbnail_url && !imgErrors[item.id]}
                  <img class="thumb" src={item.thumbnail_url} alt="" loading="lazy" onerror={() => handleImgError(item.id)} />
                {/if}
                <div class="info">
                  <strong>{item.name}</strong>
                  {#if item.brand}<div class="brand">{item.brand}</div>{/if}
                </div>
                <div class="controls">
                  <button class="btn btn-outline btn-sm" onclick={(e) => { e.stopPropagation(); updateQuantity(item.id, item.quantity - 1) }}>−</button>
                  <span class="qty">{item.quantity}</span>
                  <button class="btn btn-outline btn-sm" onclick={(e) => { e.stopPropagation(); updateQuantity(item.id, item.quantity + 1) }}>+</button>
                  <span class="price">{(item.price * item.quantity).toFixed(2)}€</span>
                  <button class="btn btn-danger btn-sm" onclick={(e) => { e.stopPropagation(); removeFromCart(item.id) }}>✕</button>
                </div>
              </div>
            {/each}
          </div>
        </div>
      {/each}
    {:else}
      <div class="items">
        {#each items as item (item.id)}
          <div class="item" onclick={() => onNavigate(item)} onkeydown={(e) => { if (e.key === 'Enter') onNavigate(item) }} role="button" tabindex="0">
            {#if item.thumbnail_url && !imgErrors[item.id]}
              <img class="thumb" src={item.thumbnail_url} alt="" loading="lazy" onerror={() => handleImgError(item.id)} />
            {/if}
            <div class="info">
              <strong>{item.name}</strong>
              <div class="meta-row">
                <StoreIcon name={item.chain || item.supermarket} />
                <span class="meta">{item.chain || item.supermarket}</span>
              </div>
              {#if item.brand}<div class="brand">{item.brand}</div>{/if}
            </div>
            <div class="controls">
              <button class="btn btn-outline btn-sm" onclick={(e) => { e.stopPropagation(); updateQuantity(item.id, item.quantity - 1) }}>−</button>
              <span class="qty">{item.quantity}</span>
              <button class="btn btn-outline btn-sm" onclick={(e) => { e.stopPropagation(); updateQuantity(item.id, item.quantity + 1) }}>+</button>
              <span class="price">{(item.price * item.quantity).toFixed(2)}€</span>
              <button class="btn btn-danger btn-sm" onclick={(e) => { e.stopPropagation(); removeFromCart(item.id) }}>✕</button>
            </div>
          </div>
        {/each}
      </div>
    {/if}

    <div class="total">
      <strong>Total:</strong>
      <span class="total-price">{total.toFixed(2)}€</span>
    </div>

    {#if groupByStore}
      <div class="store-summary">
        {#each byStore as g}
          <div class="summary-row">
            <StoreIcon name={g.store} />
            <span>{g.store}</span>
            <span class="summary-price">{g.subtotal.toFixed(2)}€</span>
          </div>
        {/each}
      </div>
    {/if}

    <div class="actions">
      <button class="btn btn-outline btn-sm" onclick={clearCart}>Vaciar cesta</button>
      <button class="btn btn-primary" onclick={() => page.set('search')}>Seguir añadiendo</button>
    </div>
  {/if}
</div>

<style>
  h1 { margin: 0 0 16px; font-size: 1.4rem; }
  .empty { text-align: center; color: var(--text-secondary); margin: 48px 0 16px; }

  .view-toggle {
    display: flex;
    align-items: center;
    gap: 8px;
    margin-bottom: 12px;
    font-size: 0.85rem;
  }
  .toggle-label { color: var(--text-secondary); }
  .toggle-btn {
    padding: 3px 12px;
    border: 1px solid var(--border);
    border-radius: 6px;
    background: var(--bg);
    cursor: pointer;
    font-size: 0.8rem;
    color: var(--text-secondary);
  }
  .toggle-btn.active { background: var(--green); color: #fff; border-color: var(--green); }

  .store-group {
    margin-bottom: 12px;
    background: var(--card);
    border-radius: var(--radius);
    border: 1px solid var(--border);
    overflow: hidden;
  }
  .store-header {
    display: flex;
    align-items: center;
    gap: 8px;
    padding: 10px 14px;
    background: var(--bg-secondary);
    font-weight: 600;
    font-size: 0.9rem;
  }
  .store-name { flex: 1; }
  .store-subtotal { color: var(--green); }
  .store-items { padding: 4px 0; }

  .items { display: flex; flex-direction: column; gap: 6px; }
  .item {
    display: flex;
    align-items: center;
    gap: 10px;
    padding: 8px 14px;
    cursor: pointer;
    transition: background 0.1s;
  }
  .item:hover { background: var(--bg-secondary); }
  .thumb {
    width: 40px;
    height: 40px;
    object-fit: contain;
    border-radius: 4px;
    flex-shrink: 0;
    background: #fff;
  }
  .info { flex: 1; min-width: 0; }
  .info strong { font-size: 0.85rem; display: block; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
  .meta-row { display: flex; align-items: center; gap: 4px; margin-top: 2px; }
  .meta { font-size: 0.75rem; color: var(--text-secondary); }
  .brand { font-size: 0.72rem; color: var(--text-secondary); margin-top: 1px; }
  .controls { display: flex; align-items: center; gap: 6px; flex-shrink: 0; }
  .qty { font-weight: 700; min-width: 18px; text-align: center; font-size: 0.85rem; }
  .price { font-weight: 700; color: var(--green); min-width: 55px; text-align: right; font-size: 0.85rem; }
  .total {
    display: flex;
    justify-content: space-between;
    align-items: center;
    padding: 14px 16px;
    margin-top: 12px;
    font-size: 1.15rem;
    background: var(--card);
    border-radius: var(--radius);
    box-shadow: var(--shadow);
  }
  .total-price { font-size: 1.3rem; color: var(--green); }

  .store-summary {
    margin-top: 8px;
    display: flex;
    flex-direction: column;
    gap: 4px;
    padding: 10px 14px;
    background: var(--card);
    border-radius: var(--radius);
    border: 1px solid var(--border);
  }
  .summary-row {
    display: flex;
    align-items: center;
    gap: 8px;
    font-size: 0.85rem;
  }
  .summary-price { margin-left: auto; font-weight: 600; color: var(--green); }

  .actions { display: flex; gap: 8px; margin-top: 12px; justify-content: center; flex-wrap: wrap; }
</style>
