<script>
  let { value = $bindable(''), onchange } = $props()
  let timer

  function handleInput() {
    clearTimeout(timer)
    timer = setTimeout(() => onchange(value.trim()), 300)
  }

  function handleKeydown(e) {
    if (e.key === 'Enter') onchange(value.trim())
  }
</script>

<div class="search-bar">
  <span class="icon">🔍</span>
  <input
    type="text"
    placeholder="Buscar producto… ej. leche, arroz, aceite"
    bind:value
    oninput={handleInput}
    onkeydown={handleKeydown}
  />
  {#if value}
    <button class="clear" onclick={() => { value = ''; onchange('') }}>✕</button>
  {/if}
</div>

<style>
  .search-bar {
    display: flex;
    align-items: center;
    gap: 10px;
    background: var(--card);
    border: 2px solid var(--border);
    border-radius: 12px;
    padding: 8px 16px;
    transition: border-color 0.15s;
  }
  .search-bar:focus-within { border-color: var(--green); }
  .icon { font-size: 1.2rem; }
  input {
    flex: 1;
    border: none;
    outline: none;
    background: transparent;
    font-size: 1rem;
    padding: 4px 0;
  }
  .clear {
    background: none;
    border: none;
    cursor: pointer;
    font-size: 1rem;
    color: var(--text-secondary);
    padding: 4px;
  }
</style>