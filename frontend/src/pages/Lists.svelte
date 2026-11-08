<script>
  import { lists, sharedToken, page, activateList, rememberList, forgetList, renameListLocal, replaceCart } from '../stores.js'
  import { createList, renameList, deleteList } from '../api.js'

  let editing = $state('')      // token en edición
  let draftName = $state('')
  let busy = $state('')
  let error = $state('')
  let copied = $state('')
  let creating = $state(false)

  function linkFor(token) {
    return `${window.location.origin}/l/${token}`
  }

  function openList(token) {
    activateList(token)
    page.set('cart')
  }

  async function newList() {
    if (creating) return
    creating = true
    error = ''
    try {
      const r = await createList({ name: 'Nueva lista', items: [] })
      if (!r.token) throw new Error(r.detail || 'error')
      rememberList(r.token, r.name)
      activateList(r.token)
      page.set('cart')
    } catch {
      error = 'No se pudo crear la lista. Inténtalo de nuevo.'
    } finally {
      creating = false
    }
  }

  function startRename(list) {
    editing = list.token
    draftName = list.name || 'Mi lista'
  }

  async function saveRename(list) {
    const name = draftName.trim().slice(0, 120)
    if (!name) return
    busy = list.token
    error = ''
    try {
      const r = await renameList(list.token, name)
      if (!r.ok) throw new Error(r.detail || 'error')
      renameListLocal(list.token, name)
      editing = ''
    } catch {
      error = 'No se pudo renombrar la lista.'
    } finally {
      busy = ''
    }
  }

  async function removeList(list) {
    if (!confirm(`¿Eliminar la lista «${list.name}»? Esta acción no se puede deshacer.`)) return
    const wasActive = $sharedToken === list.token
    busy = list.token
    error = ''
    try {
      await deleteList(list.token)
      forgetList(list.token)
      if (wasActive) replaceCart([])
      if (editing === list.token) editing = ''
    } catch {
      error = 'No se pudo eliminar la lista.'
    } finally {
      busy = ''
    }
  }

  async function copyLink(token) {
    try {
      await navigator.clipboard.writeText(linkFor(token))
      copied = token
      setTimeout(() => { if (copied === token) copied = '' }, 1500)
    } catch {}
  }
</script>

<div class="page">
  <button class="btn btn-outline btn-sm back" onclick={() => page.set('cart')}>← Mi compra</button>
  <div class="head">
    <h1>Mis listas</h1>
    <button class="btn btn-primary" onclick={newList} disabled={creating}>
      {creating ? 'Creando…' : '+ Nueva lista'}
    </button>
  </div>

  <p class="hint">
    Cada lista se comparte con su enlace. Los cambios se sincronizan cada 10 s
    entre quienes tengan el enlace.
  </p>

  {#if error}<p class="error">{error}</p>{/if}

  {#if $lists.length === 0}
    <p class="empty">Todavía no tienes listas guardadas en este dispositivo.</p>
    <p class="empty small">Crea una o abre un enlace compartido y aparecerá aquí.</p>
  {:else}
    <div class="list">
      {#each $lists as list (list.token)}
        <div class="row" class:active={$sharedToken === list.token}>
          <div class="main">
            {#if editing === list.token}
              <input
                class="name-input"
                bind:value={draftName}
                onkeydown={(e) => {
                  if (e.key === 'Enter') saveRename(list)
                  if (e.key === 'Escape') editing = ''
                }}
                maxlength="120"
              />
            {:else}
              <span class="name">{list.name || 'Mi lista'}</span>
              {#if $sharedToken === list.token}<span class="badge">Activa</span>{/if}
            {/if}
            <span class="link">{linkFor(list.token)}</span>
          </div>

          <div class="actions">
            {#if editing === list.token}
              <button class="btn btn-primary btn-sm" onclick={() => saveRename(list)} disabled={busy === list.token}>Guardar</button>
              <button class="btn btn-outline btn-sm" onclick={() => editing = ''}>Cancelar</button>
            {:else}
              <button class="btn btn-primary btn-sm" onclick={() => openList(list.token)}>Abrir</button>
              <button class="btn btn-outline btn-sm" onclick={() => copyLink(list.token)}>
                {copied === list.token ? '✓ Copiado' : 'Copiar enlace'}
              </button>
              <button class="btn btn-outline btn-sm" onclick={() => startRename(list)}>Renombrar</button>
              <button class="btn btn-danger btn-sm" onclick={() => removeList(list)} disabled={busy === list.token}>Eliminar</button>
            {/if}
          </div>
        </div>
      {/each}
    </div>
  {/if}

</div>

<style>
  .back { margin-bottom: 10px; }
  .head { display: flex; align-items: center; justify-content: space-between; gap: 12px; margin-bottom: 8px; }
  h1 { margin: 0; font-size: 1.4rem; }
  .hint { color: var(--text-secondary); font-size: 0.85rem; margin: 0 0 16px; }
  .empty { text-align: center; color: var(--text-secondary); margin: 32px 0 0; }
  .empty.small { font-size: 0.8rem; margin-top: 4px; }
  .error { color: #c62828; font-size: 0.85rem; }

  .list { display: flex; flex-direction: column; gap: 8px; }
  .row {
    display: flex;
    align-items: center;
    gap: 12px;
    flex-wrap: wrap;
    padding: 12px 14px;
    background: var(--card);
    border: 1px solid var(--border);
    border-radius: var(--radius);
  }
  .row.active { border-color: var(--green); }
  .main { flex: 1; min-width: 180px; display: flex; flex-direction: column; gap: 2px; }
  .name { font-weight: 600; font-size: 0.95rem; }
  .name-input {
    padding: 5px 8px;
    border: 1px solid var(--border);
    border-radius: 6px;
    background: var(--bg);
    color: var(--text);
    font-size: 0.9rem;
  }
  .badge {
    align-self: flex-start;
    font-size: 0.65rem;
    text-transform: uppercase;
    letter-spacing: 0.4px;
    color: #fff;
    background: var(--green);
    border-radius: 4px;
    padding: 1px 6px;
  }
  .link { font-size: 0.72rem; color: var(--text-secondary); word-break: break-all; }
  .actions { display: flex; gap: 6px; flex-wrap: wrap; }
</style>
