export function pct(v) {
  if (v == null) return '—%'
  return `${(Number(v) * 100).toFixed(0)}%`
}

export function formatPrice(val) {
  if (val == null) return '—'
  const n = Number(val)
  if (!Number.isFinite(n)) return '—'
  const rounded = Math.round(n * 10000) / 10000
  const str = String(rounded)
  const dotIdx = str.indexOf('.')
  const decimalPlaces = dotIdx === -1 ? 0 : str.length - dotIdx - 1
  // España: coma decimal y punto de miles (0,79 € · 1.234,56 €).
  return rounded.toLocaleString('es-ES', {
    minimumFractionDigits: Math.max(decimalPlaces, 2),
    maximumFractionDigits: Math.max(decimalPlaces, 2),
  })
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

const KNOWN_UNITS = new Set(['kg', 'l', 'ud.', 'docena', 'm', 'lavado', 'cápsulas'])

function normalizeUnit(unit) {
  if (!unit) return ''
  const u = String(unit).toLowerCase()
  // Nunca mostrar "EUR/30 huevos": si no es una unidad canónica, se oculta.
  return KNOWN_UNITS.has(u) ? u : ''
}