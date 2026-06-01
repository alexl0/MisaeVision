<script>
  import { onMount } from 'svelte'
  import { getProduct } from '../api.js'
  import { addToCart } from '../stores.js'

  let { onBack, productId } = $props()
  let data = $state(null)

  onMount(async () => {
    try {
      data = await getProduct(productId)
    } catch (e) {
      data = { error: 'Error al cargar producto' }
    }
  })

  let product = $derived(data?.product)
  let prices = $derived(data?.prices || [])
</script>

<div class="page">
  <button class="btn btn-outline btn-sm back" onclick={onBack}>← Volver</button>

  {#if !data}
    <p class="hint">Cargando…</p>
  {:else if data.error}
    <p class="hint">{data.error}</p>
  {:else}
    <div class="detail">
      <h1>{product.name}</h1>
      {#if product.brand}
        <span class="meta">{product.brand}</span>
      {/if}
      <span class="meta">{product.supermarket}</span>
      {#if product.category_name}
        <span class="meta">{product.category_name}</span>
      {/if}
      {#if product.barcode}
        <span class="meta">Código: {product.barcode}</span>
      {/if}
    
      <button class="btn btn-primary" onclick={() => addToCart(product)}>
        + Añadir a la cesta
      </button>

      <h2>Historial de precios</h2>
      <div class="price-list">
        {#each prices as p}
          <div class="price-row">
            <span class="chain">{p.chain}</span>
            <span class="price">{Number(p.price).toFixed(2)}€</span>
            {#if p.is_promotion}
              <span class="badge badge-promo">Oferta</span>
            {/if}
            <span class="date">{new Date(p.captured_at).toLocaleDateString()}</span>
          </div>
        {/each}
      </div>
    </div>
  {/if}
</div>

<style>
  .back { margin-bottom: 16px; }
  .hint { text-align: center; color: var(--text-secondary); margin-top: 48px; }
  .detail { display: flex; flex-direction: column; gap: 8px; }
  h1 { margin: 0; font-size: 1.4rem; }
  .meta { color: var(--text-secondary); font-size: 0.9rem; }
  h2 { margin: 16px 0 8px; font-size: 1.1rem; }
  .price-list { display: flex; flex-direction: column; gap: 6px; }
  .price-row {
    display: flex;
    align-items: center;
    gap: 12px;
    padding: 8px 12px;
    background: var(--card);
    border-radius: 8px;
    box-shadow: var(--shadow);
  }
  .chain { font-weight: 600; flex: 1; }
  .price { font-weight: 700; color: var(--green); }
  .date { font-size: 0.8rem; color: var(--text-secondary); }
</style>