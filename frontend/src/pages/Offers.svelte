<script>
  import { onMount } from 'svelte'
  import { getOffers, getSupermarkets } from '../api.js'
  import StoreIcon from '../components/StoreIcon.svelte'
  import { formatPrice, formatUnitPrice } from '../lib/utils.js'

  let { onNavigate } = $props()

  let offers = $state([])
  let total = $state(0)
  let loading = $state(false)
  let loadingMore = $state(false)
  let supermarket = $state('')
  let food = $state(true)
  let supermarkets = $state([])
  const PAGE = 40

  async function load(reset = true) {
    if (reset) { loading = true; offers = []; }
    else loadingMore = true
    try {
      const d = await getOffers({
        limit: PAGE, offset: reset ? 0 : offers.length,
        supermarket, food,
      })
      const rows = d.offers || []
      offers = reset ? rows : [...offers, ...rows]
      total = d.total || 0
    } catch {
      if (reset) offers = []
    } finally {
      loading = false
      loadingMore = false
    }
  }

  onMount(async () => {
    load()
    try {
      const d = await getSupermarkets()
      supermarkets = (d.supermarkets || []).map(s => typeof s === 'string' ? { name: s } : s)
    } catch {}
  })

  function reload() { load(true) }
  function loadMore() { load(false) }

  function discountPct(o) { return Math.round(Number(o.discount || 0) * 100) }
</script>

<div class="page">
  <h1>Ofertas</h1>
  <p class="hint">
    Descuentos reales: comparamos el precio actual con el anterior y con el precio
    habitual de los últimos 90 días (así no nos cuelan subidas de precio).
  </p>

  <div class="filters">
    <select bind:value={supermarket} onchange={reload} aria-label="Supermercado">
      <option value="">Todos los supermercados</option>
      {#each supermarkets as s}
        <option value={s.name}>{s.name}</option>
      {/each}
    </select>
    <label class="food">
      <input type="checkbox" bind:checked={food} onchange={reload} />
      Solo alimentación
    </label>
    {#if total}<span class="count">{offers.length} de {total}</span>{/if}
  </div>

  {#if loading}
    <p class="state">Buscando ofertas…</p>
  {:else if offers.length === 0}
    <p class="state">No hay ofertas ahora mismo con estos filtros.</p>
  {:else}
    <div class="offers">
      {#each offers as o (o.id)}
        <div class="offer"
             onclick={() => onNavigate?.(o)}
             onkeydown={(e) => { if (e.key === 'Enter') onNavigate?.(o) }}
             role="button" tabindex="0">
          {#if o.thumbnail_url}
            <img class="thumb" src={o.thumbnail_url} alt="" loading="lazy" />
          {/if}
          <div class="info">
            <span class="name">{o.name}</span>
            <span class="meta">
              <StoreIcon name={o.supermarket || ''} /> {o.supermarket}
              {#if o.category_name}<span class="cat">· {o.category_name}</span>{/if}
            </span>
            <span class="prices">
              <span class="now">{formatPrice(o.price)}€</span>
              {#if o.reference_price}
                <span class="ref">
                  {o.reference_kind === 'hist' ? 'Habitual' : 'Antes'} {formatPrice(o.reference_price)}€
                </span>
              {/if}
              {#if o.unit_price && o.unit && o.is_food}
                <span class="unit">{formatUnitPrice(o.unit_price, o.unit)}</span>
              {/if}
            </span>
          </div>
          <div class="right">
            <span class="badge">−{discountPct(o)} %</span>
            {#if o.saving_eur}<span class="saving">ahorras {formatPrice(o.saving_eur)}€</span>{/if}
          </div>
        </div>
      {/each}
    </div>

    {#if offers.length < total}
      <div class="more">
        <button class="btn btn-primary" onclick={loadMore} disabled={loadingMore}>
          {loadingMore ? 'Cargando…' : 'Cargar más ofertas'}
        </button>
      </div>
    {/if}
  {/if}
</div>

<style>
  h1 { margin: 0 0 6px; font-size: 1.4rem; }
  .hint { color: var(--text-secondary); font-size: 0.82rem; margin: 0 0 14px; }
  .filters { display: flex; align-items: center; gap: 10px; flex-wrap: wrap; margin-bottom: 12px; }
  select {
    padding: 6px 10px; border: 1px solid var(--border); border-radius: 8px;
    background: var(--card); color: var(--text); font-size: 0.85rem;
  }
  .food { font-size: 0.82rem; color: var(--text-secondary); display: flex; align-items: center; gap: 6px; }
  .count { font-size: 0.75rem; color: var(--text-secondary); margin-left: auto; }
  .state { text-align: center; color: var(--text-secondary); margin: 48px 0; }

  .offers { display: flex; flex-direction: column; gap: 8px; }
  .offer {
    display: flex; align-items: center; gap: 12px;
    padding: 10px 14px; background: var(--card);
    border: 1px solid var(--border); border-radius: var(--radius);
    cursor: pointer; box-shadow: var(--shadow);
    transition: transform 0.1s;
  }
  .offer:hover { transform: translateY(-1px); }
  .thumb {
    width: 56px; height: 56px; object-fit: contain; border-radius: 6px;
    background: #fff; flex-shrink: 0;
  }
  .info { flex: 1; min-width: 0; display: flex; flex-direction: column; gap: 2px; }
  .name { font-size: 0.88rem; font-weight: 600; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
  .meta { font-size: 0.72rem; color: var(--text-secondary); display: flex; align-items: center; gap: 5px; }
  .cat { overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
  .prices { display: flex; align-items: baseline; gap: 8px; flex-wrap: wrap; margin-top: 2px; }
  .now { font-size: 1.05rem; font-weight: 800; color: var(--green); }
  .ref { font-size: 0.78rem; color: var(--text-secondary); text-decoration: line-through; }
  .unit { font-size: 0.75rem; color: var(--text-secondary); }
  .right { display: flex; flex-direction: column; align-items: flex-end; gap: 2px; flex-shrink: 0; }
  .badge {
    background: #c62828; color: #fff; font-weight: 800; font-size: 0.85rem;
    padding: 3px 8px; border-radius: 6px;
  }
  .saving { font-size: 0.7rem; color: var(--green); font-weight: 600; }
  .more { text-align: center; margin-top: 14px; }
</style>
