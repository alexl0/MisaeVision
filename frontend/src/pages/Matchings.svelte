<script>
  import { onMount } from 'svelte'
  import { get } from 'svelte/store'
  import { getMatchings, getMatchingsStats, getSupermarkets } from '../api.js'
  import { matchingsState } from '../stores.js'
  import FilterBar from '../components/FilterBar.svelte'
  import ProductRow from '../components/ProductRow.svelte'
  import StoreIcon from '../components/StoreIcon.svelte'

  let { onNavigate } = $props()

  let groups = $state([])
  let total = $state(0)
  let currentPage = $state(1)
  let loading = $state(true)
  let expanded = $state(new Set())
  let stats = $state(null)
  let supermarkets = $state([])

  let perPage = 50
  let totalPages = $derived(Math.ceil(total / perPage))

  let searchQ = $state('')
  let searchBy = $state('group')
  let sortProductsBy = $state('unit_price')
  let sortProductsAsc = $state(true)

  let filters = $state({
    q: '', supermarkets: [], sort_by: 'unit_price', sort_order: 'asc', brand: '', group: '',
  })

  onMount(async () => {
    const saved = get(matchingsState)
    if (saved.page > 1) currentPage = saved.page
    if (saved.query) { searchQ = saved.query; filters.q = saved.query }
    if (saved.searchBy) searchBy = saved.searchBy
    if (saved.group) filters.group = saved.group
    try {
      const data = await getSupermarkets()
      supermarkets = (data.supermarkets || []).map(s => typeof s === 'string' ? { name: s, count: 0 } : s)
    } catch { /* ignore */ }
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
    const q = filters.group || filters.q
    const data = await getMatchings(currentPage, perPage, { q, searchBy })
    groups = data.groups
    total = data.total
    loading = false
  }

  function saveState() {
    matchingsState.set({ page: currentPage, query: searchQ, searchBy, group: filters.group })
  }

  function handleFilterChange(newFilters) {
    filters = newFilters
    searchQ = filters.group || filters.q
    searchBy = filters.group ? 'group' : searchBy
    currentPage = 1
    saveState()
    fetchGroups()
  }

  function handleNavigate(product) {
    saveState()
    onNavigate(product)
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

  function changeSearchBy(v) {
    searchBy = v
    searchQ = filters.q
    currentPage = 1
    saveState()
    fetchGroups()
  }
</script>

<div class="page">
  <h1>Agrupaciones</h1>
  <p class="subtitle">Productos equivalentes agrupados por tipo (LLM)</p>

  <div class="controls">
    <div class="controls-row">
      <select class="search-mode" bind:value={searchBy} onchange={() => changeSearchBy(searchBy)}>
        <option value="product">Buscar por: nombre de producto</option>
        <option value="group">Buscar por: tipo de producto</option>
      </select>
      <FilterBar {supermarkets} bind:filters onChange={handleFilterChange} />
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
            <span class="group-stores">
              {#each (g.supermarkets || '').split(',').filter(Boolean) as s}
                <StoreIcon name={s.trim()} />
              {/each}
            </span>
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
                <ProductRow product={p} onNavigate={handleNavigate} size="compact" />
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
  .group-stores { display: flex; gap: 3px; flex-wrap: wrap; align-items: center; }

  .group-products { padding: 4px 8px 8px 32px; display: flex; flex-direction: column; gap: 2px; }
  .sort-bar { display: flex; align-items: center; gap: 6px; padding: 4px 8px; margin-bottom: 4px; }
  .sort-label { font-size: 0.75rem; color: var(--text-secondary); }
  .sort-btn {
    font-size: 0.75rem; padding: 2px 8px; border: 1px solid var(--border); border-radius: 4px;
    background: var(--bg); cursor: pointer; color: var(--text-secondary);
  }
  .sort-btn.active { background: var(--green); color: #fff; border-color: var(--green); }
  .sort-btn:hover:not(.active) { background: var(--bg-secondary); }
  .search-mode {
    padding: 4px 8px; border: 1px solid var(--border); border-radius: 6px;
    background: var(--bg); font-size: 0.8rem; color: var(--text);
  }
</style>
