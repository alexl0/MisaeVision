<script>
  import { cart, page } from '../stores.js'
  let { goHome } = $props()
  let cartCount = $derived($cart.reduce((a, i) => a + i.quantity, 0))
  let menuOpen = $state(false)

  function navigate(p) {
    page.set(p)
    menuOpen = false
  }
</script>

<nav>
  <button class="logo" onclick={goHome}>
    <img class="logo-img" src="/logo.jpg" alt="MisaeVision" />
    <strong>MisaeVision</strong>
  </button>
  <div class="links">
    <button class="btn btn-outline btn-sm" onclick={() => page.set('search')}>Buscar</button>
    <button class="btn btn-outline btn-sm" onclick={() => page.set('offers')}>Ofertas</button>
    <button class="btn btn-outline btn-sm" onclick={() => page.set('basket')}>Compra del mes</button>
    <button class="btn btn-outline btn-sm" onclick={() => page.set('watchlist')}>Seguimiento</button>
    <button class="btn btn-outline btn-sm" onclick={() => page.set('cart')}>
      Mi compra {cartCount > 0 ? `(${cartCount})` : ''}
    </button>
    <details class="more">
      <summary class="btn btn-outline btn-sm">Más</summary>
      <div class="more-menu">
        <button class="btn btn-outline btn-sm" onclick={() => page.set('matchings')}>Agrupaciones</button>
        <button class="btn btn-outline btn-sm" onclick={() => page.set('stats')}>Estadísticas</button>
      </div>
    </details>
  </div>
  <button class="hamburger" onclick={() => menuOpen = !menuOpen} aria-label="Menú">
    <span class="ham-line"></span>
    <span class="ham-line"></span>
    <span class="ham-line"></span>
  </button>
</nav>

{#if menuOpen}
  <!-- svelte-ignore a11y_click_events_have_key_events a11y_no_static_element_interactions -->
  <div class="mobile-menu" onclick={() => menuOpen = false} onkeydown={(e) => { if (e.key === 'Escape') menuOpen = false }} role="menu" aria-label="Menú de navegación" tabindex="-1">
    <button class="btn btn-outline btn-sm" onclick={() => navigate('search')}>Buscar</button>
    <button class="btn btn-outline btn-sm" onclick={() => navigate('offers')}>Ofertas</button>
    <button class="btn btn-outline btn-sm" onclick={() => navigate('basket')}>Compra del mes</button>
    <button class="btn btn-outline btn-sm" onclick={() => navigate('watchlist')}>Seguimiento</button>
    <button class="btn btn-outline btn-sm" onclick={() => navigate('cart')}>Mi compra {cartCount > 0 ? `(${cartCount})` : ''}</button>
    <button class="btn btn-outline btn-sm" onclick={() => navigate('matchings')}>Agrupaciones</button>
    <button class="btn btn-outline btn-sm" onclick={() => navigate('stats')}>Estadísticas</button>
  </div>
{/if}

<style>
  nav {
    display: flex;
    align-items: center;
    justify-content: space-between;
    padding: 12px 16px;
    background: var(--card);
    border-bottom: 1px solid var(--border);
    position: sticky;
    top: 0;
    z-index: 100;
  }
  .logo {
    display: flex;
    align-items: center;
    gap: 8px;
    cursor: pointer;
    color: var(--text);
    background: none;
    border: none;
    padding: 0;
  }
  .logo-img {
    width: 36px;
    height: 36px;
    border-radius: 8px;
    object-fit: contain;
  }
  .links { display: flex; gap: 8px; align-items: center; }
  .more { position: relative; }
  .more summary { list-style: none; cursor: pointer; }
  .more summary::-webkit-details-marker { display: none; }
  .more-menu {
    position: absolute; right: 0; top: calc(100% + 6px); z-index: 110;
    display: flex; flex-direction: column; gap: 6px;
    background: var(--card); border: 1px solid var(--border);
    border-radius: 8px; padding: 8px; box-shadow: var(--shadow);
  }
  .more-menu .btn { white-space: nowrap; text-align: left; }
  .hamburger {
    display: none;
    flex-direction: column;
    gap: 4px;
    background: none;
    border: none;
    cursor: pointer;
    padding: 4px;
  }
  .ham-line {
    display: block;
    width: 22px;
    height: 2.5px;
    background: var(--text);
    border-radius: 2px;
  }
  .mobile-menu {
    display: none;
    position: fixed;
    top: 61px;
    left: 0;
    right: 0;
    background: var(--card);
    border-bottom: 1px solid var(--border);
    padding: 8px 16px 12px;
    z-index: 99;
    box-shadow: var(--shadow);
  }
  .mobile-menu .btn {
    display: block;
    width: 100%;
    text-align: left;
  }
  @media (max-width: 600px) {
    .links { display: none; }
    .hamburger { display: flex; }
    .mobile-menu { display: flex; flex-direction: column; gap: 6px; }
  }
</style>