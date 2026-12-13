<script>
  import { onMount } from 'svelte'
  import CategoryNode from './CategoryNode.svelte'

  let { node, selectedId, onSelect, defaultOpen = false } = $props()

  // `defaultOpen` es solo el valor inicial; se copia al montar para que el
  // usuario pueda plegar/desplegar sin que el prop lo pise (y sin el aviso
  // de Svelte sobre leer estado reactivo en la inicializacion).
  let localOpen = $state(false)
  onMount(() => { localOpen = defaultOpen })

  function hasActiveChild() {
    if (!selectedId) return false
    if (node.children?.some(c => c.id === selectedId)) return true
    return node.children?.some(c => {
      let stack = [...(c.children || [])]
      while (stack.length) {
        let n = stack.pop()
        if (n.id === selectedId) return true
        if (n.children) stack.push(...n.children)
      }
      return false
    })
  }

  let isSelected = $derived(node.id === selectedId)

  function handleClick() {
    if (node.children?.length) {
      localOpen = !localOpen
    }
    onSelect(node)
  }
</script>

<div class="cat-node">
  <div class={`cat-summary${isSelected ? ' selected' : ''}`} role="button" tabindex="0" onclick={handleClick} onkeydown={(e) => { if (e.key === 'Enter') handleClick() }}>
    {#if node.children?.length}
      <span class="cat-arrow" class:open={localOpen}>▸</span>
    {:else}
      <span class="cat-arrow cat-arrow-hidden">▸</span>
    {/if}
    <span class="cat-name">{node.name}</span>
    <span class="cat-count">{node.product_count}</span>
  </div>
  {#if node.children?.length}
    <div class="cat-children" class:open={localOpen}>
      {#each node.children as child (child.id)}
        <CategoryNode node={child} {selectedId} {onSelect} {defaultOpen} />
      {/each}
    </div>
  {/if}
</div>

<style>
  .cat-node {
    font-size: 0.8rem;
  }
  .cat-summary {
    display: flex;
    align-items: center;
    gap: 6px;
    padding: 5px 8px;
    border-radius: 6px;
    cursor: pointer;
    user-select: none;
    transition: background 0.1s;
  }
  .cat-summary:hover {
    background: var(--green-light);
  }
  .cat-summary.selected {
    background: var(--green-light);
    border: 2px solid var(--green);
    font-weight: 700;
  }
  .cat-arrow {
    color: var(--text-secondary);
    font-size: 0.65rem;
    width: 12px;
    flex-shrink: 0;
    transition: transform 0.15s;
  }
  .cat-arrow.open {
    transform: rotate(90deg);
  }
  .cat-arrow-hidden {
    visibility: hidden;
  }
  .cat-name {
    flex: 1;
    color: var(--text);
  }
  .cat-count {
    color: var(--text-secondary);
    font-size: 0.75rem;
    white-space: nowrap;
  }
  .cat-children {
    margin-left: 14px;
    border-left: 2px solid var(--border);
    padding-left: 2px;
    display: none;
  }
  .cat-children.open {
    display: block;
  }
</style>
