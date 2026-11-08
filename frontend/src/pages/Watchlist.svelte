<script>
  import { onMount } from 'svelte'
  import { watchlist, removeWatch, page } from '../stores.js'
  import { getProductsBatch } from '../api.js'
  import { formatPrice, formatUnitPrice } from '../lib/utils.js'
  import StoreIcon from '../components/StoreIcon.svelte'

  let { onNavigate } = $props()
  let currentById = $state({})
  let loading = $state(false)

  async function refresh() {
    const ids = $watchlist.map(w => w.id)
    if (ids.length === 0) { currentById = {}; return }
    loading = true
    try {
      const d = await getProductsBatch(ids)
      const map = {}
      for (const p of d.products || []) map[p.id] = p
      currentById = map
    } catch { /* ignore */ } finally { loading = false }
  }

  $effect(() => {
    // Reacciona a la watchlist y recarga los precios actuales.
    const ids = $watchlist.map(w => w.id).join(',')
    if (!ids) { currentById = {}; return }
    refresh()
  })

  onMount(refresh)
</script>

<div class="page">
  <h1>Seguimiento</h1>
  <p class="hint">
    Productos que sigues. Guardamos el precio cuando los añadiste y lo
    comparamos con el actual.
  </p>

  {#if $watchlist.length === 0}
    <p class="empty">Todavía no sigues ningún producto.</p>
    <p class="empty small">Abre un producto y pulsa “☆ Seguir precio”.</p>
    <div class="cta">
      <button class="btn btn-primary" onclick={() => page.set('search')}>Buscar productos</button>
    </div>
  {:else}
    <div class="rows">
      {#each $watchlist as w (w.id)}
        {@const cur = currentById[w.id]}
        <div class="row"
             onclick={() => onNavigate?.(cur || w)}
             onkeydown={(e) => { if (e.key === 'Enter') onNavigate?.(cur || w) }}
             role="button" tabindex="0">
          {#if w.thumbnail_url}
            <img class="thumb" src={w.thumbnail_url} alt="" loading="lazy" />
          {/if}
          <div class="info">
            <span class="name">{w.name}</span>
            <span class="meta">
              <StoreIcon name={w.supermarket || ''} /> {w.supermarket}
              {#if cur?.unit_price && cur?.is_food !== false}
                · {formatUnitPrice(cur.unit_price, cur.unit)}
              {/if}
            </span>
          </div>
          <div class="prices">
            <span class="now">{cur ? formatPrice(cur.price) + '€' : '—'}</span>
            {#if cur && w.price}
              {@const diff = Number(w.price) - Number(cur.price)}
              <span class="diff" class:down={diff > 0.005} class:up={diff < -0.005}>
                {diff > 0.005 ? '↓ ' + formatPrice(diff) + '€'
                  : diff < -0.005 ? '↑ ' + formatPrice(Math.abs(diff)) + '€' : '='}
              </span>
              <span class="since">desde {formatPrice(w.price)}€</span>
            {/if}
          </div>
          <button class="btn btn-outline btn-sm"
                  onclick={(e) => { e.stopPropagation(); removeWatch(w.id) }}>✕</button>
        </div>
      {/each}
    </div>
  {/if}
</div>

<style>
  h1 { margin: 0 0 6px; font-size: 1.4rem; }
  .hint { color: var(--text-secondary); font-size: 0.82rem; margin: 0 0 16px; }
  .empty { text-align: center; color: var(--text-secondary); margin: 40px 0 0; }
  .empty.small { font-size: 0.8rem; margin-top: 4px; }
  .cta { text-align: center; margin-top: 18px; }
  .rows { display: flex; flex-direction: column; gap: 6px; }
  .row {
    display: flex; align-items: center; gap: 10px; padding: 8px 12px;
    background: var(--card); border: 1px solid var(--border);
    border-radius: var(--radius); cursor: pointer;
  }
  .row:hover { background: var(--bg-secondary); }
  .thumb { width: 42px; height: 42px; object-fit: contain; border-radius: 6px; background: #fff; flex-shrink: 0; }
  .info { flex: 1; min-width: 0; display: flex; flex-direction: column; gap: 2px; }
  .name { font-size: 0.85rem; font-weight: 600; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
  .meta { font-size: 0.72rem; color: var(--text-secondary); display: flex; align-items: center; gap: 4px; }
  .prices { display: flex; flex-direction: column; align-items: flex-end; gap: 1px; flex-shrink: 0; }
  .now { font-weight: 700; color: var(--green); }
  .diff { font-size: 0.72rem; font-weight: 700; color: var(--text-secondary); }
  .diff.down { color: var(--green); }
  .diff.up { color: #c62828; }
  .since { font-size: 0.65rem; color: var(--text-secondary); }
</style>
