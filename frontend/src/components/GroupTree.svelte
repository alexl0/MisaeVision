<script>
  import { onMount } from 'svelte'
  import { getGroupTree } from '../api.js'

  let { onSelect } = $props()

  let tree = $state([])
  let search = $state('')
  let expanded = $state(new Set())

  onMount(async () => {
    try {
      tree = await getGroupTree()
    } catch { tree = [] }
  })

  function filterTree(nodes, q) {
    if (!q) return { filtered: nodes, any: true }
    const out = []
    let anyMatch = false
    for (const n of nodes) {
      let matchHere = false
      if (n.groups) {
        for (const g of n.groups) {
          if (g.name.toLowerCase().includes(q)) { matchHere = true; break }
        }
      }
      const childRes = n.children ? filterTree(n.children, q) : { filtered: [], any: false }
      if (matchHere || childRes.any) {
        out.push({
          ...n,
          groups: matchHere ? n.groups : [],
          children: childRes.any ? childRes.filtered : [],
        })
        anyMatch = true
      }
    }
    return { filtered: out, any: anyMatch }
  }

  let filteredTree = $derived.by(() => {
    if (!search.trim()) return null
    const q = search.toLowerCase().trim()
    return filterTree(tree, q).filtered
  })

  let allExpanded = $derived.by(() => {
    if (!filteredTree) return false
    return true
  })

  function toggle(key) {
    const s = new Set(expanded)
    if (s.has(key)) s.delete(key)
    else s.add(key)
    expanded = s
  }

  function select(g) {
    onSelect(g)
  }
</script>

<div class="group-tree">
  <input class="tree-search" type="text" placeholder="Filtrar grupos…" bind:value={search} />

  <div class="tree-view">
    {#each (filteredTree || tree) as cat}
      {#snippet TreeNode(cat, level)}
        <div class="tree-cat" style="padding-left: {level * 14 + 4}px">
          <div class="cat-header" onclick={() => toggle(cat.name)} onkeydown={(e) => { if (e.key === 'Enter') toggle(cat.name) }} role="button" tabindex="0">
            <span class="arrow">{expanded.has(cat.name) || allExpanded ? '▼' : '▶'}</span>
            <span class="cat-name">{cat.name !== '_Otros' ? cat.name : 'Otros'}</span>
            <span class="cat-count">{cat.total} prods</span>
          </div>
          {#if expanded.has(cat.name) || allExpanded}
            {#if cat.groups?.length}
              <div class="cat-groups">
                {#each cat.groups as g}
                  <button class="group-item" onclick={() => select(g)}>
                    <span class="gi-name">{g.name}</span>
                    <span class="gi-count">{g.count} prods</span>
                  </button>
                {/each}
              </div>
            {/if}
            {#if cat.children?.length}
              {#each cat.children as child}
                {@render TreeNode(child, level + 1)}
              {/each}
            {/if}
          {/if}
        </div>
      {/snippet}
      {@render TreeNode(cat, 0)}
    {/each}
  </div>
</div>

<style>
  .group-tree {
    max-height: 400px;
    overflow-y: auto;
    min-width: 260px;
  }
  .tree-search {
    width: 100%;
    padding: 6px 10px;
    border: 1px solid var(--border);
    border-radius: 6px;
    font-size: 0.8rem;
    background: var(--bg);
    color: var(--text);
    margin-bottom: 6px;
  }
  .tree-search:focus { outline: none; border-color: var(--green); }
  .tree-cat { margin: 1px 0; }
  .cat-header {
    display: flex;
    align-items: center;
    gap: 6px;
    padding: 5px 6px;
    border-radius: 6px;
    cursor: pointer;
    font-size: 0.8rem;
    transition: background 0.1s;
  }
  .cat-header:hover { background: var(--bg-secondary); }
  .arrow { font-size: 0.6rem; color: var(--text-secondary); width: 10px; flex-shrink: 0; }
  .cat-name { flex: 1; font-weight: 600; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
  .cat-count { font-size: 0.7rem; color: var(--text-secondary); white-space: nowrap; }
  .cat-groups { display: flex; flex-direction: column; }
  .group-item {
    display: flex;
    align-items: center;
    gap: 6px;
    width: 100%;
    padding: 4px 6px 4px 22px;
    border: none;
    background: none;
    cursor: pointer;
    font-size: 0.8rem;
    color: var(--text);
    border-radius: 4px;
    text-align: left;
    font-family: inherit;
  }
  .group-item:hover { background: var(--green-light); }
  .gi-name { flex: 1; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
  .gi-count { font-size: 0.7rem; color: var(--text-secondary); white-space: nowrap; flex-shrink: 0; }
</style>
