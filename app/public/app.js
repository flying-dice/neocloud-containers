/* global Framework7 */
"use strict";

const app = new Framework7({ el: "#app", theme: "ios", darkMode: "auto" });
const get = (selector) => document.querySelector(selector);
const editor = app.popup.create({ el: ".recipe-popup", closeByBackdropClick: false });
const form = get("#recipe-form");
const imageName = get("#image-name");
const dockerfile = get("#dockerfile");
const saveButton = get("#save-recipe");
const deleteButton = get("#delete-recipe");
const list = get("#recipe-list");
const state = { editing: null, busy: false };

async function request(path, options = {}) {
  const response = await fetch(new URL(path, location.href), {
    cache: "no-store",
    ...options,
    headers: { accept: "application/json", ...options.headers },
  });
  if (response.status === 204) return undefined;
  const result = await response.json();
  if (!response.ok) throw Object.assign(new Error(result.error || "The request failed."), { field: result.field });
  return result;
}

function showEditorError(error) {
  const fieldErrors = { name: "#name-error", dockerfile: "#dockerfile-error" };
  const field = error ? error.field : undefined;
  for (const [name, selector] of Object.entries(fieldErrors)) {
    get(selector).textContent = field === name ? error.message : "";
    form.elements.namedItem(name).setAttribute("aria-invalid", String(field === name));
  }
  get("#editor-error").textContent = error && !Object.hasOwn(fieldErrors, field) ? error.message : "";
}

function updateActions() {
  saveButton.disabled = state.busy || !imageName.value.trim() || !dockerfile.value.trim();
  deleteButton.disabled = state.busy;
  get("#close-editor").disabled = state.busy;
}

function editorFor(recipe) {
  state.editing = recipe?.id ?? null;
  get("#editor-title").textContent = recipe ? "Edit Recipe" : "Add Recipe";
  imageName.value = recipe?.name ?? "";
  dockerfile.value = recipe?.dockerfile ?? "";
  deleteButton.hidden = !recipe;
  showEditorError();
  updateActions();
  editor.open();
  imageName.focus();
}

function row(recipe) {
  const item = document.createElement("li");
  const content = document.createElement("div");
  const inner = document.createElement("div");
  const title = document.createElement("div");
  const edit = document.createElement("button");

  content.className = "item-content";
  inner.className = "item-inner";
  title.className = "item-title";
  title.textContent = recipe.name;
  edit.className = "button button-outline button-large";
  edit.type = "button";
  edit.textContent = "Edit";
  edit.setAttribute("aria-label", "Edit " + recipe.name);
  edit.addEventListener("click", async () => {
    edit.disabled = true;
    try {
      editorFor(await request("api/recipes/" + recipe.id));
    } catch (error) {
      app.dialog.alert(error.message, "Couldn’t Open Recipe");
    } finally {
      edit.disabled = false;
    }
  });
  inner.append(title, edit);
  content.append(inner);
  item.append(content);
  return item;
}

async function reloadRecipes() {
  const status = get("#recipe-status");
  const reload = get("#reload-recipes");
  reload.hidden = true;
  status.textContent = "Loading recipes…";
  try {
    const value = await request("api/recipes");
    list.replaceChildren(...value.recipes.map(row));
    const count = value.recipes.length;
    status.textContent = count ? count + " image " + (count === 1 ? "recipe" : "recipes") : "No image recipes yet.";
  } catch {
    status.textContent = list.childElementCount
      ? "Recipes couldn’t be refreshed. Showing the last loaded list."
      : "Recipes couldn’t be loaded.";
    reload.hidden = false;
  }
}

form.addEventListener("input", () => {
  showEditorError();
  updateActions();
});
form.addEventListener("submit", async (event) => {
  event.preventDefault();
  if (saveButton.disabled) return;
  state.busy = true;
  showEditorError();
  updateActions();
  const id = state.editing;
  try {
    await request(id ? "api/recipes/" + id : "api/recipes", {
      method: id ? "PUT" : "POST",
      headers: { "content-type": "application/json" },
      body: JSON.stringify({ name: imageName.value, dockerfile: dockerfile.value }),
    });
    editor.close();
    await reloadRecipes();
  } catch (error) {
    showEditorError(error);
  } finally {
    state.busy = false;
    updateActions();
  }
});
deleteButton.addEventListener("click", () => {
  if (state.busy || !state.editing) return;
  app.dialog.confirm("Removing the recipe keeps any images built from it.", "Remove Recipe?", async () => {
    state.busy = true;
    updateActions();
    try {
      await request("api/recipes/" + state.editing, { method: "DELETE" });
      editor.close();
      await reloadRecipes();
    } catch (error) {
      showEditorError(error);
    } finally {
      state.busy = false;
      updateActions();
    }
  });
});
get("#create-recipe").addEventListener("click", () => editorFor());
get("#close-editor").addEventListener("click", () => editor.close());
get("#reload-recipes").addEventListener("click", reloadRecipes);

request("api/docker").catch((error) => {
  get("#docker-status").textContent = error.message;
});
reloadRecipes();
