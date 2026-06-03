<script>
  import { cart, page, addToCart, removeFromCart, updateQuantity, clearCart } from '../stores.js'

  let items = $derived($cart)
  let total = $derived(items.reduce((s, i) => s + (i.price || 0) * i.quantity, 0))
  /** @type {Record<string, boolean>} */
  let imgErrors = $state({})

  /** @type {Record<string, string>} */
  const sourceLabels = {
    mercadona_api: 'Mercadona API',
    alimerka_scraper: 'Alimerka web',
    alcampo_scraper: 'Alcampo web',
    lidl_scraper: 'Lidl web',
    lidl_vision: 'Lidl folleto',
  }

  /** @param {string} id */
  function handleImgError(id) {
    imgErrors[id] = true
  }

  function handleDetail(product) {
    page.set('detail')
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
    <div class="items">
      {#each items as item (item.id)}
        <div class="item">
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
  .actions { display: flex; gap: 8px; margin-top: 12px; justify-content: center; }
</style>