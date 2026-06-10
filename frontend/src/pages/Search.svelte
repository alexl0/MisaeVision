<script>
  import { onMount } from 'svelte'
  import { get } from 'svelte/store'
  import { search, getSupermarkets, getBrands, getCategories } from '../api.js'
  import { addToCart, searchState } from '../stores.js'
  import SearchBar from '../components/SearchBar.svelte'
  import ProductCard from '../components/ProductCard.svelte'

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
  let categories = $state([])
  let categoriesFiltered = $derived(categories.filter(c => c.product_count > 0))
  let subcategories = $state([])
  let subcategoriesFiltered = $derived(subcategories.filter(c => c.product_count > 0))
  let selectedCategory = $state('')
  let selectedSubcategory = $state('')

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
      selectedCategory = saved.filters.category_id || ''
      selectedSubcategory = saved.filters.subcategory_id || ''
      if (selectedSupermarkets.length === 1) {
        loadCategories(selectedSupermarkets[0])
      }
      handleSearch(query)
    }
  })

  function onDetail(product) {
    const cat = getActiveCategory()
    searchState.set({ query, filters: { supermarkets: selectedSupermarkets, brand: selectedBrand, sort_by: sortBy, order: sortOrder, category_id: selectedCategory, subcategory_id: selectedSubcategory, ...cat } })
    onNavigate(product)
  }

  function isUuid(v) {
    return typeof v === 'string' && v.length === 36 && v.includes('-')
  }

  function getActiveCategory() {
    if (selectedSubcategory) {
      const sc = subcategories.find(c => c.id === selectedSubcategory)
      if (sc?.id && isUuid(sc.id)) return { category_id: sc.id }
      if (sc?.name) return { category_name: sc.name }
      return {}
    }
    if (selectedCategory) {
      const c = categories.find(c => c.id === selectedCategory)
      if (c?.id && isUuid(c.id)) return { category_id: c.id }
      if (c?.name) return { category_name: c.name }
      return {}
    }
    return {}
  }

  function filtersActive() {
    const cat = getActiveCategory()
    return selectedSupermarkets.length > 0 || selectedBrand || !!(cat.category_id || cat.category_name)
  }

  async function handleSearch(q) {
    query = q
    if (!q && !filtersActive()) {
      results = []; hasSearched = false; totalCount = 0
      return
    }
    loading = true
    try {
      const data = await search(q, {
        supermarkets: selectedSupermarkets.length > 0 ? selectedSupermarkets : undefined,
        brand: selectedBrand || undefined,
        ...getActiveCategory(),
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
      const data = await search(query, {
        supermarkets: selectedSupermarkets.length > 0 ? selectedSupermarkets : undefined,
        brand: selectedBrand || undefined,
        ...getActiveCategory(),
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
      categoryTree = []; categories = []; subcategories = []
      selectedCategory = ''; selectedSubcategory = ''
    } else {
      loadCategories(selectedSupermarkets[0])
    }
    handleSearch(query)
  }

  async function loadCategories(sup) {
    try {
      const data = await getCategories(sup)
      categoryTree = data.categories || []
      categories = categoryTree
    } catch (e) {
      categoryTree = []; categories = []
    }
  }

  function onCategoryChange() {
    selectedSubcategory = ''
    if (selectedCategory) {
      const cat = categories.find(c => c.id === selectedCategory)
      subcategories = cat?.children || []
    } else {
      subcategories = []
    }
    handleSearch(query)
  }

  function onSubcategoryChange() {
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
    categories = []
    subcategories = []
    selectedCategory = ''
    selectedSubcategory = ''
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
      <summary class="sup-summary">Supermercados</summary>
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
      <div class="cat-filters">
        <select class="filter-select cat-select" bind:value={selectedCategory} onchange={onCategoryChange}>
          <option value="">Todas las categorías</option>
          {#each categoriesFiltered as c}
            <option value={c.id}>{c.name} ({c.product_count})</option>
          {/each}
        </select>
        {#if subcategoriesFiltered.length > 0}
          <select class="filter-select cat-select" bind:value={selectedSubcategory} onchange={onSubcategoryChange}>
            <option value="">Todas las subcategorías</option>
            {#each subcategoriesFiltered as c}
              <option value={c.id}>{c.name} ({c.product_count})</option>
            {/each}
          </select>
        {/if}
      </div>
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
        <ProductCard {product} onAdd={addToCart} onDetail={onDetail} />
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
  .sup-summary {
    cursor: pointer;
    font-size: 0.85rem;
    font-weight: 600;
    color: var(--text);
    user-select: none;
    padding: 4px 0;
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
  .cat-filters {
    display: flex;
    gap: 8px;
    flex-wrap: wrap;
  }
  .cat-select {
    flex: 1;
    min-width: 160px;
    max-width: 300px;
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