<script>
  import { onMount } from 'svelte'
  import { get } from 'svelte/store'
  import { search, getSupermarkets, getBrands, getCategories } from '../api.js'
  import { addToCart, searchState, searchCache } from '../stores.js'
  import SearchBar from '../components/SearchBar.svelte'
  import ProductRow from '../components/ProductRow.svelte'
  import CategoryNode from '../components/CategoryNode.svelte'

  let { onNavigate } = $props()
  let results = $state([])
  let loading = $state(false)
  let loadingMore = $state(false)
  let hasSearched = $state(false)
  let totalCount = $state(0)
  let query = $state('')
  let hasMore = $derived(results.length < totalCount)

  let supermarkets = $state([])
  let selectedSupermarkets = $state([])
  let brandInput = $state('')
  let brandSuggestions = $state([])
  let selectedBrand = $state('')
  let sortBy = $state('unit_price')
  let sortOrder = $state('asc')
  let brandTimer

  let categoryTree = $state([])
  let selectedCategoryId = $state('')

  onMount(async () => {
    try {
      const data = await getSupermarkets()
      supermarkets = (data.supermarkets || []).map(s => typeof s === 'string' ? { name: s, count: 0 } : s)
    } catch (e) { /* ignore */ }
    const saved = get(searchState)
    if (saved.query || saved.filters?.supermarkets?.length || saved.filters?.brand) {
      query = saved.query || ''
      selectedSupermarkets = saved.filters.supermarkets || []
      selectedBrand = saved.filters.brand || ''
      brandInput = saved.filters.brand || ''
      sortBy = saved.filters.sort_by || 'unit_price'
      sortOrder = saved.filters.order || 'asc'
      selectedCategoryId = saved.filters.category_id || ''
      if (selectedSupermarkets.length === 1) {
        loadCategories(selectedSupermarkets[0])
      }
      handleSearch(query)
    }
  })

  function findNode(tree, id) {
    if (!id) return null
    for (const n of tree) {
      if (n.id === id) return n
      if (n.children) {
        const found = findNode(n.children, id)
        if (found) return found
      }
    }
    return null
  }

  function onDetail(product) {
    searchState.set({ query, filters: { supermarkets: selectedSupermarkets, brand: selectedBrand, sort_by: sortBy, order: sortOrder, category_id: selectedCategoryId } })
    onNavigate(product)
  }

  function cacheKey(q) {
    return JSON.stringify({ q, supermarkets: selectedSupermarkets, brand: selectedBrand, sort_by: sortBy, order: sortOrder, category_id: selectedCategoryId })
  }

  async function searchWithCache(q, opts) {
    const key = cacheKey(q)
    const cache = get(searchCache)
    if (opts.offset === 0 && cache[key]) {
      const { results: r, total: t } = cache[key]
      return { results: r, total: t }
    }
    const data = await search(q, opts)
    if (opts.offset === 0) {
      searchCache.update(c => ({ ...c, [key]: { results: data.results || [], total: data.total || 0 } }))
    }
    return data
  }

  function isUuid(v) {
    return typeof v === 'string' && v.length === 36 && v.includes('-')
  }

  function filtersActive() {
    return selectedSupermarkets.length > 0 || selectedBrand || !!selectedCategoryId
  }

  async function handleSearch(q) {
    query = q
    if (!q && !filtersActive()) {
      results = []; hasSearched = false; totalCount = 0
      return
    }
    loading = true
    try {
      const data = await searchWithCache(q, {
        supermarkets: selectedSupermarkets.length > 0 ? selectedSupermarkets : undefined,
        brand: selectedBrand || undefined,
        category_id: selectedCategoryId || undefined,
        sort_by: sortBy,
        order: sortOrder,
        offset: 0,
      })
      results = data.results || []
      totalCount = data.total || 0
      hasSearched = true
    } catch (e) {
      results = []
    } finally {
      loading = false
    }
  }

  async function loadMore() {
    loadingMore = true
    const newOffset = results.length
    try {
      const data = await searchWithCache(query, {
        supermarkets: selectedSupermarkets.length > 0 ? selectedSupermarkets : undefined,
        brand: selectedBrand || undefined,
        category_id: selectedCategoryId || undefined,
        sort_by: sortBy,
        order: sortOrder,
        offset: newOffset,
      })
      results = [...results, ...(data.results || [])]
    } catch (e) { /* ignore */ }
    finally { loadingMore = false }
  }

  function toggleSupermarket(name) {
    if (selectedSupermarkets.includes(name)) {
      selectedSupermarkets = selectedSupermarkets.filter(s => s !== name)
    } else {
      selectedSupermarkets = [...selectedSupermarkets, name]
    }
    if (selectedSupermarkets.length !== 1) {
      categoryTree = []; selectedCategoryId = ''
    } else {
      loadCategories(selectedSupermarkets[0])
    }
    handleSearch(query)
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
    if (selectedCategoryId === node.id) {
      selectedCategoryId = ''
    } else {
      selectedCategoryId = node.id
    }
    handleSearch(query)
  }

  function clearBrand() {
    brandInput = ''
    selectedBrand = ''
    handleSearch(query)
  }

  function clearFilters() {
    selectedSupermarkets = []
    brandInput = ''
    selectedBrand = ''
    sortBy = 'unit_price'
    sortOrder = 'asc'
    categoryTree = []
    selectedCategoryId = ''
    if (query) handleSearch(query)
    else { results = []; hasSearched = false; totalCount = 0 }
  }

  async function handleBrandInput() {
    clearTimeout(brandTimer)
    const v = brandInput.trim()
    if (v.length < 2) {
      brandSuggestions = []
      return
    }
    brandTimer = setTimeout(async () => {
      try {
        const data = await getBrands(v, selectedSupermarkets.length > 0 ? selectedSupermarkets[0] : undefined)
        brandSuggestions = (data.brands || []).filter(b => b !== selectedBrand)
      } catch (e) {
        brandSuggestions = []
      }
    }, 200)
  }

  function selectBrand(b) {
    selectedBrand = b
    brandInput = b
    brandSuggestions = []
    handleSearch(query)
  }

  function toggleOrder() {
    sortOrder = sortOrder === 'asc' ? 'desc' : 'asc'
    handleSearch(query)
  }
