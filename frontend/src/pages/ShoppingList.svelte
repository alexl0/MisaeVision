<script>
  import { cart, page, addToCart, removeFromCart, updateQuantity, clearCart, sharedToken, deviceName, replaceCart, lists, rememberList, forgetList } from '../stores.js'
  import { createList, getList, optimizeCart } from '../api.js'
  import { formatPrice } from '../lib/utils.js'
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

  // ── Shared list (capability token) ──────────────────────────────────────
  let shareOpen = $state(false)
  let shareLink = $state('')
  let copied = $state(false)
  let shareError = $state('')

  function linkFor(token) {
    return `${window.location.origin}/l/${token}`
  }

  // Poll the shared list every 10s while the tab is visible.
  $effect(() => {
    const token = $sharedToken
    if (!token) return
    let cancelled = false
    let failures = 0
    async function refresh() {
      try {
        const d = await getList(token)
        if (cancelled) return
        failures = 0
        rememberList(token, d.name)
        replaceCart(d.items)
      } catch (e) {
        if (cancelled) return
        if (e?.status === 404) {
          // Enlace borrado o caducado: avisar y dejar de sincronizar. Los
          // productos se quedan en local para no perder la compra.
          shareError = 'Esta lista ya no existe o ha caducado. Pide un enlace nuevo.'
          forgetList(token)
          sharedToken.set('')
          return
        }
        // Red caída: se deja de sincronizar tras varios fallos seguidos.
        failures++
        if (failures >= 5) {
          forgetList(token)
          sharedToken.set('')
        }
      }
    }
    refresh()
    const t = setInterval(() => {
      if (document.visibilityState === 'visible') refresh()
    }, 10000)
    return () => { cancelled = true; clearInterval(t) }
  })

  let activeList = $derived($lists.find(l => l.token === $sharedToken))

  // ── Optimizador: alternativas más baratas entre supermercados ───────────
  let opt = $state(null)
  let optimizing = $state(false)

  async function optimize() {
    if (optimizing || items.length === 0) return
    optimizing = true
    opt = null
    try {
      const r = await optimizeCart(items.map(i => ({
        id: i.id, quantity: i.quantity, price: i.price, name: i.name,
      })))
      opt = r
    } catch {
      opt = { error: true }
    } finally {
      optimizing = false
    }
  }

  let totalSaving = $derived.by(() => {
    if (!opt?.results) return 0
    return opt.results.reduce((s, r) => s +
      (r.best ? Math.max(0, Number(r.saving_per_item || 0)) * (r.quantity || 1) : 0), 0)
  })
  let optRows = $derived((opt?.results || []).filter(
    r => r.best && Number(r.saving_per_item || 0) > 0.01))

  async function shareList() {
    shareError = ''
    if ($sharedToken) {
      shareLink = linkFor($sharedToken)
      shareOpen = true
      return
    }
    try {
      const r = await createList({
        name: 'Mi lista',
        items: $cart.map(i => ({ product_id: i.id, quantity: i.quantity })),
      })
      if (!r.token) throw new Error(r.detail || 'error')
      rememberList(r.token, r.name)
      sharedToken.set(r.token)
      shareLink = linkFor(r.token)
      shareOpen = true
    } catch {
      shareError = 'No se pudo compartir la lista. Inténtalo de nuevo.'
    }
  }

  async function copyLink() {
    try {
      await navigator.clipboard.writeText(shareLink)
      copied = true
      setTimeout(() => copied = false, 1500)
    } catch {}
  }

  function stopSharing() {
    sharedToken.set('')
    shareOpen = false
    shareLink = ''
  }
</script>

