<script>
  import { search } from '../api.js'
  import { addToCart } from '../stores.js'
  import SearchBar from '../components/SearchBar.svelte'
  import ProductCard from '../components/ProductCard.svelte'

  let { onNavigate } = $props()
  let results = $state([])
  let loading = $state(false)
  let hasSearched = $state(false)

  async function handleSearch(q) {
    if (!q) { results = []; hasSearched = false; return }
    loading = true
    try {
      const data = await search(q)
      results = data.results || []
      hasSearched = true
    } catch (e) {
      results = []
    } finally {
      loading = false
    }
  }
</script>

<div class="page">
  <SearchBar onSearch={handleSearch} />
  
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
          onDetail={onNavigate}
        />
      {/each}
    </div>
  {/if}
</div>

<style>
  .hint {
    text-align: center;
    color: var(--text-secondary);
    margin-top: 48px;
  }
  .results {
    display: flex;
    flex-direction: column;
    gap: 10px;
    margin-top: 16px;
  }
</style>