</script>

<div class="page">
  <SearchBar bind:value={query} onchange={handleSearch} />

  <div class="filters">
    <details class="sup-details" open>
      <summary class="sup-summary"><div class="summary-inner">Supermercados</div></summary>
      <div class="supermarket-checks">
        {#each supermarkets as s}
          <label class="check-label">
            <input type="checkbox" checked={selectedSupermarkets.includes(s.name)} onchange={() => toggleSupermarket(s.name)} />
            <span class="check-name">{s.name}</span>
            <span class="check-count">{s.count.toLocaleString()}</span>
          </label>
        {/each}
      </div>
    </details>

    {#if selectedSupermarkets.length === 1}
      <details class="cat-details" open>
        <summary class="cat-summary-header">
          <div class="summary-inner">
            <span class="cat-header-label">Categorías</span>
            {#if selectedCategoryId}
              <button class="cat-clear" onclick={() => { selectedCategoryId = ''; handleSearch(query) }}>✕ Limpiar</button>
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

    <div class="brand-wrapper">
      {#if selectedBrand}
        <button class="brand-chip" onclick={clearBrand}>
          {selectedBrand} <span class="chip-x">✕</span>
        </button>
      {:else}
        <input
          type="text"
          class="filter-input"
          placeholder="Marca…"
          bind:value={brandInput}
          oninput={handleBrandInput}
          onkeydown={(e) => { if (e.key === 'Enter' && brandInput.trim()) selectBrand(brandInput.trim()) }}
        />
        {#if brandSuggestions.length > 0}
          <div class="brand-suggestions">
            {#each brandSuggestions as b}
              <button class="brand-option" onclick={() => selectBrand(b)}>{b}</button>
            {/each}
          </div>
        {/if}
      {/if}
    </div>

    <select class="filter-select" bind:value={sortBy} onchange={() => handleSearch(query)}>
      <option value="unit_price">Precio/kg</option>
      <option value="price">Precio</option>
      <option value="name">Nombre</option>
      <option value="supermarket">Supermercado</option>
    </select>

    <button class="btn btn-outline btn-sm sort-order" onclick={toggleOrder} title={sortOrder === 'asc' ? 'Ascendente' : 'Descendente'}>
      {sortOrder === 'asc' ? '↑' : '↓'}
    </button>

    {#if filtersActive() || sortBy !== 'unit_price' || sortOrder !== 'asc'}
      <button class="btn btn-outline btn-sm clear-filters" onclick={clearFilters}>✕ Limpiar</button>
    {/if}
  </div>

  {#if loading}
    <p class="hint">Buscando…</p>
  {:else if hasSearched && results.length === 0}
    <p class="hint">Sin resultados. Prueba con otro término o cambia los filtros.</p>
  {:else if !hasSearched && !filtersActive()}
    <p class="hint">Selecciona un supermercado, categoría o escribe un producto para empezar.</p>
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
    margin-top: 48px;
  }
  .filters {
    display: flex;
    flex-direction: column;
    gap: 8px;
    margin-top: 12px;
  }
  .sup-details {
    background: var(--card);
    border-radius: 10px;
    padding: 6px 12px;
    box-shadow: var(--shadow);
  }
  .sup-details summary::-webkit-details-marker { display: none; }
  .sup-details summary { list-style: none; }
  .sup-details summary::before {
    content: '▸';
    display: inline-block;
    transition: transform 0.15s;
    color: var(--text-secondary);
    font-size: 0.65rem;
    width: 12px;
    flex-shrink: 0;
  }
  .sup-details[open] summary::before {
    transform: rotate(90deg);
  }
  .sup-summary {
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
  .summary-inner {
    display: inline-flex;
    align-items: center;
    gap: 8px;
    width: 100%;
  }
  .supermarket-checks {
    display: flex;
    gap: 8px;
    flex-wrap: wrap;
    padding: 8px 0 4px 18px;
  }
  .check-label {
    display: inline-flex;
    align-items: center;
    gap: 4px;
    font-size: 0.8rem;
    cursor: pointer;
    color: var(--text);
  }
  .check-label input { accent-color: var(--green); }
  .check-name { text-transform: capitalize; }
  .check-count {
    color: var(--text-secondary);
    font-size: 0.75rem;
  }
  .filter-select, .filter-input {
    padding: 6px 10px;
    border: 2px solid var(--border);
    border-radius: 8px;
    background: var(--card);
    font-size: 0.85rem;
    color: var(--text);
  }
  .filter-input {
    min-width: 120px;
  }
  .filter-select:focus, .filter-input:focus {
    outline: none;
    border-color: var(--green);
  }
  .brand-wrapper {
    position: relative;
    display: flex;
  }
  .brand-chip {
    display: inline-flex;
    align-items: center;
    gap: 4px;
    background: var(--green-light);
    color: var(--green);
    padding: 4px 10px;
    border-radius: 20px;
    font-size: 0.85rem;
    font-weight: 600;
    cursor: pointer;
    border: 2px solid var(--green);
    font-family: inherit;
  }
  .chip-x { font-size: 0.75rem; }
  .brand-suggestions {
    position: absolute;
    top: 100%;
    left: 0;
    right: 0;
    background: var(--card);
    border: 2px solid var(--border);
    border-radius: 8px;
    margin-top: 4px;
    z-index: 10;
    max-height: 200px;
    overflow-y: auto;
  }
  .brand-option {
    display: block;
    width: 100%;
    padding: 6px 10px;
    text-align: left;
    background: none;
    border: none;
    cursor: pointer;
    font-size: 0.85rem;
    color: var(--text);
  }
  .brand-option:hover { background: var(--green-light); }
  .sort-order {
    font-size: 1rem;
    padding: 6px 10px;
  }
  .clear-filters {
    font-size: 0.8rem;
    padding: 6px 10px;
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