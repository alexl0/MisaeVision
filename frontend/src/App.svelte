<script>
  import { cart, page } from './stores.js'
  import NavBar from './components/NavBar.svelte'
  import Search from './pages/Search.svelte'
  import ProductDetail from './pages/ProductDetail.svelte'
  import ShoppingList from './pages/ShoppingList.svelte'

  let current = $state('search')
  let detailId = $state(null)

  page.subscribe(v => current = v)

  function onNavigate(product) {
    detailId = product.id
    page.set('detail')
  }

  function onBack() {
    page.set('search')
  }
</script>

<NavBar />
<main>
  {#if current === 'search'}
    <Search {onNavigate} />
  {:else if current === 'detail'}
    <ProductDetail productId={detailId} {onBack} />
  {:else if current === 'cart'}
    <ShoppingList />
  {/if}
</main>

<style>
  main { min-height: calc(100vh - 56px); }
</style>