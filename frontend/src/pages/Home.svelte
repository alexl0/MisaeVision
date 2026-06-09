<script>
  import { onMount } from 'svelte'
  import { page } from '../stores.js'
  import { getStats } from '../api.js'

  let totalProducts = $state(null)

  onMount(async () => {
    try {
      const data = await getStats()
      totalProducts = data.total?.products || null
    } catch (e) { /* ignore */ }
  })
</script>

<div class="welcome">
  <div class="hero">
    <img class="hero-img" src="/banner.jpg" alt="MisaeVision" />
    <h1>MisaeVision</h1>
    <p class="tagline">Compara precios de supermercados y ahorra</p>
  </div>

  <div class="cards">
    <div class="card" onclick={() => page.set('search')} onkeydown={(e) => { if (e.key === 'Enter') page.set('search') }} role="button" tabindex="0">
      <span class="card-icon">🔍</span>
      <h2>Buscar productos</h2>
      <p>Encuentra cualquier producto y compara precios entre supermercados.</p>
    </div>
    <div class="card" onclick={() => page.set('cart')} onkeydown={(e) => { if (e.key === 'Enter') page.set('cart') }} role="button" tabindex="0">
      <span class="card-icon">🛒</span>
      <h2>Tu cesta</h2>
      <p>Añade productos y descubre la combinación más barata entre todos los supermercados.</p>
    </div>
    <div class="card" onclick={() => page.set('matchings')} onkeydown={(e) => { if (e.key === 'Enter') page.set('matchings') }} role="button" tabindex="0">
      <span class="card-icon">🔗</span>
      <h2>Agrupaciones</h2>
      <p>Productos equivalentes detectados automáticamente entre diferentes cadenas.</p>
    </div>
    <div class="card" onclick={() => page.set('stats')} onkeydown={(e) => { if (e.key === 'Enter') page.set('stats') }} role="button" tabindex="0">
      <span class="card-icon">📊</span>
      <h2>Estadísticas</h2>
      <p>Visión general de productos, precios, cobertura y calidad de los datos.</p>
    </div>
  </div>

  <div class="footer">
    <p><strong>{totalProducts ? totalProducts.toLocaleString() : '…'} productos</strong> · 4+ supermercados · Código abierto</p>
    <p class="small">Los precios se actualizan a diario. Proyecto comunitario y sin ánimo de lucro.</p>
  </div>
</div>

<style>
  .welcome { max-width: 700px; margin: 0 auto; padding: 40px 16px; text-align: center; }
  .hero { margin-bottom: 40px; }
  .hero-img {
    width: 200px;
    height: auto;
    border-radius: 16px;
    margin-bottom: 12px;
    box-shadow: var(--shadow);
  }
  h1 { font-size: 2rem; margin: 0 0 4px; color: var(--green); }
  .tagline { color: var(--text-secondary); font-size: 1.05rem; margin: 0; }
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
</style>