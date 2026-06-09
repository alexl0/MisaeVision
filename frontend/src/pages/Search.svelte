<script>
  import { onMount } from 'svelte'
  import { get } from 'svelte/store'
  import { search, getSupermarkets, getBrands } from '../api.js'
  import { addToCart, searchState } from '../stores.js'
  import SearchBar from '../components/SearchBar.svelte'
  import ProductCard from '../components/ProductCard.svelte'

  let { onNavigate } = $props()
  let results = $state([])
  let loading = $state(false)
  let loadingMore = $state(false)
  let hasSearched = $state(false)
  let totalCount = $state(0)
  let offset = $state(0)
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

  onMount(async () => {
    try {
      const data = await getSupermarkets()
      supermarkets = (data.supermarkets || []).map(s => typeof s === 'string' ? { name: s, count: 0 } : s)
    } catch (e) { /* ignore */ }
    const saved = get(searchState)
    if (saved.query) {
      query = saved.query
      selectedSupermarkets = saved.filters.supermarkets || []
      selectedBrand = saved.filters.brand || ''
      brandInput = saved.filters.brand || ''
      sortBy = saved.filters.sort_by || 'unit_price'
      sortOrder = saved.filters.order || 'asc'
      handleSearch(query)
    }
  })

  function onDetail(product) {
    searchState.set({ query, filters: { supermarkets: selectedSupermarkets, brand: selectedBrand, sort_by: sortBy, order: sortOrder } })
    onNavigate(product)
  }

  async function handleSearch(q) {
    query = q
    if (!q) { results = []; hasSearched = false; totalCount = 0; offset = 0; return }
    loading = true
    offset = 0
    try {
      const data = await search(q, {
        supermarkets: selectedSupermarkets.length > 0 ? selectedSupermarkets : undefined,
        brand: selectedBrand || undefined,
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
    applyFilter()
  }

  function applyFilter() {
    if (query) handleSearch(query)
  }

  function clearFilters() {
    selectedSupermarkets = []
    brandInput = ''
    selectedBrand = ''
    sortBy = 'unit_price'
    sortOrder = 'asc'
    if (query) handleSearch(query)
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
    applyFilter()
  }

  function toggleOrder() {
    sortOrder = sortOrder === 'asc' ? 'desc' : 'asc'
    if (query) handleSearch(query)
  }
</script>

<div class="page">
  <SearchBar onSearch={handleSearch} />

  <div class="filters">
    <div class="supermarket-checks">
      {#each supermarkets as s}
        <label class="check-label">
          <input type="checkbox" checked={selectedSupermarkets.includes(s.name)} onchange={() => toggleSupermarket(s.name)} />
          <span>{s.name} <small>({s.count})</small></span>
        </label>
      {/each}
    </div>

    <div class="brand-wrapper">
      <input
        type="text"
        class="filter-input"
        placeholder="Marca…"
        bind:value={brandInput}
        oninput={handleBrandInput}
        onkeydown={(e) => { if (e.key === 'Enter') selectBrand(brandInput.trim()) }}
      />
      {#if brandSuggestions.length > 0}
        <div class="brand-suggestions">
          {#each brandSuggestions as b}
            <button class="brand-option" onclick={() => selectBrand(b)}>{b}</button>
          {/each}
        </div>
      {/if}
    </div>

    <select class="filter-select" bind:value={sortBy} onchange={applyFilter}>
      <option value="name">Nombre</option>
      <option value="price">Precio</option>
      <option value="unit_price">Precio/kg</option>
      <option value="supermarket">Supermercado</option>
    </select>

    <button class="btn btn-outline btn-sm sort-order" onclick={toggleOrder} title={sortOrder === 'asc' ? 'Ascendente' : 'Descendente'}>
      {sortOrder === 'asc' ? '↑' : '↓'}
    </button>

    {#if selectedSupermarkets.length > 0 || selectedBrand || sortBy !== 'unit_price' || sortOrder !== 'asc'}
      <button class="btn btn-outline btn-sm clear-filters" onclick={clearFilters}>✕ Limpiar</button>
    {/if}
  </div>

  {#if loading}
    <p class="hint">Buscando…</p>
  {:else if hasSearched && results.length === 0}
    <p class="hint">Sin resultados. Prueba con otro término.</p>
  {:else}
    <div class="results">
      {#each results as product (product.id)}
        <ProductCard
          {product}
          onAdd={addToCart}
          onDetail={onDetail}
        />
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
    gap: 8px;
    margin-top: 12px;
    flex-wrap: wrap;
    align-items: center;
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
  }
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
  .brand-option:hover {
    background: var(--green-light);
  }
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
  .supermarket-checks {
    display: flex;
    gap: 8px;
    flex-wrap: wrap;
    align-items: center;
  }
  .check-label {
    display: inline-flex;
    align-items: center;
    gap: 4px;
    font-size: 0.8rem;
    cursor: pointer;
    color: var(--text);
  }
  .check-label input {
    accent-color: var(--green);
  }
  .load-more-wrap {
    text-align: center;
    margin-top: 20px;
  }
  .load-more {
    padding: 10px 32px;
  }
</style>