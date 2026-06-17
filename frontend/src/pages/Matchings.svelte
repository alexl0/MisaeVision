<script>
  import { onMount } from 'svelte'
  import { get } from 'svelte/store'
  import { getMatchings, getMatchingsStats } from '../api.js'
  import { formatUnitPrice } from '../lib/utils.js'
  import { matchingsState } from '../stores.js'

  let { onNavigate } = $props()

  let groups = $state([])
  let total = $state(0)
  let currentPage = $state(1)
  let loading = $state(true)
  let expanded = $state(new Set())
  let stats = $state(null)

  let perPage = 50
  let totalPages = $derived(Math.ceil(total / perPage))

  let searchQ = $state('')
  let searchInput = $state('')
  let sortProductsBy = $state('unit_price')
  let sortProductsAsc = $state(true)

  onMount(() => {
    const saved = get(matchingsState)
    if (saved.page > 1) currentPage = saved.page
    if (saved.query) { searchQ = saved.query; searchInput = saved.query }
    fetchStats()
    fetchGroups()
  })

  async function fetchStats() {
    stats = await getMatchingsStats()
  }

  async function fetchGroups() {
    loading = true
    expanded = new Set()
    groups = []
    const data = await getMatchings(currentPage, perPage, { q: searchQ })
    groups = data.groups
    total = data.total
    loading = false
  }

  function saveState() {
    matchingsState.set({ page: currentPage, query: searchQ })
  }

  function doSearch() {
    searchQ = searchInput
    currentPage = 1
    fetchGroups()
  }

  function sortProducts(products) {
    const sorted = [...products]
    if (sortProductsBy === 'unit_price') {
      sorted.sort((a, b) => {
        const va = Number(a.unit_price || 999999)
        const vb = Number(b.unit_price || 999999)
        return sortProductsAsc ? va - vb : vb - va
      })
    } else if (sortProductsBy === 'price') {
      sorted.sort((a, b) => {
        const va = Number(a.price || 999999)
        const vb = Number(b.price || 999999)
        return sortProductsAsc ? va - vb : vb - va
      })
    }
    return sorted
  }

  function toggle(groupId) {
    if (expanded.has(groupId)) expanded.delete(groupId)
    else expanded.add(groupId)
    expanded = new Set(expanded)
  }

  function goPage(n) {
    currentPage = n
    saveState()
    fetchGroups()
  }
</script>

