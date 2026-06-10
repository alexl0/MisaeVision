<script>
  import CategoryNode from './CategoryNode.svelte'

  let { node, selectedId, onSelect } = $props()

  function isSelected() {
    return node.id === selectedId
  }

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

  function onClick(e) {
    e.stopPropagation()
    onSelect(node)
  }
</script>

<details class="cat-node" open={isSelected() || hasActiveChild()}>
  <summary class={`cat-summary${isSelected() ? ' selected' : ''}`} onclick={onClick} role="button" tabindex="0" onkeydown={(e) => { if (e.key === 'Enter') onClick(e) }}>
    <span class="cat-name">{node.name}</span>
    <span class="cat-count">{node.product_count}</span>
  </summary>
  {#if node.children?.length}
    <div class="cat-children">
      {#each node.children as child (child.id)}
        {#if child.product_count > 0 || child.children?.some(gc => gc.product_count > 0)}
          <CategoryNode node={child} {selectedId} {onSelect} />
        {/if}
      {/each}
    </div>
  {/if}
</details>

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
    list-style: none;
  }
  .cat-summary::-webkit-details-marker { display: none; }
  .cat-summary:hover {
    background: var(--green-light);
  }
  .cat-summary::before {
    content: '▸';
    color: var(--text-secondary);
    font-size: 0.65rem;
    transition: transform 0.15s;
    width: 12px;
    flex-shrink: 0;
  }
  .cat-node[open] > .cat-summary::before {
    transform: rotate(90deg);
  }
  .cat-summary.selected {
    background: var(--green-light);
    border: 2px solid var(--green);
    font-weight: 700;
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
  }
</style>