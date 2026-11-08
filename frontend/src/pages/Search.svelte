<script>
  import { onMount } from 'svelte'
  import { get } from 'svelte/store'
  import { search, getSupermarkets, getCategories } from '../api.js'
  import { addToCart, searchState, searchCache, recentSearches, addRecentSearch, clearRecentSearches, page } from '../stores.js'
  import FilterBar from '../components/FilterBar.svelte'
  import ProductRow from '../components/ProductRow.svelte'
  import CategoryNode from '../components/CategoryNode.svelte'

  let { onNavigate } = $props()
  let results = $state([])
  let loading = $state(false)
  let loadingMore = $state(false)
  let hasSearched = $state(false)
  let totalCount = $state(0)
  let hasMore = $derived(results.length < totalCount)

  let supermarkets = $state([])
  let filters = $state({
    q: '', supermarkets: [], sort_by: 'unit_price', sort_order: 'asc', brand: '', group: '',
  })
  let selectedCategoryId = $state('')
  let categoryTree = $state([])

  onMount(async () => {
    try {
      const data = await getSupermarkets()
      supermarkets = (data.supermarkets || []).map(s => typeof s === 'string' ? { name: s, count: 0 } : s)
    } catch (e) { /* ignore */ }
    const saved = get(searchState)
    if (saved.query || saved.filters?.supermarkets?.length || saved.filters?.brand || saved.filters?.group) {
      filters = {
        q: saved.query || '',
        supermarkets: saved.filters.supermarkets || [],
        sort_by: saved.filters.sort_by || 'unit_price',
        sort_order: saved.filters.order || 'asc',
        brand: saved.filters.brand || '',
        group: saved.filters.group || '',
      }
      selectedCategoryId = saved.filters.category_id || ''
      if (filters.supermarkets.length === 1) loadCategories(filters.supermarkets[0])
      doSearch(filters.q)
    }
  })

  function onDetail(product) {
    searchState.set({ query: filters.q, filters: { supermarkets: filters.supermarkets, brand: filters.brand, group: filters.group, sort_by: filters.sort_by, order: filters.sort_order, category_id: selectedCategoryId } })
    onNavigate(product)
  }

  function cacheKey() {
    return JSON.stringify({ ...filters, category_id: selectedCategoryId, group: filters.group || '' })
  }

  function hasActive() {
    return filters.q || filters.supermarkets.length > 0 || filters.brand || filters.group || !!selectedCategoryId
  }

  async function doSearch(q) {
    filters.q = q
    if (!q && filters.supermarkets.length === 0 && !filters.brand && !filters.group && !selectedCategoryId) {
      results = []; hasSearched = false; totalCount = 0
      return
    }
    loading = true
    try {
      const key = cacheKey()
      const cache = get(searchCache)
      if (cache[key]) {
        results = cache[key].results
        totalCount = cache[key].total
      } else {
        const data = await search(q, {
          supermarkets: filters.supermarkets.length > 0 ? filters.supermarkets : undefined,
          brand: filters.brand || undefined,
          group: filters.group || undefined,
          category_id: selectedCategoryId || undefined,
          sort_by: filters.sort_by,
          order: filters.sort_order,
          offset: 0,
        })
        results = data.results || []
        totalCount = data.total || 0
        searchCache.update(c => ({ ...c, [key]: { results, total: totalCount } }))
      }
      hasSearched = true
      if (q && q.trim().length >= 2) addRecentSearch(q)
    } catch (e) {
      results = []
    } finally {
      loading = false
    }
  }

  async function loadMore() {
    loadingMore = true
    try {
      const data = await search(filters.q, {
        supermarkets: filters.supermarkets.length > 0 ? filters.supermarkets : undefined,
        brand: filters.brand || undefined,
        group: filters.group || undefined,
        category_id: selectedCategoryId || undefined,
        sort_by: filters.sort_by,
        order: filters.sort_order,
        offset: results.length,
      })
      results = [...results, ...(data.results || [])]
    } catch (e) { /* ignore */ }
    finally { loadingMore = false }
  }

  function handleFilterChange(newFilters) {
    filters = newFilters
    if (filters.supermarkets.length !== 1) {
      categoryTree = []; selectedCategoryId = ''
    } else if (categoryTree.length === 0) {
      loadCategories(filters.supermarkets[0])
    }
    doSearch(filters.q)
  }

  async function loadCategories(sup) {
    try {
      const data = await getCategories(sup)
      categoryTree = data.categories || []
    } catch (e) {
      categoryTree = []
    }
  }

  function selectCategory(node) {
    selectedCategoryId = selectedCategoryId === node.id ? '' : node.id
    doSearch(filters.q)
  }
</script>

