<script>
  import CategoryNode from './CategoryNode.svelte'

  let { node, selectedId, onSelect } = $props()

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

  let isOpen = $derived(node.id === selectedId || hasActiveChild())
  let isSelected = $derived(node.id === selectedId)
</script>

<div class="cat-node">
  <div class={`cat-summary${isSelected ? ' selected' : ''}`} role="button" tabindex="0" onclick={() => onSelect(node)} onkeydown={(e) => { if (e.key === 'Enter') onSelect(node) }}>
    {#if node.children?.length}
      <span class="cat-arrow" class:open={isOpen}>▸</span>
    {:else}
      <span class="cat-arrow cat-arrow-hidden">▸</span>
    {/if}
    <span class="cat-name">{node.name}</span>
    <span class="cat-count">{node.product_count}</span>
  </div>
  {#if node.children?.length}
    <div class="cat-children" class:open={isOpen}>
      {#each node.children as child (child.id)}
        {#if child.product_count > 0 || child.children?.some(gc => gc.product_count > 0)}
          <CategoryNode node={child} {selectedId} {onSelect} />
        {/if}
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