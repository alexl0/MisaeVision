const BASE = '/api'

export async function search(q, opts = {}) {
  const { supermarkets, brand, category_id, category_name, sort_by, order, limit, offset } = { limit: 20, offset: 0, ...opts }
  const params = new URLSearchParams({ q, limit: String(limit), offset: String(offset) })
  if (supermarkets && supermarkets.length > 0) params.set('supermarkets', supermarkets.join(','))
  if (brand) params.set('brand', brand)
  if (category_id) params.set('category_id', category_id)
  if (category_name) params.set('category_name', category_name)
  if (sort_by) params.set('sort_by', sort_by)
  if (order) params.set('order', order)
  const r = await fetch(`${BASE}/search?${params}`)
  return r.json()
}

export async function getCategories(supermarket = null) {
  const params = new URLSearchParams()
  if (supermarket) params.set('supermarket', supermarket)
  const r = await fetch(`${BASE}/categories?${params}`)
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

export async function getBrands(q, supermarket = null) {
  const params = new URLSearchParams({ q })
  if (supermarket) params.set('supermarket', supermarket)
  const r = await fetch(`${BASE}/brands?${params}`)
  return r.json()
}

export async function optimizeCart(items) {
  const r = await fetch(`${BASE}/cart/optimize`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(items),
  })
  return r.json()
}

export async function getMatchings(page = 1, perPage = 50, opts = {}) {
  const { method, sort_by, min_confidence, q } = { method: 'product_matcher', sort_by: 'group_size', min_confidence: 0, q: '', ...opts }
  const params = new URLSearchParams({ page: String(page), per_page: String(perPage), method, sort_by })
  if (min_confidence > 0) params.set('min_confidence', String(min_confidence))
  if (q) params.set('q', q)
  const r = await fetch(`${BASE}/matchings?${params}`)
  return r.json()
}

export async function getMatchingsStats() {
  const r = await fetch(`${BASE}/matchings/stats`)
  return r.json()
}

export async function getStats() {
  const r = await fetch(`${BASE}/stats`)
  return r.json()
}