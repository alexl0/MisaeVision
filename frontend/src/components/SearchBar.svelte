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
    placeholder="Buscar…"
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
    gap: 6px;
    background: var(--card);
    border: 1.5px solid var(--border);
    border-radius: 8px;
    padding: 4px 10px;
    transition: border-color 0.15s;
  }
  .search-bar:focus-within { border-color: var(--green); }
  .icon { font-size: 0.9rem; }
  input {
    flex: 1;
    border: none;
    outline: none;
    background: transparent;
    font-size: 0.85rem;
    padding: 3px 0;
    min-width: 0;
  }
  .clear {
    background: none;
    border: none;
    cursor: pointer;
    font-size: 0.8rem;
    color: var(--text-secondary);
    padding: 2px;
  }
</style>