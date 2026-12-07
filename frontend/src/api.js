const BASE = '/api'

export async function search(q, opts = {}) {
  const { supermarkets, brand, category_id, category_name, group, sort_by, order, limit, offset } = { limit: 20, offset: 0, ...opts }
  const params = new URLSearchParams({ q, limit: String(limit), offset: String(offset) })
  if (supermarkets && supermarkets.length > 0) params.set('supermarkets', supermarkets.join(','))
  if (brand) params.set('brand', brand)
  if (category_id) params.set('category_id', category_id)
  if (category_name) params.set('category_name', category_name)
  if (group) params.set('group', group)
  if (sort_by) params.set('sort_by', sort_by)
  if (order) params.set('order', order)
  const r = await fetch(`${BASE}/search?${params}`)
  return r.json()
}

const _categoryCache = {}

export async function getCategories(supermarket = null) {
  const key = supermarket || '__all__'
  if (_categoryCache[key]) return _categoryCache[key]
  const params = new URLSearchParams()
  if (supermarket) params.set('supermarket', supermarket)
  const r = await fetch(`${BASE}/categories?${params}`)
  const data = await r.json()
  _categoryCache[key] = data
  return data
}

export async function getProduct(id, opts = {}) {
  const { matches_offset = 0, matches_limit = 20, matches_q = '', matches_supermarkets = '', matches_group = '', matches_sort_by = 'unit_price', matches_order = 'asc' } = opts
  const params = new URLSearchParams({ matches_offset: String(matches_offset), matches_limit: String(matches_limit) })
  if (matches_q) params.set('matches_q', matches_q)
  if (matches_supermarkets) params.set('matches_supermarkets', matches_supermarkets)
  if (matches_group) params.set('matches_group', matches_group)
  if (matches_sort_by !== 'unit_price') params.set('matches_sort_by', matches_sort_by)
  if (matches_order !== 'asc') params.set('matches_order', matches_order)
  const r = await fetch(`${BASE}/products/${id}?${params}`)
  return r.json()
}

let _supermarketCache = null

export async function getSupermarkets() {
  if (_supermarketCache) return _supermarketCache
  const r = await fetch(`${BASE}/supermarkets`)
  const data = await r.json()
  _supermarketCache = data
  return data
}

export async function getBrands(q, supermarket = null) {
  const params = new URLSearchParams(q ? { q } : {})
  if (supermarket) params.set('supermarket', supermarket)
  const r = await fetch(`${BASE}/brands?${params}`)
  return r.json()
}

let _allBrands = null
export async function getAllBrands(force = false) {
  if (_allBrands && !force) return _allBrands
  const data = await getBrands('')
  _allBrands = data.brands || []
  return _allBrands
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
  const { q, searchBy } = { q: '', searchBy: 'group', ...opts }
  const params = new URLSearchParams({ page: String(page), per_page: String(perPage) })
  if (q) params.set('q', q)
  params.set('search_by', searchBy)
  const r = await fetch(`${BASE}/matchings?${params}`)
  return r.json()
}

export async function getMatchingsStats() {
  const r = await fetch(`${BASE}/matchings/stats`)
  return r.json()
}

let _groupTreeCache = null

export async function getGroupTree(force = false) {
  if (_groupTreeCache && !force) return _groupTreeCache
  const r = await fetch(`${BASE}/groups/tree`)
  const data = await r.json()
  _groupTreeCache = data.tree
  return data.tree
}

export async function suggestMatchingsGroups(q, limit = 10) {
  const params = new URLSearchParams({ q, limit: String(limit) })
  const r = await fetch(`${BASE}/matchings/suggest?${params}`)
  return r.json()
}

export async function getStats() {
  const r = await fetch(`${BASE}/stats`)
  return r.json()
}

export async function getOffers({ limit = 50, offset = 0, supermarket = '', food = true } = {}) {
  const params = new URLSearchParams({ limit: String(limit), offset: String(offset) })
  if (supermarket) params.set('supermarket', supermarket)
  if (!food) params.set('food', 'false')
  const r = await fetch(`${BASE}/offers?${params}`)
  return r.json()
}

export async function getBasket(kind = 'household') {
  const r = await fetch(`${BASE}/basket?kind=${encodeURIComponent(kind)}`)
  return r.json()
}

export async function getProductsBatch(ids) {
  if (!ids || ids.length === 0) return { products: [] }
  const params = new URLSearchParams({ ids: ids.join(',') })
  const r = await fetch(`${BASE}/products-batch?${params}`)
  return r.json()
}

// ── Shared lists ─────────────────────────────────────────────────────────

export async function createList(payload) {
  const r = await fetch(`${BASE}/lists`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(payload),
  })
  return r.json()
}

export async function getList(token) {
  const r = await fetch(`${BASE}/lists/${encodeURIComponent(token)}`)
  if (!r.ok) {
    const err = new Error(r.status === 404 ? 'list not found' : 'list error')
    err.status = r.status
    throw err
  }
  return r.json()
}

export async function upsertListItem(token, item) {
  const r = await fetch(`${BASE}/lists/${encodeURIComponent(token)}/items`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(item),
  })
  return r.json()
}

export async function deleteListItem(token, productId) {
  const r = await fetch(`${BASE}/lists/${encodeURIComponent(token)}/items/${encodeURIComponent(productId)}`, {
    method: 'DELETE',
  })
  return r.json()
}

export async function renameList(token, name) {
  const r = await fetch(`${BASE}/lists/${encodeURIComponent(token)}`, {
    method: 'PATCH',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ name }),
  })
  return r.json()
}

export async function deleteList(token) {
  const r = await fetch(`${BASE}/lists/${encodeURIComponent(token)}`, {
    method: 'DELETE',
  })
  return r.json()
}