<script>
  import { answer, canSave, closed, dismiss, edited, recipes, remove, save } from './recipes.svelte.js';

  const cancelled = event => { event.preventDefault(); dismiss(); };
</script>

<dialog class="ui-sheet ui-sheet--form" id="editor" aria-labelledby="editor-title" data-testid="recipe-editor" oncancel={cancelled} onclose={closed}>
  <form class="ui-sheet-form sheet-form" novalidate onsubmit={event => { event.preventDefault(); save(); }}>
    <h2 id="editor-title">{recipes.editing ? 'Edit recipe' : 'New recipe'}</h2>
    <div class="ui-section">
      <label class="ui-section-header" for="image-name">Image name</label>
      <input id="image-name" data-testid="recipe-name" name="name" required autocomplete="off" autocapitalize="none" spellcheck="false"
        placeholder="workspace/app:latest" aria-describedby="name-error" aria-invalid={!!recipes.errors.name} disabled={recipes.busy}
        bind:value={recipes.name} oninput={edited}>
      {#if recipes.errors.name}<p id="name-error" class="ui-sheet-error" role="alert" data-testid="recipe-name-error">{recipes.errors.name}</p>{/if}
    </div>
    <div class="ui-section">
      <label class="ui-section-header" for="dockerfile">Dockerfile</label>
      <textarea id="dockerfile" class="dockerfile" data-testid="recipe-dockerfile" name="dockerfile" required autocapitalize="none"
        spellcheck="false" rows="8" aria-describedby="dockerfile-error" aria-invalid={!!recipes.errors.dockerfile} disabled={recipes.busy}
        bind:value={recipes.dockerfile} oninput={edited}></textarea>
      {#if recipes.errors.dockerfile}
        <p id="dockerfile-error" class="ui-sheet-error" role="alert" data-testid="recipe-dockerfile-error">{recipes.errors.dockerfile}</p>
      {/if}
    </div>
    {#if recipes.errors.form}<p class="ui-sheet-error" role="alert" data-testid="recipe-error">{recipes.errors.form}</p>{/if}
    <footer class="ui-sheet-actions">
      {#if recipes.editing}
        <button class="ui-action-button ui-action-button--danger" type="button" disabled={recipes.busy} data-testid="remove-recipe"
          onclick={remove}>Remove recipe</button>
      {/if}
      <button class="ui-action-button" type="button" disabled={recipes.busy} data-testid="cancel-editor" onclick={dismiss}>Cancel</button>
      <button class="ui-action-button ui-action-button--prominent" type="submit" disabled={!canSave()} data-testid="save-recipe">Save recipe</button>
    </footer>
  </form>
</dialog>

<dialog class="ui-sheet" id="confirmation" aria-labelledby="confirm-title" aria-describedby="confirm-copy" data-testid="confirmation"
  oncancel={event => { event.preventDefault(); answer(false); }}>
  <form method="dialog" onsubmit={event => { event.preventDefault(); answer(event.submitter?.value === 'confirm'); }}>
    <h2 id="confirm-title">{recipes.confirmation?.title}</h2>
    <p id="confirm-copy">{recipes.confirmation?.message}</p>
    <footer class="ui-sheet-actions">
      <!-- svelte-ignore a11y_autofocus (the safe choice takes focus when the question opens) -->
      <button class="ui-action-button" type="submit" value="cancel" data-testid="cancel-confirmation" autofocus>{recipes.confirmation?.cancel}</button>
      <button class="ui-action-button ui-action-button--danger" type="submit" value="confirm" data-testid="confirm-action">{recipes.confirmation?.action}</button>
    </footer>
  </form>
</dialog>
