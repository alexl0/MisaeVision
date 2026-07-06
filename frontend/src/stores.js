import { writable } from 'svelte/store'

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
export const searchState = writable({ query: '', filters: {} })
export const navHistory = writable({ from: 'search' })
export const searchCache = writable({})
export const matchingsState = writable({ page: 1, query: '', searchBy: 'group', group: '' })

export function addToCart(product) {
  cart.update(items => {
    const existing = items.find(i => i.id === product.id)
    if (existing) {
      return items.map(i => i.id === product.id ? { ...i, quantity: i.quantity + 1 } : i)
    }
    return [...items, { ...product, quantity: 1 }]
  })
}

export function removeFromCart(productId) {
  cart.update(items => items.filter(i => i.id !== productId))
}

export function updateQuantity(productId, qty) {
  cart.update(items => {
    if (qty <= 0) return items.filter(i => i.id !== productId)
    return items.map(i => i.id === productId ? { ...i, quantity: qty } : i)
  })
}

export function clearCart() {
  cart.set([])
}