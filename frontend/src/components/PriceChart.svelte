<script>
  import { formatPrice } from '../lib/utils.js'
  // Step chart del historial de precios. Sin dependencias.
  // Cada fila de `prices` es un cambio: se mantiene desde captured_at hasta last_seen_at.
  let { prices = [], unit = '' } = $props()

  const W = 640
  const H = 200
  const PL = 48
  const PR = 14
  const PT = 14
  const PB = 26
  const iw = W - PL - PR
  const ih = H - PT - PB

  let pts = $derived(
    (prices || [])
      .filter((p) => p.price != null)
      .map((p) => ({
        t: new Date(p.captured_at).getTime(),
        end: new Date(p.last_seen_at || p.captured_at).getTime(),
        price: Number(p.price),
        promo: !!p.is_promotion,
        chain: p.chain,
        up: p.unit_price != null ? Number(p.unit_price) : null,
      }))
      .sort((a, b) => a.t - b.t)
  )

  let tmin = $derived(pts.length ? pts[0].t : 0)
  let tmax = $derived(pts.length ? Math.max(pts[pts.length - 1].end, pts[pts.length - 1].t) : 1)
  let pmin = $derived(pts.length ? Math.min(...pts.map((p) => p.price)) : 0)
  let pmax = $derived(pts.length ? Math.max(...pts.map((p) => p.price)) : 1)

  let ymin = $derived(pmin === pmax ? Math.max(0, pmin - 0.5) : pmin - (pmax - pmin) * 0.08)
  let ymax = $derived(pmin === pmax ? pmax + 0.5 : pmax + (pmax - pmin) * 0.08)

  function x(t) {
    const span = tmax - tmin || 1
    return PL + ((t - tmin) / span) * iw
  }
  function y(v) {
    const span = ymax - ymin || 1
    return PT + ih - ((v - ymin) / span) * ih
  }

  let path = $derived.by(() => {
    if (!pts.length) return ''
    let d = `M ${x(pts[0].t).toFixed(1)} ${y(pts[0].price).toFixed(1)}`
    for (let i = 0; i < pts.length; i++) {
      const nextT = i < pts.length - 1 ? pts[i + 1].t : Math.max(pts[i].end, pts[i].t)
      d += ` H ${x(nextT).toFixed(1)}`
      if (i < pts.length - 1) d += ` V ${y(pts[i + 1].price).toFixed(1)}`
    }
    return d
  })

  let grid = $derived([pmin, (pmin + pmax) / 2, pmax])

  function fmtDate(ms) {
    return new Date(ms).toLocaleDateString('es-ES', { day: '2-digit', month: 'short', year: '2-digit' })
  }
</script>

{#if pts.length === 0}
  <p class="empty">Sin historial de precios.</p>
{:else}
  <div class="chart-wrap">
    <svg viewBox={`0 0 ${W} ${H}`} role="img" aria-label="Evolución del precio">
      {#each grid as g, i}
        <line x1={PL} x2={W - PR} y1={y(g)} y2={y(g)} class="grid" />
        <text x={PL - 8} y={y(g) + 4} class="ylabel" text-anchor="end">{formatPrice(g)}€</text>
      {/each}

      <path d={path} class="line" />

      {#each pts as p}
        <circle cx={x(p.t)} cy={y(p.price)} r="4" class="dot" class:promo={p.promo}>
          <title>
            {fmtDate(p.t)} — {formatPrice(p.price)}€{p.up != null ? ` · ${formatPrice(p.up)}€/${unit || 'ud.'}` : ''}{p.promo ? ' · oferta' : ''}
          </title>
        </circle>
      {/each}

      <text x={PL} y={H - 8} class="xlabel" text-anchor="start">{fmtDate(tmin)}</text>
      <text x={W - PR} y={H - 8} class="xlabel" text-anchor="end">{fmtDate(tmax)}</text>
    </svg>
  </div>
{/if}

<style>
  .chart-wrap {
    width: 100%;
    background: var(--card);
    border-radius: var(--radius);
    box-shadow: var(--shadow);
    padding: 4px;
  }
  svg {
    width: 100%;
    height: auto;
    display: block;
  }
  .grid {
    stroke: var(--border, #e5e7eb);
    stroke-width: 1;
  }
  .line {
    fill: none;
    stroke: var(--green, #2e7d32);
    stroke-width: 2;
    stroke-linejoin: round;
    stroke-linecap: round;
  }
  .dot {
    fill: var(--green, #2e7d32);
    stroke: var(--card, #fff);
    stroke-width: 1.5;
  }
  .dot.promo {
    fill: #e65100;
  }
  .ylabel {
    font-size: 11px;
    fill: var(--text-secondary, #666);
  }
  .xlabel {
    font-size: 11px;
    fill: var(--text-secondary, #666);
  }
  .empty {
    color: var(--text-secondary);
    font-size: 0.9rem;
  }
</style>