<div class="page">
  <h1>Mi compra</h1>
  {#if $sharedToken}
    <p class="list-name">
      Lista: <strong>{activeList?.name || 'Compartida'}</strong>
      <button class="link-btn" onclick={() => page.set('lists')}>Cambiar de lista</button>
    </p>
  {/if}

  <div class="share-bar">
    <button class="btn btn-outline btn-sm" onclick={shareList}>
      🔗 {$sharedToken ? 'Ver enlace para compartir' : 'Compartir lista'}
    </button>
    <button class="btn btn-outline btn-sm" onclick={() => page.set('lists')}>Mis listas</button>
    {#if $sharedToken}<span class="sync">● Sincronizada cada 10 s</span>{/if}
  </div>

  {#if shareOpen}
    <div class="share-box">
      <p>Comparte este enlace. Quien lo abra podrá ver y editar la lista.</p>
      <div class="share-link">
        <input readonly value={shareLink} />
        <button class="btn btn-primary btn-sm" onclick={copyLink}>{copied ? '✓ Copiado' : 'Copiar'}</button>
      </div>
      <label class="device">Tu nombre (opcional):
        <input bind:value={$deviceName} placeholder="Móvil de Ana" />
      </label>
      <p class="warn">Guarda el enlace: sin él no podemos recuperar la lista.</p>
      {#if $sharedToken}
        <button class="btn btn-outline btn-sm" onclick={stopSharing}>Dejar de sincronizar</button>
      {/if}
    </div>
  {/if}
  {#if shareError}<p class="error">{shareError}</p>{/if}

  {#if items.length === 0}
    <p class="empty">Tu compra está vacía. Busca productos para añadirlos.</p>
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
            <span class="store-subtotal">{formatPrice(g.subtotal)}€</span>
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
                  {#if item.added_by}<div class="added-by">Añadido por {item.added_by}</div>{/if}
                </div>
                <div class="controls">
                  <button class="btn btn-outline btn-sm" onclick={(e) => { e.stopPropagation(); updateQuantity(item.id, item.quantity - 1) }}>−</button>
                  <span class="qty">{item.quantity}</span>
                  <button class="btn btn-outline btn-sm" onclick={(e) => { e.stopPropagation(); updateQuantity(item.id, item.quantity + 1) }}>+</button>
                  <span class="price">{formatPrice(item.price * item.quantity)}€</span>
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
              {#if item.added_by}<div class="added-by">Añadido por {item.added_by}</div>{/if}
            </div>
            <div class="controls">
              <button class="btn btn-outline btn-sm" onclick={(e) => { e.stopPropagation(); updateQuantity(item.id, item.quantity - 1) }}>−</button>
              <span class="qty">{item.quantity}</span>
              <button class="btn btn-outline btn-sm" onclick={(e) => { e.stopPropagation(); updateQuantity(item.id, item.quantity + 1) }}>+</button>
              <span class="price">{formatPrice(item.price * item.quantity)}€</span>
              <button class="btn btn-danger btn-sm" onclick={(e) => { e.stopPropagation(); removeFromCart(item.id) }}>✕</button>
            </div>
          </div>
        {/each}
      </div>
    {/if}

    <div class="total">
      <strong>Total:</strong>
      <span class="total-price">{formatPrice(total)}€</span>
    </div>

    {#if groupByStore}
      <div class="store-summary">
        {#each byStore as g}
          <div class="summary-row">
            <StoreIcon name={g.store} />
            <span>{g.store}</span>
            <span class="summary-price">{formatPrice(g.subtotal)}€</span>
          </div>
        {/each}
      </div>
    {/if}

    <div class="opt-bar">
      <button class="btn btn-outline btn-sm" onclick={optimize} disabled={optimizing}>
        {optimizing ? 'Buscando…' : '💡 Buscar más barato'}
      </button>
    </div>

    {#if opt?.error}
      <p class="error">No se pudo buscar alternativas. Inténtalo de nuevo.</p>
    {:else if opt}
      <div class="opt-box">
        {#if totalSaving > 0.01}
          <p class="opt-title">Podrías ahorrar <strong>{formatPrice(totalSaving)}€</strong></p>
          {#each optRows as r (r.original_id)}
            <div class="opt-row">
              <span class="opt-name">{r.name || 'Producto'}</span>
              <span class="opt-best">{formatPrice(r.best.price)}€ · {r.best.supermarket}</span>
              <button class="btn btn-outline btn-sm" onclick={() => onNavigate(r.best)}>Ver</button>
            </div>
          {/each}
        {:else}
          <p class="opt-title">Ya tienes los mejores precios de cada producto 🎉</p>
        {/if}
        <p class="opt-note">Solo productos equivalentes (mismo tipo y tamaño). No modifica tu compra.</p>
      </div>
    {/if}

    <div class="actions">
      <button class="btn btn-outline btn-sm" onclick={clearCart}>Vaciar lista</button>
      <button class="btn btn-primary" onclick={() => page.set('search')}>Seguir añadiendo</button>
    </div>
  {/if}
</div>

<style>
  h1 { margin: 0 0 16px; font-size: 1.4rem; }
  .list-name { margin: -10px 0 12px; font-size: 0.85rem; color: var(--text-secondary); display: flex; align-items: center; gap: 8px; flex-wrap: wrap; }
  .link-btn {
    background: none;
    border: none;
    padding: 0;
    color: var(--green);
    font-size: 0.8rem;
    cursor: pointer;
    text-decoration: underline;
  }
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
  .opt-bar { display: flex; justify-content: center; margin-top: 12px; }
  .opt-box {
    margin-top: 10px; padding: 12px 14px; background: var(--card);
    border: 1px solid var(--border); border-radius: var(--radius);
  }
  .opt-title { margin: 0 0 8px; font-size: 0.95rem; }
  .opt-row {
    display: flex; align-items: center; gap: 8px; padding: 6px 0;
    border-top: 1px solid var(--border); font-size: 0.82rem;
  }
  .opt-name { flex: 1; min-width: 0; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
  .opt-best { color: var(--green); font-weight: 600; white-space: nowrap; }
  .opt-note { margin: 8px 0 0; font-size: 0.72rem; color: var(--text-secondary); }

  .share-bar { display: flex; align-items: center; gap: 10px; margin-bottom: 12px; flex-wrap: wrap; }
  .sync { font-size: 0.75rem; color: var(--green); }
  .share-box {
    background: var(--card);
    border: 1px solid var(--border);
    border-radius: var(--radius);
    padding: 12px 14px;
    margin-bottom: 12px;
    display: flex;
    flex-direction: column;
    gap: 8px;
  }
  .share-box p { margin: 0; font-size: 0.85rem; }
  .share-link { display: flex; gap: 6px; }
  .share-link input {
    flex: 1;
    min-width: 0;
    padding: 6px 8px;
    border: 1px solid var(--border);
    border-radius: 6px;
    background: var(--bg);
    color: var(--text);
    font-size: 0.8rem;
  }
  .warn { color: var(--text-secondary); font-size: 0.78rem !important; }
  .error { color: #c62828; font-size: 0.85rem; }
  .device { font-size: 0.8rem; color: var(--text-secondary); display: flex; align-items: center; gap: 6px; }
  .device input {
    flex: 1;
    padding: 5px 8px;
    border: 1px solid var(--border);
    border-radius: 6px;
    background: var(--bg);
    color: var(--text);
  }
  .added-by { font-size: 0.7rem; color: var(--text-secondary); margin-top: 1px; }
</style>
