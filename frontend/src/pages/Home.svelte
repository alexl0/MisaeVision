<script>
  import { onMount } from 'svelte'
  import { page, searchState } from '../stores.js'
  import { getStats, getOffers } from '../api.js'
  import StoreIcon from '../components/StoreIcon.svelte'
  import { formatPrice } from '../lib/utils.js'

  let { onNavigate } = $props()
  let totalProducts = $state(null)
  let offers = $state([])
  let heroQuery = $state('')

  function submitSearch(e) {
    e.preventDefault()
    const q = heroQuery.trim()
    if (!q) { page.set('search'); return }
    searchState.set({ query: q, filters: {} })
    page.set('search')
  }

  onMount(async () => {
    try {
      const data = await getStats()
      totalProducts = data.total?.products || null
    } catch (e) { /* ignore */ }
    try {
      const d = await getOffers({ limit: 4, food: true })
      offers = d.offers || []
    } catch (e) { /* ignore */ }
  })
</script>

<div class="welcome">
  <div class="hero">
    <img class="hero-img" src="/banner.jpg" alt="MisaeVision" />
    <h1>MisaeVision</h1>
    <p class="tagline">Compara precios de supermercados y ahorra</p>
    <form class="hero-search" onsubmit={submitSearch}>
      <input
        type="search"
        placeholder="Busca un producto… (ej. leche, arroz)"
        aria-label="Buscar producto"
        bind:value={heroQuery}
      />
      <button class="btn btn-primary" type="submit">Buscar</button>
    </form>
  </div>

  <div class="cards">
    <div class="card" onclick={() => page.set('search')} onkeydown={(e) => { if (e.key === 'Enter') page.set('search') }} role="button" tabindex="0">
      <span class="card-icon">🔍</span>
      <h2>Buscar productos</h2>
      <p>Encuentra cualquier producto y compara precios entre supermercados.</p>
    </div>
    <div class="card" onclick={() => page.set('cart')} onkeydown={(e) => { if (e.key === 'Enter') page.set('cart') }} role="button" tabindex="0">
      <span class="card-icon">🛒</span>
      <h2>Mi compra</h2>
      <p>Tu lista de la compra, con el total por supermercado y alternativas más baratas.</p>
    </div>
    <div class="card" onclick={() => page.set('basket')} onkeydown={(e) => { if (e.key === 'Enter') page.set('basket') }} role="button" tabindex="0">
      <span class="card-icon">🏆</span>
      <h2>La compra del mes</h2>
      <p>La misma cesta en todas las cadenas: cuál sale más barata este mes.</p>
    </div>
    <div class="card" onclick={() => page.set('offers')} onkeydown={(e) => { if (e.key === 'Enter') page.set('offers') }} role="button" tabindex="0">
      <span class="card-icon">🏷️</span>
      <h2>Ofertas</h2>
      <p>Los mejores descuentos reales de hoy, comparados con el precio habitual.</p>
    </div>
  </div>

  {#if offers.length > 0}
    <section class="teaser">
      <div class="teaser-head">
        <h2>Mejores ofertas de hoy</h2>
        <button class="btn btn-outline btn-sm" onclick={() => page.set('offers')}>Ver todas</button>
      </div>
      {#each offers as o (o.id)}
        <div class="offer-row"
             onclick={() => onNavigate?.(o)}
             onkeydown={(e) => { if (e.key === 'Enter') onNavigate?.(o) }}
             role="button" tabindex="0">
          <span class="off-name">{o.name}</span>
          <span class="off-meta"><StoreIcon name={o.supermarket || ''} /> {o.supermarket}</span>
          <span class="off-price">{formatPrice(o.price)}€</span>
          <span class="off-pct">−{Math.round(Number(o.discount) * 100)} %</span>
        </div>
      {/each}
    </section>
  {/if}

  <div class="footer">
    <p><strong>{totalProducts ? totalProducts.toLocaleString() : '…'} productos</strong> · 4+ supermercados · Código abierto</p>
    <p class="small">Los precios se actualizan a diario. Proyecto comunitario y sin ánimo de lucro.</p>
  </div>
</div>

<style>
  .welcome { max-width: 700px; margin: 0 auto; padding: 40px 16px; text-align: center; }
  .hero { margin-bottom: 40px; }
  .hero-img {
    height: 280px;
    width: auto;
    border-radius: 16px;
    margin-bottom: 12px;
    box-shadow: var(--shadow);
  }
  h1 { font-size: 2rem; margin: 0 0 4px; color: var(--green); }
  .tagline { color: var(--text-secondary); font-size: 1.05rem; margin: 0; }
  .hero-search {
    display: flex; gap: 8px; max-width: 460px; margin: 18px auto 0;
  }
  .hero-search input {
    flex: 1; min-width: 0; padding: 10px 14px; font-size: 0.95rem;
    border: 1px solid var(--border); border-radius: 10px;
    background: var(--card); color: var(--text);
  }
  .hero-search input:focus { outline: 2px solid var(--green); outline-offset: 1px; }
  .hero-search .btn { white-space: nowrap; }
  .cards { display: flex; flex-direction: column; gap: 12px; max-width: 450px; margin: 0 auto; }
  .card {
    background: var(--card);
    border-radius: 12px;
    padding: 20px 24px;
    box-shadow: var(--shadow);
    cursor: pointer;
    text-align: left;
    transition: transform 0.1s;
  }
  .card:hover { transform: translateY(-2px); }
  .card-icon { font-size: 1.5rem; }
  h2 { margin: 4px 0; font-size: 1.1rem; }
  .card p { margin: 0; color: var(--text-secondary); font-size: 0.9rem; }
  .footer { margin-top: 40px; color: var(--text-secondary); font-size: 0.9rem; }
  .small { font-size: 0.8rem; }
  .teaser {
    margin: 8px 0 28px; text-align: left; display: flex; flex-direction: column; gap: 6px;
  }
  .teaser-head { display: flex; align-items: center; justify-content: space-between; }
  .teaser-head h2 { font-size: 1rem; margin: 0; }
  .offer-row {
    display: flex; align-items: center; gap: 8px; padding: 8px 12px;
    background: var(--card); border: 1px solid var(--border);
    border-radius: 8px; cursor: pointer; font-size: 0.8rem;
  }
  .offer-row:hover { background: var(--bg-secondary); }
  .off-name { flex: 1; min-width: 0; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
  .off-meta { display: flex; align-items: center; gap: 3px; color: var(--text-secondary); font-size: 0.72rem; }
  .off-price { font-weight: 700; color: var(--green); }
  .off-pct { background: #c62828; color: #fff; border-radius: 4px; padding: 1px 6px; font-weight: 700; font-size: 0.72rem; }

  @media (max-width: 600px) {
    .welcome { padding: 16px 14px 32px; }
    .hero { margin-bottom: 24px; }
    .hero-img { height: 150px; width: 100%; object-fit: cover; }
    h1 { font-size: 1.6rem; }
    .tagline { font-size: 0.95rem; }
    .hero-search { margin-top: 14px; }
    .card { padding: 16px 18px; }
    .teaser { margin-bottom: 22px; }
  }
</style>