<div class="page">
  <h1>Agrupaciones</h1>
  <p class="subtitle">Productos equivalentes agrupados por tipo (LLM)</p>

  <div class="controls">
    <div class="controls-row">
      <input class="search-input" type="search" placeholder="Buscar agrupación…" bind:value={searchInput} onkeydown={(e) => { if (e.key === 'Enter') doSearch() }} />
      <button class="btn btn-sm btn-outline" onclick={doSearch}>Buscar</button>

      {#if stats}
        <span class="stat-count">
          {stats.total_groups} grupos
          · {stats.multi_groups} multi-producto
          · media {stats.avg_group_size} prods
        </span>
      {/if}
    </div>
  </div>

  {#if loading}
    <div class="loading">Cargando...</div>
  {:else if groups.length === 0}
    <div class="empty">No hay agrupaciones</div>
  {:else}
    <div class="pagination">
      <button class="btn btn-sm btn-outline" disabled={currentPage <= 1} onclick={() => goPage(currentPage - 1)}>← Anterior</button>
      <span class="page-info">{total} grupos · Página {currentPage} de {totalPages}</span>
      <button class="btn btn-sm btn-outline" disabled={currentPage >= totalPages} onclick={() => goPage(currentPage + 1)}>Siguiente →</button>
    </div>

    <div class="groups">
      {#each groups as g}
        <div class="group" class:expanded={expanded.has(g.group_name)}>
          <div class="group-header" onclick={() => toggle(g.group_name)} onkeydown={(e) => { if (e.key === 'Enter') toggle(g.group_name) }} role="button" tabindex="0">
            <span class="arrow">{expanded.has(g.group_name) ? '▼' : '▶'}</span>
            <span class="group-name">{g.group_name}</span>
            <span class="group-count">{g.product_count} prods</span>
            <span class="group-stores">{g.supermarkets || ''}</span>
          </div>

          {#if expanded.has(g.group_name)}
            <div class="group-products">
              <div class="sort-bar">
                <span class="sort-label">Ordenar:</span>
                <button class="sort-btn" class:active={sortProductsBy === 'unit_price'} onclick={() => { sortProductsBy = 'unit_price'; sortProductsAsc = !sortProductsAsc }}>
                  €/kg {sortProductsBy === 'unit_price' ? (sortProductsAsc ? '↑' : '↓') : ''}
                </button>
                <button class="sort-btn" class:active={sortProductsBy === 'price'} onclick={() => { sortProductsBy = 'price'; sortProductsAsc = !sortProductsAsc }}>
                  Precio {sortProductsBy === 'price' ? (sortProductsAsc ? '↑' : '↓') : ''}
                </button>
              </div>
              {#each sortProducts(g.products) as p}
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
                  <div class="prod-right">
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
  .page { padding: 16px; max-width: 960px; margin: 0 auto; }
  h1 { margin: 0 0 4px; font-size: 1.3rem; }
  .subtitle { margin: 0 0 12px; color: var(--text-secondary); font-size: 0.85rem; }

  .controls { display: flex; flex-direction: column; gap: 8px; margin-bottom: 12px; }

  .controls-row {
    display: flex; align-items: center; gap: 12px; flex-wrap: wrap;
    padding: 8px 12px; background: var(--card); border-radius: 8px; border: 1px solid var(--border);
  }
  .stat-count { margin-left: auto; font-size: 0.8rem; color: var(--text-secondary); white-space: nowrap; }

  .loading, .empty { text-align: center; padding: 40px; color: var(--text-secondary); }

  .pagination { display: flex; align-items: center; justify-content: center; gap: 12px; margin-bottom: 12px; }
  .page-info { font-size: 0.85rem; color: var(--text-secondary); }

  .groups { display: flex; flex-direction: column; gap: 4px; }
  .group { background: var(--card); border-radius: var(--radius); overflow: hidden; border: 1px solid var(--border); }
  .group.expanded { border-color: var(--accent); }

  .group-header {
    display: flex; align-items: center; gap: 8px; padding: 10px 12px;
    cursor: pointer; transition: background 0.1s;
  }
  .group-header:hover { background: var(--bg-secondary); }
  .arrow { font-size: 0.7rem; color: var(--text-secondary); width: 12px; flex-shrink: 0; }
  .group-name { flex: 1; font-weight: 600; font-size: 0.9rem; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
  .group-count { font-size: 0.8rem; color: var(--text-secondary); white-space: nowrap; }
  .group-stores { font-size: 0.75rem; color: #78909c; max-width: 100px; overflow: hidden; text-overflow: ellipsis; }

  .group-products { padding: 4px 8px 8px 32px; display: flex; flex-direction: column; gap: 2px; }
  .sort-bar { display: flex; align-items: center; gap: 6px; padding: 4px 8px; margin-bottom: 4px; }
  .sort-label { font-size: 0.75rem; color: var(--text-secondary); }
  .sort-btn {
    font-size: 0.75rem; padding: 2px 8px; border: 1px solid var(--border); border-radius: 4px;
    background: var(--bg); cursor: pointer; color: var(--text-secondary);
  }
  .sort-btn.active { background: var(--accent); color: #fff; border-color: var(--accent); }
  .sort-btn:hover:not(.active) { background: var(--bg-secondary); }
  .search-input {
    flex: 1; min-width: 120px; padding: 4px 8px; border: 1px solid var(--border);
    border-radius: 6px; background: var(--bg); font-size: 0.8rem;
  }
  .prod-thumb { width: 36px; height: 36px; object-fit: contain; border-radius: 6px; flex-shrink: 0; background: #fff; }

  .product-row {
    display: flex; align-items: center; justify-content: space-between;
    padding: 6px 8px; border-radius: 6px; cursor: pointer; gap: 8px;
  }
  .product-row:hover { background: var(--bg-secondary); }
  .prod-info { flex: 1; min-width: 0; }
  .prod-name { display: block; font-size: 0.85rem; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
  .prod-meta { display: block; font-size: 0.75rem; color: var(--text-secondary); margin-top: 1px; }

  .prod-right { display: flex; align-items: center; gap: 8px; }
  .prod-prices { text-align: right; white-space: nowrap; }
  .price { font-weight: 700; color: var(--green); font-size: 0.9rem; display: block; }
  .unit-price { font-size: 0.75rem; color: var(--text-secondary); }
  .dim { color: #bbb; }
</style>
