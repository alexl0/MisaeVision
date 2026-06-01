const BASE = '/api'

export async function search(q, supermarket = null, limit = 20) {
  const params = new URLSearchParams({ q, limit })
  if (supermarket) params.set('supermarket', supermarket)
  const r = await fetch(`${BASE}/search?${params}`)
  return r.json()
}

export async function getProduct(id) {
  const r = await fetch(`${BASE}/products/${id}`)
  return r.json()
}

export async function getSupermarkets() {
  const r = await fetch(`${BASE}/supermarkets`)
  return r.json()
}