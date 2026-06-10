<script>
  import { onMount } from 'svelte'
  import { getMatchings } from '../api.js'
  import { formatUnitPrice } from '../lib/utils.js'

  let { onNavigate } = $props()

  let groups = $state([])
  let total = $state(0)
  let currentPage = $state(1)
  let loading = $state(true)
  let expanded = $state(new Set())

  let perPage = 50
  let totalPages = $derived(Math.ceil(total / perPage))

  onMount(() => fetchGroups())

  async function fetchGroups() {
    loading = true
    const data = await getMatchings(currentPage, perPage)
    groups = data.groups
    total = data.total
    loading = false
  }

  function toggle(groupId) {
    if (expanded.has(groupId)) expanded.delete(groupId)
    else expanded.add(groupId)
    expanded = new Set(expanded)
  }

  function goPage(n) {
    currentPage = n
    fetchGroups()
  }
</script>

<div class="page">
  <h1>Agrupaciones ({total})</h1>
  <p class="subtitle">Productos equivalentes detectados por el matcher</p>

  {#if loading}
    <div class="loading">Cargando...</div>
  {:else if groups.length === 0}
    <div class="empty">No hay agrupaciones todavía</div>
  {:else}
    <div class="pagination">
      <button class="btn btn-sm btn-outline" disabled={currentPage <= 1} onclick={() => goPage(currentPage - 1)}>← Anterior</button>
      <span class="page-info">Página {currentPage} de {totalPages}</span>
      <button class="btn btn-sm btn-outline" disabled={currentPage >= totalPages} onclick={() => goPage(currentPage + 1)}>Siguiente →</button>
    </div>

    <div class="groups">
      {#each groups as g}
        <div class="group">
          <div class="group-header" onclick={() => toggle(g.group_id)} onkeydown={(e) => { if (e.key === 'Enter') toggle(g.group_id) }} role="button" tabindex="0">
            <span class="arrow">{expanded.has(g.group_id) ? '▼' : '▶'}</span>
            <span class="group-name">{g.sample_name || '(sin nombre)'}</span>
            <span class="group-count">{g.product_count} productos</span>
            <span class="group-stores">{g.supermarket || ''}</span>
          </div>

          {#if expanded.has(g.group_id)}
            <div class="group-products">
              {#each g.products as p}
                <div class="product-row" onclick={() => onNavigate(p)} onkeydown={(e) => { if (e.key === 'Enter') onNavigate(p) }} role="button" tabindex="0">
                  {#if p.thumbnail_url}
                    <img class="prod-thumb" src={p.thumbnail_url} alt="" loading="lazy" onerror={(e) => e.target.style.display='none'} />
                  {/if}
                  <div class="prod-info">
                    <span class="prod-name">{p.name}</span>
                    <span class="prod-meta">
                      {p.brand ? `${p.brand} · ` : ''}{p.supermarket}{p.unit ? ` · ${p.unit}` : ''}
                    </span>
                  </div>
                  <div class="prod-prices">
                    {#if p.price}
                      <span class="price">{Number(p.price).toFixed(2)}€</span>
                    {:else}
                      <span class="price dim">—</span>
                    {/if}
                    {#if p.unit_price}
                      <span class="unit-price">{formatUnitPrice(p.unit_price, p.unit)}</span>
                    {/if}
                  </div>
                </div>
              {/each}
            </div>
          {/if}
        </div>
      {/each}
    </div>
  {/if}
</div>

<style>
  .page { padding: 16px; max-width: 900px; margin: 0 auto; }
  h1 { margin: 0 0 4px; font-size: 1.3rem; }
  .subtitle { margin: 0 0 16px; color: var(--text-secondary); font-size: 0.85rem; }
  .loading, .empty { text-align: center; padding: 40px; color: var(--text-secondary); }
  .pagination { display: flex; align-items: center; justify-content: center; gap: 12px; margin-bottom: 16px; }
  .page-info { font-size: 0.85rem; color: var(--text-secondary); }
  .groups { display: flex; flex-direction: column; gap: 4px; }
  .group { background: var(--card); border-radius: var(--radius); overflow: hidden; }
  .group-header {
    display: flex; align-items: center; gap: 8px; padding: 10px 12px;
    cursor: pointer; transition: background 0.1s;
    border-bottom: 1px solid var(--border);
  }
  .group-header:hover { background: var(--bg-secondary); }
  .arrow { font-size: 0.7rem; color: var(--text-secondary); width: 12px; }
  .group-name { flex: 1; font-weight: 600; font-size: 0.9rem; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
  .group-count { font-size: 0.8rem; color: var(--text-secondary); white-space: nowrap; }
  .group-stores { font-size: 0.75rem; color: #78909c; }
  .group-products { padding: 4px 8px 8px 32px; display: flex; flex-direction: column; gap: 2px; }
  .prod-thumb { width: 36px; height: 36px; object-fit: contain; border-radius: 6px; flex-shrink: 0; background: #fff; }
  .product-row {
    display: flex; align-items: center; justify-content: space-between;
    padding: 6px 8px; border-radius: 6px; cursor: pointer; gap: 8px;
  }
  .product-row:hover { background: var(--bg-secondary); }
  .prod-info { flex: 1; min-width: 0; }
  .prod-name { display: block; font-size: 0.85rem; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
  .prod-meta { display: block; font-size: 0.75rem; color: var(--text-secondary); margin-top: 1px; }
  .prod-prices { text-align: right; white-space: nowrap; }
  .price { font-weight: 700; color: var(--green); font-size: 0.9rem; display: block; }
  .unit-price { font-size: 0.75rem; color: var(--text-secondary); }
  .dim { color: #bbb; }
</style>