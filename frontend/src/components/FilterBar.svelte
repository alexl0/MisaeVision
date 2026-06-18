<script>
  import { onMount, untrack } from 'svelte'
  import { getAllBrands, suggestMatchingsGroups } from '../api.js'
  import SearchBar from './SearchBar.svelte'
  import StoreIcon from './StoreIcon.svelte'

  let {
    supermarkets = [],
    filters = $bindable({ q: '', supermarkets: [], sort_by: 'unit_price', sort_order: 'asc', brand: '', group: '' }),
    showBrand = false,
    showGroup = false,
    onChange = undefined,
  } = $props()

  let searchValue = $state(filters.q)
  let allBrands = $state([])
  let brandInput = $state('')
  let brandSuggestions = $state([])
  let groupInput = $state('')
  let groupSuggestions = $state([])
  let groupTimer
  let groupCache = $state(new Map())

  $effect(() => {
    const q = filters.q
    untrack(() => { searchValue = q })
  })

  onMount(async () => {
    if (showBrand) {
      try { allBrands = await getAllBrands() } catch { allBrands = [] }
    }
  })

  function hasActive() {
    return filters.q || filters.supermarkets.length > 0 || filters.brand || filters.group ||
           filters.sort_by !== 'unit_price' || filters.sort_order !== 'asc'
  }

  function emit(next) {
    onChange?.({ ...filters, ...next })
  }

  function handleSearch(q) {
    emit({ q })
  }

  function toggleSupermarket(name) {
    const next = filters.supermarkets.includes(name)
      ? filters.supermarkets.filter(s => s !== name)
      : [...filters.supermarkets, name]
    emit({ supermarkets: next })
  }

  function handleSort(field) {
    if (filters.sort_by === field) {
      emit({ sort_order: filters.sort_order === 'asc' ? 'desc' : 'asc' })
    } else {
      emit({ sort_by: field, sort_order: 'asc' })
    }
  }

  function clearAll() {
    brandInput = ''
    brandSuggestions = []
    groupInput = ''
    groupSuggestions = []
    onChange?.({
      q: '', supermarkets: [], sort_by: 'unit_price', sort_order: 'asc', brand: '', group: '',
    })
  }

  function handleBrandInput() {
    const v = brandInput.trim()
    if (v.length < 2) { brandSuggestions = []; return }
    const q = v.toLowerCase()
    brandSuggestions = allBrands
      .filter(b => b !== filters.brand && b.toLowerCase().includes(q))
      .slice(0, 20)
  }

  function selectBrand(b) {
    brandInput = b
    brandSuggestions = []
    emit({ brand: b })
  }

  function clearBrand() {
    brandInput = ''
    brandSuggestions = []
    emit({ brand: '' })
  }

  function handleGroupInput() {
    clearTimeout(groupTimer)
    const v = groupInput.trim()
    if (v.length < 2) { groupSuggestions = []; return }
    if (groupCache.has(v)) {
      groupSuggestions = groupCache.get(v).filter(g => g.group_name !== filters.group)
      return
    }
    groupTimer = setTimeout(async () => {
      try {
        const data = await suggestMatchingsGroups(v)
        const results = data.groups || []
        groupCache.set(v, results)
        if (groupInput.trim() === v) {
          groupSuggestions = results.filter(g => g.group_name !== filters.group)
        }
      } catch { groupSuggestions = [] }
    }, 150)
  }

  function selectGroup(g) {
    groupInput = g.group_name
    groupSuggestions = []
    emit({ group: g.group_name })
  }

  function clearGroup() {
    groupInput = ''
    groupSuggestions = []
    emit({ group: '' })
  }
</script>

