import { writable, get } from 'svelte/store'
import { upsertListItem, deleteListItem } from './api.js'

const CART_KEY = 'misaevision_cart'

function persistedStore(key, initial) {
  let value = initial
  try {
    const saved = localStorage.getItem(key)
    if (saved) value = JSON.parse(saved)
  } catch {}
  const store = writable(value)
  store.subscribe(v => {
    try { localStorage.setItem(key, JSON.stringify(v)) } catch {}
  })
  return store
}

export const page = writable('home')
export const cart = persistedStore(CART_KEY, [])
export const sharedToken = persistedStore('misaevision_shared_token', '')
// Colección local de listas compartidas: [{ token, name, updated_at }].
// El token es la única llave; el nombre es una etiqueta local (también se
// guarda en el servidor para que otros dispositivos lo vean).
export const lists = persistedStore('misaevision_lists', [])
export const recentSearches = persistedStore('misaevision_recent_searches', [])
export const watchlist = persistedStore('misaevision_watchlist', [])
export const deviceName = persistedStore('misaevision_device_name', '')
export const searchState = writable({ query: '', filters: {} })
export const navHistory = writable({ from: 'search' })
export const searchCache = writable({})
export const matchingsState = writable({ page: 1, query: '', searchBy: 'group', group: '' })

function syncUpsert(productId, quantity) {
  const token = get(sharedToken)
  if (token) {
    upsertListItem(token, {
      product_id: productId,
      quantity,
      added_by: get(deviceName) || null,
    }).catch(() => {})
  }
}

function syncDelete(productId) {
  const token = get(sharedToken)
  if (token) deleteListItem(token, productId).catch(() => {})
}

export function addToCart(product) {
  const items = get(cart)
  const existing = items.find(i => i.id === product.id)
  const qty = existing ? existing.quantity + 1 : 1
  cart.set(existing
    ? items.map(i => i.id === product.id ? { ...i, quantity: qty } : i)
    : [...items, { ...product, quantity: 1 }])
  syncUpsert(product.id, qty)
}

export function removeFromCart(productId) {
  cart.update(items => items.filter(i => i.id !== productId))
  syncDelete(productId)
}

export function updateQuantity(productId, qty) {
  cart.update(items => {
    if (qty <= 0) return items.filter(i => i.id !== productId)
    return items.map(i => i.id === productId ? { ...i, quantity: qty } : i)
  })
  if (qty <= 0) syncDelete(productId)
  else syncUpsert(productId, qty)
}

export function clearCart() {
  const items = get(cart)
  cart.set([])
  const token = get(sharedToken)
  if (token) items.forEach(i => deleteListItem(token, i.id).catch(() => {}))
}

export function replaceCart(items) {
  cart.set(items || [])
}

// ── Búsquedas recientes y seguimiento (todo local) ───────────────────────
export function addRecentSearch(q) {
  const value = (q || '').trim()
  if (value.length < 2) return
  recentSearches.update(items => [value,
    ...items.filter(x => x.toLowerCase() !== value.toLowerCase())].slice(0, 8))
}

export function clearRecentSearches() {
  recentSearches.set([])
}

export function toggleWatch(product, price) {
  const exists = get(watchlist).some(w => w.id === product.id)
  if (exists) {
    watchlist.update(items => items.filter(w => w.id !== product.id))
    return false
  }
  watchlist.update(items => [{
    id: product.id,
    name: product.name,
    brand: product.brand || null,
    supermarket: product.chain || product.supermarket || null,
    unit: product.unit || null,
    thumbnail_url: product.thumbnail_url || null,
    price: price ?? product.price ?? null,
    added_at: Date.now(),
  }, ...items].slice(0, 100))
  return true
}

export function removeWatch(id) {
  watchlist.update(items => items.filter(w => w.id !== id))
}

// ── Mis listas ────────────────────────────────────────────────────────────

const LIST_LIMIT = 30

export function rememberList(token, name) {
  if (!token) return
  const now = Date.now()
  lists.update(ls => {
    const exists = ls.some(l => l.token === token)
    if (exists) {
      return ls.map(l => l.token === token
        ? { ...l, name: name || l.name, updated_at: now }
        : l)
    }
    return [{ token, name: name || 'Mi lista', updated_at: now }, ...ls].slice(0, LIST_LIMIT)
  })
}

export function forgetList(token) {
  lists.update(ls => ls.filter(l => l.token !== token))
  if (get(sharedToken) === token) sharedToken.set('')
}

export function renameListLocal(token, name) {
  lists.update(ls => ls.map(l => l.token === token ? { ...l, name } : l))
}

// Cambiar de lista: se vacía la cesta local para no sincronizar por error
// artículos de la lista anterior en la nueva (la nueva se carga de la API).
export function activateList(token) {
  sharedToken.set(token)
  cart.set([])
}
