<script>
  import { cart, page } from '../stores.js'
  let { goHome } = $props()
  let cartCount = $derived($cart.reduce((a, i) => a + i.quantity, 0))
</script>

<nav>
  <button class="logo" onclick={goHome}>
    <img class="logo-img" src="/logo.jpg" alt="MisaeVision" />
    <strong>MisaeVision</strong>
  </button>
  <div class="links">
    <button class="btn btn-outline btn-sm" onclick={() => page.set('stats')}>
      Estadísticas
    </button>
    <button class="btn btn-outline btn-sm" onclick={() => page.set('matchings')}>
      Agrupaciones
    </button>
    <button class="btn btn-outline btn-sm" onclick={() => page.set('search')}>
      Buscar
    </button>
    <button class="btn btn-outline btn-sm" onclick={() => page.set('cart')}>
      Cesta {cartCount > 0 ? `(${cartCount})` : ''}
    </button>
  </div>
</nav>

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
  .links { display: flex; gap: 8px; }
</style>