<div class="filter-bar">
  <SearchBar bind:value={searchValue} onchange={handleSearch} />

  <details class="sup-dropdown">
    <summary class="sup-summary">Supermercados{filters.supermarkets.length > 0 ? ` (${filters.supermarkets.length})` : ''}</summary>
    <div class="sup-menu">
      {#each supermarkets as s}
        <label class="sup-option">
          <input type="checkbox" checked={filters.supermarkets.includes(s.name)} onchange={() => toggleSupermarket(s.name)} />
          <StoreIcon name={s.name} />
          <span>{s.name}</span>
        </label>
      {/each}
    </div>
  </details>

  {#if showBrand}
    <div class="autocomplete-wrapper">
      {#if filters.brand}
        <button class="chip" onclick={clearBrand}>{filters.brand} ✕</button>
      {:else}
        <input class="filter-input" type="text" placeholder="Marca…" bind:value={brandInput} oninput={handleBrandInput} onkeydown={(e) => { if (e.key === 'Enter' && brandInput.trim()) selectBrand(brandInput.trim()) }} />
        {#if brandSuggestions.length > 0}
          <div class="suggestions">
            {#each brandSuggestions as b}
              <button class="suggestion" onclick={() => selectBrand(b)}>{b}</button>
            {/each}
          </div>
        {/if}
      {/if}
    </div>
  {/if}

  {#if showGroup}
    <div class="autocomplete-wrapper">
      {#if filters.group}
        <button class="chip" onclick={clearGroup}>{filters.group} ✕</button>
      {:else}
        <input class="filter-input" type="text" placeholder="Tipo de producto…" bind:value={groupInput} oninput={handleGroupInput} onkeydown={(e) => { if (e.key === 'Enter' && groupInput.trim()) selectGroup({group_name: groupInput.trim()}) }} />
        {#if groupSuggestions.length > 0}
          <div class="suggestions">
            {#each groupSuggestions as g}
              <button class="suggestion suggestion-with-count" onclick={() => selectGroup(g)}>
                <span class="sg-name">{g.group_name}</span>
                <span class="sg-count">{g.product_count} prods</span>
              </button>
            {/each}
          </div>
        {/if}
      {/if}
    </div>
  {/if}

  <div class="sort-group">
    <button
      class="sort-btn"
      class:active={filters.sort_by === 'unit_price'}
      onclick={() => handleSort('unit_price')}
    >
      €/kg{filters.sort_by === 'unit_price' ? (filters.sort_order === 'asc' ? ' ↑' : ' ↓') : ''}
    </button>
    <button
      class="sort-btn"
      class:active={filters.sort_by === 'price'}
      onclick={() => handleSort('price')}
    >
      Precio{filters.sort_by === 'price' ? (filters.sort_order === 'asc' ? ' ↑' : ' ↓') : ''}
    </button>
    <button
      class="sort-btn"
      class:active={filters.sort_by === 'name'}
      onclick={() => handleSort('name')}
    >
      Nombre{filters.sort_by === 'name' ? (filters.sort_order === 'asc' ? ' ↑' : ' ↓') : ''}
    </button>
  </div>

  {#if hasActive()}
    <button class="clear-btn" onclick={clearAll}>✕</button>
  {/if}
</div>

<style>
  .filter-bar {
    display: flex;
    align-items: center;
    gap: 8px;
    flex-wrap: wrap;
    padding: 8px 12px;
    background: var(--card);
    border-radius: 8px;
    border: 1px solid var(--border);
  }
  .filter-bar > :global(.search-bar) {
    flex: 1;
    min-width: 140px;
    margin: 0;
  }

  .sup-dropdown { position: relative; font-size: 0.8rem; }
  .sup-dropdown summary::-webkit-details-marker { display: none; }
  .sup-dropdown summary { list-style: none; }
  .sup-summary {
    cursor: pointer;
    user-select: none;
    padding: 4px 10px;
    border: 1px solid var(--border);
    border-radius: 6px;
    font-size: 0.8rem;
    color: var(--text);
    background: var(--bg);
    white-space: nowrap;
  }
  .sup-summary:hover { border-color: var(--green); }
  .sup-menu {
    position: absolute;
    top: 100%;
    left: 0;
    margin-top: 4px;
    background: var(--card);
    border: 1px solid var(--border);
    border-radius: 8px;
    padding: 6px 10px;
    z-index: 10;
    display: flex;
    flex-direction: column;
    gap: 4px;
    min-width: 160px;
    box-shadow: var(--shadow);
  }
  .sup-option {
    display: flex;
    align-items: center;
    gap: 6px;
    font-size: 0.8rem;
    cursor: pointer;
    color: var(--text);
  }
  .sup-option input { accent-color: var(--green); }

  .autocomplete-wrapper {
    position: relative;
    display: flex;
  }
  .filter-input {
    width: 100px;
    padding: 4px 8px;
    border: 1px solid var(--border);
    border-radius: 6px;
    background: var(--bg);
    font-size: 0.8rem;
    color: var(--text);
  }
  .filter-input:focus {
    outline: none;
    border-color: var(--green);
  }
  .chip {
    display: inline-flex;
    align-items: center;
    gap: 4px;
    background: var(--green-light);
    color: var(--green);
    padding: 3px 8px;
    border-radius: 20px;
    font-size: 0.8rem;
    font-weight: 600;
    cursor: pointer;
    border: 2px solid var(--green);
    font-family: inherit;
    white-space: nowrap;
  }
  .suggestions {
    position: absolute;
    top: 100%;
    left: 0;
    right: 0;
    background: var(--card);
    border: 1px solid var(--border);
    border-radius: 6px;
    margin-top: 3px;
    z-index: 10;
    max-height: 200px;
    overflow-y: auto;
    box-shadow: var(--shadow);
  }
  .suggestion {
    display: block;
    width: 100%;
    padding: 5px 10px;
    text-align: left;
    background: none;
    border: none;
    cursor: pointer;
    font-size: 0.8rem;
    color: var(--text);
  }
  .suggestion:hover { background: var(--green-light); }
  .suggestion-with-count {
    display: flex;
    justify-content: space-between;
    align-items: center;
    gap: 8px;
  }
  .sg-name { overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
  .sg-count { font-size: 0.7rem; color: var(--text-secondary); white-space: nowrap; flex-shrink: 0; }

  .sort-group {
    display: flex;
    align-items: center;
    gap: 4px;
  }
  .sort-btn {
    font-size: 0.75rem;
    padding: 3px 8px;
    border: 1px solid var(--border);
    border-radius: 4px;
    background: var(--bg);
    cursor: pointer;
    color: var(--text-secondary);
    white-space: nowrap;
  }
  .sort-btn.active {
    background: var(--green);
    color: #fff;
    border-color: var(--green);
  }
  .sort-btn:hover:not(.active) { background: var(--bg-secondary); }

  .clear-btn {
    background: none;
    border: 1px solid var(--border);
    border-radius: 50%;
    width: 26px;
    height: 26px;
    font-size: 0.75rem;
    cursor: pointer;
    color: var(--text-secondary);
    display: flex;
    align-items: center;
    justify-content: center;
    flex-shrink: 0;
  }
  .clear-btn:hover {
    background: var(--green-light);
    border-color: var(--green);
    color: var(--green);
  }
</style>