<div class="page">
  <FilterBar {supermarkets} bind:filters showBrand={true} showGroup={true} onChange={handleFilterChange} />

  {#if filters.supermarkets.length === 1}
    <details class="cat-details" open>
      <summary class="cat-summary-header">
        <div class="summary-inner">
          <span class="cat-header-label">Categorías</span>
          {#if selectedCategoryId}
            <button class="cat-clear" onclick={() => { selectedCategoryId = ''; doSearch(filters.q) }}>✕ Limpiar</button>
          {/if}
        </div>
      </summary>
      <div class="cat-tree">
        {#each categoryTree as c}
          {#if c.product_count > 0 || c.children?.some(gc => gc.product_count > 0)}
            <CategoryNode node={c} selectedId={selectedCategoryId} onSelect={selectCategory} />
          {/if}
        {/each}
      </div>
    </details>
  {/if}

  {#if loading}
    <p class="hint">Buscando…</p>
  {:else if hasSearched && results.length === 0}
    <p class="hint">Sin resultados. Prueba con otro término o cambia los filtros.</p>
  {:else if !hasSearched && !hasActive()}
    {#if $recentSearches.length > 0}
      <div class="recent">
        <div class="recent-head">
          <h3>Búsquedas recientes</h3>
          <button class="link-btn" onclick={clearRecentSearches}>Borrar</button>
        </div>
        <div class="chips">
          {#each $recentSearches as q (q)}
            <button class="chip" onclick={() => doSearch(q)}>{q}</button>
          {/each}
        </div>
      </div>
    {/if}
    <p class="hint">Escribe un producto para empezar.</p>
    <div class="cta">
      <button class="btn btn-primary" onclick={() => page.set('offers')}>🏷️ Ver ofertas de hoy</button>
    </div>
  {:else}
    <div class="results">
      {#each results as product (product.id)}
        <ProductRow {product} onNavigate={onDetail} onAdd={addToCart} size="large" showSource={true} />
      {/each}
    </div>
    {#if hasMore}
      <div class="load-more-wrap">
        <button class="btn btn-primary load-more" onclick={loadMore} disabled={loadingMore}>
          {loadingMore ? 'Cargando…' : `Cargar más (${results.length} de ${totalCount})`}
        </button>
      </div>
    {/if}
  {/if}
</div>

<style>
  .hint {
    text-align: center;
    color: var(--text-secondary);
    margin-top: 28px;
  }
  .recent { margin-top: 20px; }
  .recent-head { display: flex; align-items: center; justify-content: space-between; }
  .recent-head h3 { font-size: 0.9rem; margin: 0; }
  .link-btn { background: none; border: none; color: var(--green); cursor: pointer; font-size: 0.8rem; }
  .chips { display: flex; flex-wrap: wrap; gap: 6px; margin-top: 8px; }
  .chip {
    padding: 5px 12px; border: 1px solid var(--border); border-radius: 16px;
    background: var(--card); color: var(--text); cursor: pointer; font-size: 0.82rem;
  }
  .chip:hover { border-color: var(--green); }
  .cta { text-align: center; margin-top: 18px; }
  .summary-inner {
    display: inline-flex;
    align-items: center;
    gap: 8px;
    width: 100%;
  }
  .cat-details {
    background: var(--card);
    border-radius: 10px;
    padding: 6px 12px;
    box-shadow: var(--shadow);
  }
  .cat-details summary::-webkit-details-marker { display: none; }
  .cat-details summary { list-style: none; }
  .cat-details summary::before {
    content: '▸';
    display: inline-block;
    transition: transform 0.15s;
    color: var(--text-secondary);
    font-size: 0.65rem;
    width: 12px;
    flex-shrink: 0;
  }
  .cat-details[open] summary::before {
    transform: rotate(90deg);
  }
  .cat-summary-header {
    cursor: pointer;
    font-size: 0.85rem;
    font-weight: 600;
    color: var(--text);
    user-select: none;
    padding: 4px 0;
    display: flex;
    align-items: center;
    gap: 6px;
  }
  .cat-header-label { flex: 1; }
  .cat-tree {
    max-height: 400px;
    overflow-y: auto;
  }
  .cat-clear {
    background: none;
    border: 1px solid var(--border);
    border-radius: 12px;
    padding: 1px 8px;
    font-size: 0.75rem;
    cursor: pointer;
    color: var(--text-secondary);
    font-family: inherit;
  }
  .cat-clear:hover {
    background: var(--green-light);
    border-color: var(--green);
  }
  .cat-tree {
    padding: 4px 0 4px 4px;
  }
  .results {
    display: flex;
    flex-direction: column;
    gap: 10px;
    margin-top: 16px;
  }
  .load-more-wrap {
    text-align: center;
    margin-top: 20px;
  }
  .load-more {
    padding: 10px 32px;
  }
</style>