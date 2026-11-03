<script>
  let { name = '' } = $props()

  const storeColors = {
    mercadona: '#e53935',
    alimerka: '#1e88e5',
    alcampo: '#43a047',
    lidl: '#1565c0',
    bonpreu: '#f57c00',
    aldi: '#6a1b9a',
    gadisline: '#00838f',
    eroski: '#d81b60',
    familia: '#2e7d32',
    carrefour: '#e65100',
    dia: '#00838f',
    consum: '#ef6c00',
    froiz: '#1565c0',
    spar: '#00a54f',
    ahorramas: '#e30613',
    bm: '#004b93',
    hiperdino: '#f9a825',
  }

  let label = $derived(name.slice(0, 2).toUpperCase())
  let color = $derived(storeColors[name.toLowerCase()] || '#78909c')
</script>

<span class="store-icon" style="background: {color}" title={name}>{label}</span>

<style>
  .store-icon {
    display: inline-flex;
    align-items: center;
    justify-content: center;
    width: 20px;
    height: 20px;
    border-radius: 50%;
    color: #fff;
    font-size: 0.6rem;
    font-weight: 700;
    flex-shrink: 0;
    line-height: 1;
  }
</style>
