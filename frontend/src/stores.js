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
