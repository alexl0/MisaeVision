<script>
  import { cart, page, addToCart, removeFromCart, updateQuantity, clearCart } from '../stores.js'
  import { optimizeCart } from '../api.js'

  let { onNavigate } = $props()

  let items = $derived($cart)
  let total = $derived(items.reduce((s, i) => s + (i.price || 0) * i.quantity, 0))
  let imgErrors = $state({})

  const sourceLabels = {
    mercadona_api: 'Mercadona API',
    alimerka_scraper: 'Alimerka web',
    alcampo_scraper: 'Alcampo web',
    lidl_scraper: 'Lidl web',
    lidl_vision: 'Lidl folleto',
  }

  let optimizing = $state(false)
  let optimized = $state(null)
  let optError = $state('')

  function handleImgError(id) {
    imgErrors[id] = true
  }

  async function handleOptimize() {
    optimizing = true
    optError = ''
    optimized = null
    try {
      const payload = $cart.map(i => ({ id: i.id, name: i.name, price: i.price, quantity: i.quantity }))
      const data = await optimizeCart(payload)
      optimized = data
    } catch (e) {
      optError = 'Error al optimizar'
    } finally {
      optimizing = false
    }
  }

  let originalTotal = $derived(
    optimized ? optimized.results.reduce((s, r) => s + (r.best?.price || 0) * (r.quantity || 1), 0) : 0
  )
  let savings = $derived(total > 0 ? total - originalTotal : 0)
</script>

