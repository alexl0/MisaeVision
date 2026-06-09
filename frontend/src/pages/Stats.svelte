<script>
  import { onMount } from 'svelte'
  import { getStats } from '../api.js'

  let stats = $state(null)
  let collapsed = $state({})

  function toggle(storeName) {
    collapsed[storeName] = !collapsed[storeName]
  }

  onMount(async () => {
    try {
      stats = await getStats()
      stats.by_store.forEach(s => { collapsed[s.name] = true })
    } catch (e) {
      stats = { error: 'Error al cargar estadísticas' }
    }
  })
</script>

<div class="page">
  <h1>Estadísticas</h1>

  {#if !stats}
    <p class="hint">Cargando…</p>
  {:else if stats.error}
    <p class="hint">{stats.error}</p>
  {:else}
    <section class="total">
      <div class="stat-card">
        <span class="stat-value">{stats.total.products.toLocaleString()}</span>
        <span class="stat-label">Productos</span>
      </div>
      <div class="stat-card">
        <span class="stat-value">{stats.total.prices.toLocaleString()}</span>
        <span class="stat-label">Precios</span>
      </div>
      <div class="stat-card">
        <span class="stat-value">{stats.total.with_image.toLocaleString()}</span>
        <span class="stat-label">Con imagen</span>
      </div>
      <div class="stat-card">
        <span class="stat-value">{stats.total.with_url.toLocaleString()}</span>
        <span class="stat-label">Con enlace web</span>
      </div>
      <div class="stat-card">
        <span class="stat-value">{stats.total.with_brand.toLocaleString()}</span>
        <span class="stat-label">Con marca</span>
      </div>
      <div class="stat-card">
        <span class="stat-value">{stats.total.with_unit.toLocaleString()}</span>
        <span class="stat-label">Con unidad</span>
      </div>
    </section>

    <section>
      <h2>Precio por unidad (€/kg, €/l, €/ud.)</h2>
      <div class="total">
        <div class="stat-card">
          <span class="stat-value">{stats.total.unit_price_web.toLocaleString()}</span>
          <span class="stat-label">Web</span>
        </div>
        <div class="stat-card">
          <span class="stat-value">{stats.total.unit_price_calculated.toLocaleString()}</span>
          <span class="stat-label">Calculados</span>
        </div>
        <div class="stat-card dim">
          <span class="stat-value">{(stats.total.prices - stats.total.unit_price_web - stats.total.unit_price_calculated).toLocaleString()}</span>
          <span class="stat-label">Sin precio/ud.</span>
        </div>
      </div>
    </section>

    {#each stats.by_store as store}
      <section>
        <h2>{store.name}</h2>
        <div class="total">
          <div class="stat-card">
            <span class="stat-value">{store.products.toLocaleString()}</span>
            <span class="stat-label">Productos</span>
          </div>
          <div class="stat-card">
            <span class="stat-value">{store.prices.toLocaleString()}</span>
            <span class="stat-label">Precios</span>
          </div>
          <div class="stat-card">
            <span class="stat-value">{store.with_image.toLocaleString()}</span>
            <span class="stat-label">Con imagen</span>
          </div>
          <div class="stat-card">
            <span class="stat-value">{store.with_brand.toLocaleString()}</span>
            <span class="stat-label">Con marca</span>
          </div>
          <div class="stat-card">
            <span class="stat-value">{store.with_unit.toLocaleString()}</span>
            <span class="stat-label">Con unidad</span>
          </div>
        </div>
        <h3>Precio por unidad</h3>
        <div class="total">
          <div class="stat-card">
            <span class="stat-value">{store.unit_price_web.toLocaleString()}</span>
            <span class="stat-label">Web</span>
          </div>
          <div class="stat-card">
            <span class="stat-value">{store.unit_price_calculated.toLocaleString()}</span>
            <span class="stat-label">Calculados</span>
          </div>
          <div class="stat-card dim">
            <span class="stat-value">{(store.prices - store.unit_price_web - store.unit_price_calculated).toLocaleString()}</span>
            <span class="stat-label">Sin precio/ud.</span>
          </div>
        </div>
        {#if store.categories.length > 0}
          <button class="collapse-btn" onclick={() => toggle(store.name)}>
            {collapsed[store.name] ? '▶' : '▼'} {store.categories.length} categorías
          </button>
          {#if !collapsed[store.name]}
            <table class="cat-table">
              <tbody>
                {#each store.categories as cat}
                  <tr>
                    <td class="cat-name">{cat.name}</td>
                    <td class="cat-count">{cat.count}</td>
                  </tr>
                {/each}
              </tbody>
            </table>
          {/if}
        {/if}
      </section>
    {/each}
  {/if}
</div>

<style>
  .hint {
    text-align: center;
    color: var(--text-secondary);
    margin-top: 48px;
  }
  h1 {
    font-size: 1.5rem;
    margin: 0 0 20px;
    color: var(--green);
  }
  section {
    margin-bottom: 28px;
  }
  h2 {
    font-size: 1.15rem;
    margin: 0 0 12px;
    text-transform: capitalize;
    color: var(--text);
  }
  h3 {
    font-size: 0.95rem;
    margin: 16px 0 8px;
    color: var(--text-secondary);
  }
  .total {
    display: flex;
    gap: 10px;
    flex-wrap: wrap;
  }
  .stat-card {
    background: var(--card);
    border-radius: 10px;
    padding: 14px 18px;
    box-shadow: var(--shadow);
    min-width: 100px;
    text-align: center;
    flex: 1;
  }
  .stat-card.dim {
    opacity: 0.6;
  }
  .stat-value {
    display: block;
    font-size: 1.4rem;
    font-weight: 700;
    color: var(--green);
  }
  .stat-label {
    display: block;
    font-size: 0.8rem;
    color: var(--text-secondary);
    margin-top: 2px;
  }
  .cat-table {
    width: 100%;
    border-collapse: collapse;
    font-size: 0.85rem;
  }
  .cat-table tr {
    border-bottom: 1px solid var(--border);
  }
  .cat-table td {
    padding: 6px 8px;
  }
  .cat-name {
    color: var(--text);
  }
  .cat-count {
    text-align: right;
    color: var(--green);
    font-weight: 600;
  }
  .collapse-btn {
    background: none;
    border: 1px solid var(--border);
    border-radius: 6px;
    padding: 4px 12px;
    font-size: 0.85rem;
    color: var(--text-secondary);
    cursor: pointer;
    margin: 8px 0;
  }
  .collapse-btn:hover {
    border-color: var(--green);
    color: var(--green);
  }
</style>
