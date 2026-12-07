<script>
  import { onMount } from 'svelte'
  import { getBasket } from '../api.js'
  import StoreIcon from '../components/StoreIcon.svelte'
  import { formatPrice } from '../lib/utils.js'

  let data = $state(null)
  let loading = $state(true)
  let kind = $state('household')

  async function load() {
    loading = true
    data = null
    try { data = await getBasket(kind) } catch { data = null }
    loading = false
  }

  onMount(load)

  function setKind(k) {
    if (kind === k) return
    kind = k
    load()
  }

  let ranked = $derived((data?.stores || []).filter(s => s.ranked))
  let others = $derived((data?.stores || []).filter(s => !s.ranked))
  let winner = $derived(data?.winner
    ? (data.stores || []).find(s => s.store === data.winner) || null
    : null)

  function labelFor(code) {
    return (data?.items || []).find(i => i.code === code)?.label || code
  }
  function qtyFor(code) {
    const it = (data?.items || []).find(i => i.code === code)
    if (!it) return ''
    const n = Number(it.qty)
    const q = Number.isInteger(n) ? String(n) : String(n).replace('.', ',')
    return `${q} ${it.unit === 'ud.' ? 'ud.' : it.unit}`
  }
  function delta(s) {
    if (!winner || s.store === winner.store) return ''
    const d = s.comparable_total - winner.comparable_total
    return `+${formatPrice(d)} €`
  }
  function unitLabel(u) {
    return u === 'ud.' ? 'unidades' : u
  }
</script>

