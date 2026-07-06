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

const UNIT_LABELS = {
  'ud': 'ud', 'uds': 'ud', 'unidad': 'ud', 'unidades': 'ud',
  'cápsula': 'ud', 'cápsulas': 'ud', 'capsula': 'ud', 'capsulas': 'ud',
  'kg': 'kg', 'kilo': 'kg', 'kilos': 'kg', 'kilogramo': 'kg',
  'l': 'l', 'litro': 'l', 'litros': 'l',
  'ml': 'l', 'mililitro': 'l', 'cl': 'l',
  'g': 'kg',
  'm': 'm', 'metro': 'm',
  'lavado': 'lavado', 'lavados': 'lavado',
}

function normalizeUnit(unit) {
  if (!unit) return 'kg'
  let key = unit.toLowerCase().replace(/^[./\s]+|[./\s]+$/g, '')
  key = key.replace(/\.$/, '')
  return UNIT_LABELS[key] || key
}

export function formatUnitPrice(val, unit) {
  if (val == null) return ''
  const label = normalizeUnit(unit)
  return `${formatPrice(val)}€/${label}`
}