<div class="page">
  <h1>Cesta de la compra</h1>

  {#if items.length === 0}
    <p class="empty">La cesta está vacía. Busca productos para añadirlos.</p>
    <button class="btn btn-primary" onclick={() => page.set('search')}>
      Buscar productos
    </button>
  {:else}
    <div class="items">
      {#each items as item (item.id)}
        <div class="item" onclick={() => onNavigate(item)} onkeydown={(e) => { if (e.key === 'Enter') onNavigate(item) }} role="button" tabindex="0">
          {#if item.thumbnail_url && !imgErrors[item.id]}
            <img
              class="thumb"
              src={item.thumbnail_url}
              alt=""
              loading="lazy"
              onerror={() => handleImgError(item.id)}
            />
          {/if}
          <div class="info">
            <strong>{item.name}</strong>
            <div class="meta-row">
              <span class="meta">{item.chain || item.supermarket}</span>
              <span class="source-badge">{sourceLabels[item.source] || item.source}</span>
            </div>
          </div>
          <div class="controls">
            <button class="btn btn-outline btn-sm" onclick={() => updateQuantity(item.id, item.quantity - 1)}>−</button>
            <span class="qty">{item.quantity}</span>
            <button class="btn btn-outline btn-sm" onclick={() => updateQuantity(item.id, item.quantity + 1)}>+</button>
            <span class="price">{(item.price * item.quantity).toFixed(2)}€</span>
            <button class="btn btn-danger btn-sm" onclick={() => removeFromCart(item.id)}>✕</button>
          </div>
        </div>
      {/each}
    </div>

    <div class="total">
      <strong>Total:</strong>
      <span class="total-price">{total.toFixed(2)}€</span>
    </div>

    <div class="actions">
      <button class="btn btn-primary" onclick={handleOptimize} disabled={optimizing}>
        {optimizing ? 'Optimizando…' : 'Optimizar (combinación más barata)'}
      </button>
    </div>

    {#if optError}
      <p class="error">{optError}</p>
    {/if}

    {#if optimized}
      <div class="optimization">
        <h2>Combinación óptima</h2>
        {#if savings > 0}
          <p class="savings">Ahorro: <strong>{savings.toFixed(2)}€</strong></p>
        {/if}
        <div class="opt-results">
          {#each optimized.results as r}
            {#if r.best}
              <div class="opt-row">
                <div class="opt-info">
                  <span class="opt-name">{r.name}</span>
                  <span class="meta">{r.best.supermarket} · {r.quantity}x</span>
                </div>
                <span class="opt-price">{(r.best.price * r.quantity).toFixed(2)}€</span>
                {#if r.best.supermarket !== (items.find(i => i.id === r.original_id)?.chain || items.find(i => i.id === r.original_id)?.supermarket)}
                  <span class="badge badge-promo">Cambiar</span>
                {/if}
              </div>
            {:else}
              <div class="opt-row opt-row-unmatched">
                <span class="opt-name">{r.name}</span>
                <span class="meta">Sin alternativas</span>
              </div>
            {/if}
          {/each}
        </div>
        {#if optimized.total_by_store}
          <h3>Por supermercado</h3>
          <div class="store-breakdown">
            {#each Object.entries(optimized.total_by_store) as [store, storeTotal]}
              <div class="store-row">
                <span>{store}</span>
                <span class="price">{Number(storeTotal).toFixed(2)}€</span>
              </div>
            {/each}
          </div>
        {/if}
      </div>
    {/if}

    <div class="actions" style="margin-top:12px">
      <button class="btn btn-outline btn-sm" onclick={clearCart}>Vaciar cesta</button>
      <button class="btn btn-primary" onclick={() => page.set('search')}>Seguir añadiendo</button>
    </div>
  {/if}
</div>

<style>
  h1 { margin: 0 0 16px; font-size: 1.4rem; }
  .empty { text-align: center; color: var(--text-secondary); margin: 48px 0 16px; }
  .items { display: flex; flex-direction: column; gap: 8px; }
  .item {
    display: flex;
    align-items: center;
    gap: 12px;
    background: var(--card);
    border-radius: var(--radius);
    padding: 10px 16px;
    box-shadow: var(--shadow);
  }
  .thumb {
    width: 48px;
    height: 48px;
    object-fit: contain;
    border-radius: 6px;
    flex-shrink: 0;
    background: #fff;
  }
  .info { flex: 1; min-width: 0; }
  .meta-row { margin-top: 2px; }
  .meta {
    font-size: 0.78rem;
    color: var(--text-secondary);
    margin-right: 6px;
  }
  .source-badge {
    display: inline-block;
    font-size: 0.7rem;
    color: #fff;
    background: #78909c;
    padding: 1px 6px;
    border-radius: 4px;
    font-weight: 600;
  }
  .controls { display: flex; align-items: center; gap: 8px; flex-shrink: 0; }
  .qty { font-weight: 700; min-width: 20px; text-align: center; }
  .price { font-weight: 700; color: var(--green); min-width: 60px; text-align: right; }
  .total {
    display: flex;
    justify-content: space-between;
    align-items: center;
    padding: 16px;
    margin-top: 16px;
    font-size: 1.2rem;
    background: var(--card);
    border-radius: var(--radius);
    box-shadow: var(--shadow);
  }
  .total-price { font-size: 1.4rem; color: var(--green); }
  .actions { display: flex; gap: 8px; margin-top: 12px; justify-content: center; flex-wrap: wrap; }
  .error { text-align: center; color: #d32f2f; margin-top: 8px; }
  .optimization {
    margin-top: 16px;
    padding: 16px;
    background: var(--green-light);
    border-radius: var(--radius);
  }
  .savings { font-size: 1.1rem; color: var(--green); margin: 0 0 12px; }
  .opt-results { display: flex; flex-direction: column; gap: 6px; }
  .opt-row {
    display: flex;
    align-items: center;
    gap: 10px;
    padding: 8px 12px;
    background: var(--card);
    border-radius: 8px;
  }
  .opt-row-unmatched {
    opacity: 0.5;
  }
  .opt-info { flex: 1; min-width: 0; }
  .opt-name {
    display: block;
    font-size: 0.85rem;
    font-weight: 600;
    white-space: nowrap;
    overflow: hidden;
    text-overflow: ellipsis;
  }
  .opt-price { font-weight: 700; color: var(--green); }
  h2 { font-size: 1.1rem; margin: 0 0 8px; }
  h3 { font-size: 0.95rem; margin: 12px 0 6px; }
  .store-breakdown { display: flex; flex-direction: column; gap: 4px; }
  .store-row {
    display: flex;
    justify-content: space-between;
    padding: 4px 8px;
    font-size: 0.9rem;
  }
</style>