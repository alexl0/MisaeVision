<script>
  import { onMount } from 'svelte'
  import { cart, page, searchState, sharedToken, rememberList } from './stores.js'
  import NavBar from './components/NavBar.svelte'
  import Search from './pages/Search.svelte'
  import ProductDetail from './pages/ProductDetail.svelte'
  import ShoppingList from './pages/ShoppingList.svelte'
  import Lists from './pages/Lists.svelte'
  import Matchings from './pages/Matchings.svelte'
  import Home from './pages/Home.svelte'
  import Offers from './pages/Offers.svelte'
  import Basket from './pages/Basket.svelte'
  import Stats from './pages/Stats.svelte'
  import Watchlist from './pages/Watchlist.svelte'

  let current = $state('home')
  let detailId = $state(null)
  let returnTo = $state('search')

  page.subscribe(v => current = v)

  onMount(() => {
    const m = window.location.pathname.match(/^\/l\/([^/]+)\/?$/)
    if (m) {
      const token = decodeURIComponent(m[1])
      sharedToken.set(token)
      // Se guarda en "Mis listas"; el nombre real llega al cargarla.
      rememberList(token, 'Lista compartida')
      page.set('cart')
    }
  })

  function onNavigate(product) {
    detailId = product.id
    if (current !== 'detail') returnTo = current
    page.set('detail')
  }

  function onBack() {
    page.set(returnTo)
  }

  function goHome() {
    searchState.set({ query: '', filters: {} })
    page.set('home')
  }
</script>

<NavBar {goHome} />
<main>
  {#if current === 'home'}
    <Home {onNavigate} />
  {:else if current === 'search'}
    <Search {onNavigate} />
  {:else if current === 'offers'}
    <Offers {onNavigate} />
  {:else if current === 'basket'}
    <Basket />
  {:else if current === 'detail'}
    <ProductDetail productId={detailId} {onBack} {onNavigate} />
  {:else if current === 'cart'}
    <ShoppingList {onNavigate} />
  {:else if current === 'lists'}
    <Lists {onNavigate} />
  {:else if current === 'watchlist'}
    <Watchlist {onNavigate} />
  {:else if current === 'matchings'}
    <Matchings {onNavigate} />
  {:else if current === 'stats'}
    <Stats />
  {/if}
</main>

<style>
  main { min-height: calc(100vh - 56px); }
</style>