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

export function formatDateShort(d) {
  if (!d) return ''
  const dt = new Date(d)
  if (Number.isNaN(dt.getTime())) return ''
  const opts = { day: 'numeric', month: 'numeric' }
  if (dt.getFullYear() !== new Date().getFullYear()) opts.year = '2-digit'
  return dt.toLocaleDateString('es-ES', opts)
}

// "Oferta hasta el 12/11" / "Oferta del 1/11 al 12/11"
export function promoText(start, end) {
  if (!end) return 'Oferta'
  const e = formatDateShort(end)
  const s = formatDateShort(start)
  if (s && s !== e) return `Oferta del ${s} al ${e}`
  return `Oferta hasta el ${e}`
}

function normalizeUnit(unit) {
  if (!unit) return ''
  return unit.toLowerCase()
}