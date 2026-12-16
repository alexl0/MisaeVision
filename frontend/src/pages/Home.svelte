<script>
  import { onMount } from 'svelte'
  import { page, searchState } from '../stores.js'
  import { getStats, getOffers, getBasket } from '../api.js'
  import StoreIcon from '../components/StoreIcon.svelte'
  import { formatPrice } from '../lib/utils.js'

  let { onNavigate } = $props()
  let totalProducts = $state(null)
  let offers = $state([])
  let basket = $state(null)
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
    try {
      const d = await getBasket('household')
      const win = (d.stores || []).find(x => x.store === d.winner)
      if (win) basket = { ...d, total: win.comparable_total }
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
    <div class="card" onclick={() => page.set('cart')} onkeydown={(e) => { if (e.key === 'Enter') page.set('cart') }} role="button" tabindex="0">
      <span class="card-icon">🛒</span>
      <h2>Mi compra</h2>
      <p>Tu lista, el total por supermercado y alternativas más baratas.</p>
    </div>
    <div class="card" onclick={() => page.set('watchlist')} onkeydown={(e) => { if (e.key === 'Enter') page.set('watchlist') }} role="button" tabindex="0">
      <span class="card-icon">👁️</span>
      <h2>Seguimiento</h2>
      <p>Los productos que sigues, con su precio actual y la diferencia.</p>
    </div>
  </div>

  {#if basket}
    <section class="basket-teaser"
             onclick={() => page.set('basket')}
             onkeydown={(e) => { if (e.key === 'Enter') page.set('basket') }}
             role="button" tabindex="0">
      <span class="bt-trophy">🏆</span>
      <div class="bt-text">
        <strong>La compra del mes</strong>
        <span><b>{basket.winner}</b> gana con {formatPrice(basket.total)} €</span>
        <span class="bt-sub">{basket.audience} · {basket.common_count} productos</span>
      </div>
      <span class="bt-arrow">→</span>
    </section>
  {/if}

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
    <p><strong>{totalProducts ? totalProducts.toLocaleString() : '…'} productos</strong> · 16 cadenas · Código abierto</p>
    <p class="small">
      Los precios se actualizan a diario. Proyecto comunitario y sin ánimo de lucro ·
      <a href="https://github.com/alexl0/MisaeVision" target="_blank" rel="noopener noreferrer">código en GitHub</a>
    </p>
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
  .cards {
    display: grid; grid-template-columns: 1fr 1fr; gap: 10px;
    max-width: 450px; margin: 0 auto 4px;
  }
  .card {
    background: var(--card);
    border-radius: 12px;
    padding: 14px 16px;
    box-shadow: var(--shadow);
    cursor: pointer;
    text-align: left;
    transition: transform 0.1s;
  }
  .card:hover { transform: translateY(-2px); }
  .card-icon { font-size: 1.3rem; }
  h2 { margin: 2px 0; font-size: 1rem; }
  .card p { margin: 0; color: var(--text-secondary); font-size: 0.78rem; }
  .footer { margin-top: 40px; color: var(--text-secondary); font-size: 0.9rem; }
  .small { font-size: 0.8rem; }
  .footer a { color: var(--green); font-weight: 600; text-decoration: none; }
  .footer a:hover { text-decoration: underline; }
  .basket-teaser {
    display: flex; align-items: center; gap: 12px; margin: 4px 0 18px;
    padding: 12px 16px; background: var(--card); border: 1px solid var(--green);
    border-radius: var(--radius); cursor: pointer; text-align: left;
    box-shadow: var(--shadow);
  }
  .basket-teaser:hover { background: var(--bg-secondary); }
  .bt-trophy { font-size: 1.6rem; }
  .bt-text { display: flex; flex-direction: column; gap: 1px; flex: 1; min-width: 0; }
  .bt-text strong { font-size: 0.92rem; }
  .bt-text span { font-size: 0.8rem; color: var(--text-secondary); }
  .bt-text b { color: var(--green); }
  .bt-sub { font-size: 0.7rem !important; }
  .bt-arrow { color: var(--green); font-weight: 800; }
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
    /* La imagen es vertical (832x1232): mantener la proporcion para que se
       vea la cara; nunca recortarla a una franja horizontal. */
    .hero-img { height: auto; width: auto; max-width: 100%; max-height: 240px; object-fit: contain; }
    h1 { font-size: 1.6rem; }
    .tagline { font-size: 0.95rem; }
    .hero-search { margin-top: 14px; }
    .card { padding: 12px 14px; }
    .teaser { margin-bottom: 22px; }
  }
</style>