<div class="page">
  <h1>La compra del mes</h1>

  <div class="tabs">
    <button class="tab" class:active={kind === 'household'} onclick={() => setKind('household')}>
      Compra del mes
    </button>
    <button class="tab" class:active={kind === 'basic'} onclick={() => setKind('basic')}>
      Cesta básica
    </button>
  </div>

  <p class="hint">
    {#if kind === 'household'}
      Una cesta de la compra real para una familia de 4 durante un mes: despensa,
      frescos, fruta, verdura y droguería. En cada cadena elegimos el producto más
      barato equivalente y lo normalizamos por kg/l/ud, así da igual que el paquete
      sea de 300 g o 350 g. Si falta un producto, se estima con la mediana.
    {:else}
      Lo básico para comer sano una semana (una persona): proteína, verdura, fruta,
      lácteos y despensa. Mismos criterios que la compra del mes, en pequeño.
    {/if}
  </p>

  {#if loading}
    <p class="state">Calculando…</p>
  {:else if !data || !data.stores?.length}
    <p class="state">Todavía no hay datos de esta cesta.</p>
  {:else}
    {#if winner}
      <div class="winner">
        <span class="trophy">🏆</span>
        <div>
          <strong>{winner.store}</strong> gana con
          <strong>{formatPrice(winner.comparable_total)} €</strong>
          <span class="sub">
            {data.audience} · {data.common_count} productos comparables
            {#if winner.imputed > 0}· {winner.imputed} estimados{/if}
          </span>
        </div>
      </div>
    {/if}

    <div class="rows">
      {#each ranked as s, i (s.store)}
        <details class="store" class:first={s.store === winner?.store}>
          <summary>
            <span class="pos">{i + 1}</span>
            <StoreIcon name={s.store} />
            <span class="store-name">{s.store}</span>
            <span class="cov">{s.coverage}% · {s.items_count}/{data.total_items}</span>
            <span class="total">{formatPrice(s.comparable_total)} €</span>
            <span class="delta">{delta(s)}</span>
          </summary>
          <div class="detail">
            {#if s.imputed > 0}
              <p class="imputed-note">{s.imputed} producto(s) estimado(s) con la mediana.</p>
            {/if}
            {#each s.items as it (it.code)}
              <div class="item">
                <span class="i-label">
                  {labelFor(it.code)} <span class="i-ref">({qtyFor(it.code)})</span>
                </span>
                <span class="i-product">{it.product_name}</span>
                <span class="i-unit">{formatPrice(it.unit_price)} €/{it.unit}</span>
                <span class="i-cost">{formatPrice(it.cost)} €</span>
              </div>
            {/each}
          </div>
        </details>
      {/each}
    </div>

    {#if others.length}
      <h2 class="more-title">Sin cobertura suficiente</h2>
      <div class="others">
        {#each others as s (s.store)}
          <span class="other"><StoreIcon name={s.store} /> {s.store} ({s.coverage}%)</span>
        {/each}
      </div>
    {/if}

    <details class="basket-info">
      <summary>Qué lleva la cesta ({data.total_items} productos)</summary>
      <div class="basket-items">
        {#each data.items as it (it.code)}
          <span class="basket-item">
            {it.label} · {Number.isInteger(Number(it.qty)) ? it.qty : String(it.qty).replace('.', ',')} {unitLabel(it.unit)}
          </span>
        {/each}
      </div>
    </details>

    <p class="note">
      Precios de las tiendas online; pueden variar según la provincia o el centro.
      Actualizado: {new Date(data.generated_at).toLocaleDateString('es-ES')}.
    </p>
  {/if}
</div>

<style>
  h1 { margin: 0 0 10px; font-size: 1.4rem; }
  .tabs { display: flex; gap: 6px; margin-bottom: 12px; }
  .tab {
    padding: 7px 14px; border: 1px solid var(--border); border-radius: 18px;
    background: var(--card); color: var(--text); cursor: pointer; font-size: 0.85rem;
    font-weight: 600;
  }
  .tab.active { background: var(--green); border-color: var(--green); color: #fff; }
  .hint { color: var(--text-secondary); font-size: 0.82rem; margin: 0 0 16px; }
  .state { text-align: center; color: var(--text-secondary); margin: 48px 0; }

  .winner {
    display: flex; align-items: center; gap: 12px;
    background: var(--green-light, #e8f5e9); border: 1px solid var(--green);
    border-radius: var(--radius); padding: 14px 16px; margin-bottom: 14px;
    font-size: 0.95rem;
  }
  .trophy { font-size: 1.8rem; }
  .winner .sub { display: block; font-size: 0.75rem; color: var(--text-secondary); }

  .rows { display: flex; flex-direction: column; gap: 8px; }
  .store {
    background: var(--card); border: 1px solid var(--border);
    border-radius: var(--radius); overflow: hidden;
  }
  .store.first { border-color: var(--green); }
  summary {
    display: flex; align-items: center; gap: 10px; padding: 10px 14px;
    cursor: pointer; list-style: none; font-size: 0.88rem;
  }
  summary::-webkit-details-marker { display: none; }
  .pos { width: 18px; color: var(--text-secondary); font-size: 0.75rem; }
  .store-name { flex: 1; font-weight: 600; }
  .cov { font-size: 0.72rem; color: var(--text-secondary); }
  .total { font-weight: 800; color: var(--green); font-size: 1rem; }
  .delta { font-size: 0.72rem; color: #c62828; min-width: 52px; text-align: right; }
  .detail { border-top: 1px solid var(--border); padding: 6px 14px 10px; }
  .imputed-note { font-size: 0.72rem; color: var(--text-secondary); margin: 6px 0; }
  .item {
    display: flex; align-items: baseline; gap: 8px; padding: 4px 0;
    border-bottom: 1px dashed var(--border); font-size: 0.78rem;
  }
  .item:last-child { border-bottom: none; }
  .i-label { flex: 0 0 150px; font-weight: 600; }
  .i-ref { font-weight: 400; color: var(--text-secondary); }
  .i-product { flex: 1; min-width: 0; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; color: var(--text-secondary); }
  .i-unit { color: var(--text-secondary); font-size: 0.72rem; white-space: nowrap; }
  .i-cost { font-weight: 700; min-width: 56px; text-align: right; }

  .more-title { font-size: 0.95rem; margin: 20px 0 6px; }
  .others { display: flex; flex-wrap: wrap; gap: 8px; }
  .other { display: flex; align-items: center; gap: 4px; font-size: 0.75rem; color: var(--text-secondary); }

  .basket-info { margin-top: 18px; background: var(--card); border: 1px solid var(--border); border-radius: var(--radius); padding: 8px 14px; }
  .basket-info summary { padding: 4px 0; font-size: 0.82rem; }
  .basket-items { display: flex; flex-wrap: wrap; gap: 6px; padding: 8px 0; }
  .basket-item { background: var(--bg-secondary); border-radius: 12px; padding: 3px 10px; font-size: 0.72rem; }
  .note { margin-top: 14px; font-size: 0.72rem; color: var(--text-secondary); }

  @media (max-width: 600px) {
    .i-label { flex: 0 0 110px; }
    .i-unit { display: none; }
    .cov { display: none; }
  }
</style>
