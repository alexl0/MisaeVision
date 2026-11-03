export function pct(v) {
  if (v == null) return '—%'
  return `${(Number(v) * 100).toFixed(0)}%`
}

export function formatPrice(val) {
  if (val == null) return '—'
  const n = Number(val)
  const rounded = Math.round(n * 10000) / 10000
  const s = String(rounded)
  const dotIdx = s.indexOf('.')
  const decimalPlaces = dotIdx === -1 ? 0 : s.length - dotIdx - 1
  return rounded.toFixed(Math.max(decimalPlaces, 2))
}

export function formatUnitPrice(val, unit) {
  if (val == null) return ''
  const label = normalizeUnit(unit)
  if (!label) return ''
  return `${formatPrice(val)}€/${label}`
}

function normalizeUnit(unit) {
  if (!unit) return ''
  return unit.toLowerCase()
}