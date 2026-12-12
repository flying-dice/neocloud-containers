import { tick } from 'svelte';
import { request } from './containers.svelte.js';

/** Image recipes, kept in the app's own schema: the list, the editor's draft and the one confirmation at a time. */
export const recipes = $state({
  list: null, status: 'Loading recipes…', failed: false,
  editing: null, name: '', dockerfile: '', busy: false, errors: {}, opener: null,
  confirmation: null,
});

let load = 0;

export async function reloadRecipes() {
  const ticket = ++load;
  recipes.failed = false;
  if (!recipes.list) recipes.status = 'Loading recipes…';
  try {
    const { recipes: list } = await request('api/recipes');
    if (ticket !== load) return;
    recipes.list = list;
    recipes.status = list.length ? list.length + (list.length === 1 ? ' image recipe' : ' image recipes') : 'No image recipes yet.';
  } catch (error) {
    if (ticket !== load) return;
    recipes.status = error.message;
    recipes.failed = true;
  }
}

const editor = () => document.getElementById('editor');
const confirmation = () => document.getElementById('confirmation');

export const canSave = () => !recipes.busy && !!recipes.name.trim() && !!recipes.dockerfile.trim();
const dirty = () => recipes.name !== (recipes.editing?.name ?? '') || recipes.dockerfile !== (recipes.editing?.dockerfile ?? '');

export async function openRecipe(recipe, opener) {
  if (recipes.busy || editor().open) return;
  recipes.editing = recipe;
  recipes.name = recipe?.name ?? '';
  recipes.dockerfile = recipe?.dockerfile ?? '';
  recipes.errors = {};
  recipes.opener = opener;
  await tick();
  editor().showModal();
  document.getElementById('image-name').focus();
}

/** Fetch a recipe's Dockerfile, then edit it, if the person is still where they asked. */
export async function editRecipe(summary, opener) {
  opener.disabled = true;
  try {
    const recipe = await request('api/recipes/' + summary.id);
    if (opener.isConnected && !editor().open) await openRecipe(recipe, opener);
  } catch (error) {
    recipes.status = error.message;
  } finally {
    opener.disabled = false;
  }
}

export function edited() {
  recipes.errors = {};
}

export async function ask(title, message, cancel, action, then) {
  if (confirmation().open) return;
  recipes.confirmation = { title, message, cancel, action, then };
  await tick();
  confirmation().showModal();
}

export function answer(confirmed) {
  const then = recipes.confirmation?.then;
  recipes.confirmation = null;
  confirmation().close();
  if (confirmed) then?.();
}

/** Close the editor, asking first when the draft changed. */
export function dismiss() {
  if (recipes.busy) return;
  if (dirty()) void ask('Discard draft?', 'Your changes to this recipe will be lost.', 'Keep editing', 'Discard draft', () => editor().close());
  else editor().close();
}

export function closed() {
  const opener = recipes.opener;
  (opener?.isConnected ? opener : document.getElementById('new-recipe'))?.focus();
}

async function change(method) {
  if (recipes.busy) return;
  recipes.busy = true;
  recipes.errors = {};
  const id = recipes.editing?.id;
  try {
    await request(id ? 'api/recipes/' + id : 'api/recipes', {
      method,
      ...(method === 'DELETE' ? {} : {
        headers: { 'content-type': 'application/json' },
        body: JSON.stringify({ name: recipes.name, dockerfile: recipes.dockerfile }),
      }),
    });
    recipes.opener = null;
    editor().close();
    await reloadRecipes();
  } catch (error) {
    const field = error.field === 'name' || error.field === 'dockerfile' ? error.field : 'form';
    recipes.errors = { [field]: error.message };
  } finally {
    recipes.busy = false;
  }
}

export function save() {
  if (canSave()) void change(recipes.editing ? 'PUT' : 'POST');
}

export function remove() {
  if (recipes.busy || !recipes.editing) return;
  void ask('Remove recipe?', 'Removing ' + recipes.editing.name + ' keeps any images built from it.', 'Cancel', 'Remove recipe',
    () => change('DELETE'));
}
