import './uikit.js';

const get = (id) => document.getElementById(id);
const workspace = get('workspace');
const access = get('access-code');
const inventory = get('container-list');
const inspect = get('container-detail');
const editor = get('editor');
const confirmation = get('confirmation');
const form = get('recipe-form');
const imageName = get('image-name');
const dockerfile = get('dockerfile');
const wide = matchMedia('(min-width: 900px)');
const compact = matchMedia('(max-width: 699px)');
const docker = { token: '', controller: new AbortController(), rows: [], selected: null, view: 'details', refreshing: false };
let editing = null;
let recipeBusy = false;
let recipeOrigin = null;
let recipeLoad = 0;
let currentConfirmation = null;

function element(tag, className, content) {
  const node = document.createElement(tag);
  if (className) node.className = className;
  if (content !== undefined) node.textContent = content;
  return node;
}

function icon(name, className = '') {
  const symbol = element('ui-image-view');
  symbol.setAttribute('image', name);
  symbol.setAttribute('aria-hidden', 'true');
  const container = element('span', className);
  container.append(symbol);
  return container;
}

async function request(path, options = {}) {
  const response = await fetch(new URL(path, location.href), {
    cache: 'no-store',
    redirect: 'error',
    ...options,
    headers: { accept: 'application/json', ...options.headers },
  });
  if (response.status === 204) return undefined;
  const result = await response.json().catch(() => null);
  if (!response.ok || !result) {
    const message = result?.error || result?.docker?.problem || 'The request failed.';
    throw Object.assign(new Error(message), { status: response.status, code: result?.code, field: result?.field });
  }
  return result;
}

function dockerRequest(path, controller) {
  return request(path, { headers: { authorization: 'Bearer ' + docker.token }, signal: controller.signal });
}

function lostAccess(error) {
  return error.status === 401 || (error.status === 403 && error.code !== 'native-http-not-granted') || error.code === 'access-not-configured';
}

const sectionNames = { containers: 'All Containers', images: 'Images', volumes: 'Volumes', networks: 'Networks', recipes: 'Recipes' };
const sectionButtons = Array.from(get('sidebar').querySelectorAll('[data-section]'));

function toggleSidebar(open, restoreFocus = true) {
  open = open && !wide.matches;
  workspace.dataset.sidebar = open ? 'open' : 'closed';
  get('sidebar-toggle').setAttribute('aria-expanded', String(open));
  get('sidebar').inert = !open && !wide.matches;
  workspace.querySelector('main').inert = open;
  if (open) get('sidebar').querySelector('[aria-current]').focus();
  else if (restoreFocus && !wide.matches) get('sidebar-toggle').focus();
}

function showSection(section) {
  workspace.dataset.section = section;
  workspace.dataset.screen = 'list';
  const name = sectionNames[section];
  get('inventory-title').textContent = section === 'containers' ? 'Containers' : name;
  get('section-label').textContent = name;
  get('wide-section-label').querySelector('span').textContent = name;
  for (const button of sectionButtons) {
    if (button.dataset.section === section) button.setAttribute('aria-current', 'page');
    else button.removeAttribute('aria-current');
  }
  get('lock-docker').hidden = !docker.token;
  get('docker-panel').hidden = section !== 'containers';
  get('recipe-panel').hidden = section !== 'recipes';
  get('create-recipe').hidden = section !== 'recipes';
  get('unavailable-panel').hidden = section === 'containers' || section === 'recipes';
  get('unavailable-copy').textContent = name + ' are unavailable with this Docker provider.';
  toggleSidebar(false, false);
  get('inventory-title').focus();
  if (section === 'recipes') reloadRecipes();
}

get('sidebar-toggle').addEventListener('click', () => toggleSidebar(true));
get('sidebar-close').addEventListener('click', () => toggleSidebar(false));
get('scrim').addEventListener('click', () => toggleSidebar(false));
wide.addEventListener('change', () => toggleSidebar(false, false));
for (const button of sectionButtons) button.addEventListener('click', () => showSection(button.dataset.section));
toggleSidebar(false, false);

const states = {
  running: ['⏵', 'Running'], restarting: ['↻', 'Restarting'], paused: ['Ⅱ', 'Paused'],
  exited: ['■', 'Stopped'], created: ['○', 'Created'], dead: ['×', 'Dead'], removing: ['−', 'Removing'],
};
const sortName = new Intl.Collator(undefined, { numeric: true, sensitivity: 'base' });

function statePill(state) {
  const [glyph, name] = states[state] || ['?', 'Unknown'];
  const pill = element('span', 'pill ' + (Object.hasOwn(states, state) ? state : ''), name);
  const marker = element('span', '', glyph + ' ');
  marker.setAttribute('aria-hidden', 'true');
  pill.prepend(marker);
  return pill;
}

function containerHeading(container) {
  const heading = element('span', 'row-copy');
  heading.append(element('strong', '', container.name), element('span', 'image', container.image || 'Image unavailable'));
  return heading;
}

function row(container) {
  const li = element('li');
  const button = element('button');
  button.type = 'button';
  button.dataset.testid = 'container-row';
  button.dataset.container = container.id;
  if (container.id === docker.selected) button.setAttribute('aria-current', 'true');
  button.append(icon('cube', 'glyph'), containerHeading(container), icon('caret-right', 'chevron'), statePill(container.state));
  button.addEventListener('click', () => openContainer(container));
  li.append(button);
  return li;
}

function clearInspector(status = 'Select a container to inspect it.') {
  docker.selected = null;
  inspect.hidden = true;
  get('container-summary').replaceChildren();
  get('details').replaceChildren();
  get('inspector-status').textContent = status;
  workspace.dataset.screen = 'list';
}

function renderInventory() {
  const query = get('search').value.trim().toLowerCase();
  const visible = docker.rows.filter((container) =>
    container.name.toLowerCase().includes(query) || container.image?.toLowerCase().includes(query));
  if (docker.selected && !visible.some(({ id }) => id === docker.selected)) clearInspector();
  const activeId = document.activeElement?.dataset.container;
  inventory.replaceChildren(...visible.map(row));
  if (activeId) {
    const replacement = Array.from(inventory.querySelectorAll('button')).find(({ dataset }) => dataset.container === activeId);
    (replacement || get('search')).focus();
  }
  get('nav-count').textContent = docker.rows.length;
  const running = visible.filter(({ state }) => state === 'running').length;
  get('docker-status').textContent = visible.length ? visible.length + (visible.length === 1 ? ' container' : ' containers') + ' · ' + running + ' running'
    : query ? 'No containers match “' + get('search').value.trim() + '”.' : 'No containers in this Docker scope.';
}

function lockDocker(message = '', focus = true) {
  docker.controller.abort();
  docker.controller = new AbortController();
  docker.token = '';
  docker.rows = [];
  docker.refreshing = false;
  get('refresh').disabled = false;
  get('unlock-button').disabled = false;
  inventory.replaceChildren();
  clearInspector();
  access.value = '';
  get('search').value = '';
  get('scope').textContent = 'Operator-managed connection';
  get('nav-count').textContent = '';
  get('docker-status').textContent = '';
  get('unlock-status').textContent = '';
  get('unlock-error').textContent = message;
  get('unlock-form').hidden = false;
  get('scoped-inventory').hidden = true;
  get('lock-docker').hidden = true;
  if (focus) {
    if (workspace.dataset.section === 'containers') access.focus();
    else (wide.matches ? get('inventory-title') : get('sidebar-toggle')).focus();
  }
}

async function refreshDocker({ unlocking = false } = {}) {
  if (docker.refreshing || !docker.token) return;
  const controller = docker.controller;
  docker.refreshing = true;
  get('refresh').disabled = true;
  get('unlock-button').disabled = true;
  get('unlock-error').textContent = '';
  get('docker-status').textContent = 'Loading scoped containers…';
  if (unlocking) get('unlock-status').textContent = get('docker-status').textContent;
  try {
    const health = await dockerRequest('api/docker', controller);
    const result = await dockerRequest('api/containers', controller);
    if (controller.signal.aborted) return;
    docker.rows = result.containers.filter(({ id }) => typeof id === 'string' && /^[a-f0-9]{12,64}$/.test(id))
      .sort((first, second) => sortName.compare(first.name, second.name));
    const scope = result.scope || health.scope;
    get('scope').textContent = scope?.value ? 'Scoped to ' + scope.value : 'Operator-managed connection';
    get('unlock-form').hidden = true;
    get('scoped-inventory').hidden = false;
    get('lock-docker').hidden = false;
    renderInventory();
    const selected = docker.rows.find(({ id }) => id === docker.selected);
    if (selected) await openContainer(selected, { focus: false });
    if (unlocking && workspace.dataset.section === 'containers') get('search').focus();
  } catch (error) {
    if (controller.signal.aborted) return;
    if (lostAccess(error)) {
      lockDocker(error.message);
      return;
    }
    docker.rows = [];
    inventory.replaceChildren();
    clearInspector();
    get('nav-count').textContent = '';
    get('unlock-form').hidden = true;
    get('scoped-inventory').hidden = false;
    get('lock-docker').hidden = false;
    get('docker-status').textContent = 'Docker unavailable. ' + error.message;
    if (unlocking && workspace.dataset.section === 'containers') {
      get('refresh').disabled = false;
      get('refresh').focus();
    }
  } finally {
    if (!controller.signal.aborted) {
      get('unlock-status').textContent = '';
      docker.refreshing = false;
      get('refresh').disabled = false;
      get('unlock-button').disabled = false;
    }
  }
}

get('unlock-form').addEventListener('submit', (event) => {
  event.preventDefault();
  const code = access.value.trim();
  if (!code || docker.refreshing) return;
  docker.token = code;
  access.value = '';
  refreshDocker({ unlocking: true });
});
get('lock-docker').addEventListener('click', () => lockDocker());
window.addEventListener('pagehide', () => lockDocker('', false));
get('refresh').addEventListener('click', () => refreshDocker());
get('search').addEventListener('input', () => {
  if (docker.rows.length || !get('docker-status').textContent.startsWith('Docker unavailable.')) renderInventory();
});

function inspectorView(view) {
  docker.view = view;
  get('logs').hidden = view !== 'logs';
  get('details').hidden = view !== 'details';
  for (const button of inspect.querySelectorAll('[data-view]')) {
    button.setAttribute('aria-pressed', String(button.dataset.view === view));
  }
}

function facts(container) {
  const data = [
    ['Container ID', container.id], ['Image', container.image], ['Image ID', container.image_id], ['Created', container.created],
    ['Network mode', container.network_mode], ['Restart policy', container.restart_policy], ['Running', container.running],
    ['Exit code', container.exit_code], ['Published ports', container.published_ports], ['Mounts', container.mounts],
    ['Privileged', container.privileged], ['Read-only root filesystem', container.read_only_rootfs],
    ['Dropped capabilities', container.cap_drop?.join(', ') || 'None reported'],
  ];
  get('details').replaceChildren(...data.flatMap(([label, value]) => [
    element('dt', '', label),
    element('dd', '', typeof value === 'boolean' ? (value ? 'Yes' : 'No') : String(value ?? 'Unavailable')),
  ]));
}

let inspection = 0;
async function openContainer(container, { focus = true } = {}) {
  const controller = docker.controller;
  const ticket = ++inspection;
  const current = () => !controller.signal.aborted && ticket === inspection && docker.selected === container.id;
  if (focus || docker.selected !== container.id) inspectorView('details');
  docker.selected = container.id;
  if (focus) workspace.dataset.screen = 'detail';
  for (const button of inventory.querySelectorAll('button')) {
    if (button.dataset.container === container.id) button.setAttribute('aria-current', 'true');
    else button.removeAttribute('aria-current');
  }
  if (focus) {
    inspect.hidden = true;
    get('inspector-status').textContent = 'Loading container…';
    get('inspector-title').focus();
  }
  try {
    const result = await dockerRequest('api/containers/' + container.id, controller);
    if (!current()) return;
    const summary = get('container-summary');
    summary.replaceChildren(icon('cube', 'glyph'), containerHeading(result.container), statePill(result.container.state));
    facts(result.container);
    get('inspector-status').textContent = '';
    inspect.hidden = false;
  } catch (error) {
    if (!current()) return;
    if (lostAccess(error)) lockDocker(error.message);
    else {
      inspect.hidden = true;
      get('container-summary').replaceChildren();
      get('details').replaceChildren();
      get('inspector-status').textContent = error.message;
    }
  }
}

function backToList() {
  workspace.dataset.screen = 'list';
  (inventory.querySelector('[aria-current="true"]') || get('inventory-title')).focus();
}

get('back').addEventListener('click', backToList);
for (const button of inspect.querySelectorAll('[data-view]')) {
  button.addEventListener('click', () => inspectorView(button.dataset.view));
}
document.addEventListener('keydown', (event) => {
  if (event.key !== 'Escape' || editor.open || confirmation.open) return;
  if (workspace.dataset.sidebar === 'open') toggleSidebar(false);
  else if (compact.matches && workspace.dataset.screen === 'detail') backToList();
});

function recipeRow(recipe) {
  const item = element('li');
  item.dataset.testid = 'recipe-row';
  const edit = element('button');
  edit.type = 'button';
  edit.dataset.testid = 'edit-recipe';
  edit.setAttribute('aria-label', 'Edit ' + recipe.name);
  edit.append(icon('file-text', 'glyph'), element('strong', 'row-copy', recipe.name), element('span', '', 'Edit'));
  edit.addEventListener('click', async () => {
    const clickSection = workspace.dataset.section;
    edit.disabled = true;
    try {
      const value = await request('api/recipes/' + recipe.id);
      if (clickSection === workspace.dataset.section && !editor.open && edit.isConnected) {
        openRecipe(value, edit);
      }
    } catch (error) {
      get('recipe-status').textContent = error.message;
    } finally {
      edit.disabled = false;
    }
  });
  item.append(edit);
  return item;
}

async function reloadRecipes() {
  const ticket = ++recipeLoad;
  const list = get('recipe-list');
  const status = get('recipe-status');
  const reload = get('reload-recipes');
  reload.hidden = true;
  status.textContent = 'Loading recipes…';
  try {
    const { recipes } = await request('api/recipes');
    if (ticket !== recipeLoad) return;
    list.replaceChildren(...recipes.map(recipeRow));
    status.textContent = recipes.length ? recipes.length + (recipes.length === 1 ? ' image recipe' : ' image recipes') : 'No image recipes yet.';
  } catch (error) {
    if (ticket !== recipeLoad) return;
    status.textContent = error.message;
    reload.hidden = false;
  }
}

function editorError(error) {
  const field = error?.field;
  for (const [name, input] of [['name', imageName], ['dockerfile', dockerfile]]) {
    get(name + '-error').textContent = field === name ? error.message : '';
    input.setAttribute('aria-invalid', String(field === name));
  }
  get('editor-error').textContent = error && field !== 'name' && field !== 'dockerfile' ? error.message : '';
}

function updateRecipeActions() {
  get('save-recipe').disabled = recipeBusy || !imageName.value.trim() || !dockerfile.value.trim();
  for (const id of ['close-editor', 'delete-recipe', 'image-name', 'dockerfile']) get(id).disabled = recipeBusy;
}

function openRecipe(recipe, opener) {
  editing = recipe ?? null;
  recipeOrigin = opener;
  get('editor-title').textContent = recipe ? 'Edit recipe' : 'New recipe';
  imageName.value = recipe?.name ?? '';
  dockerfile.value = recipe?.dockerfile ?? '';
  get('delete-recipe').hidden = !recipe;
  editorError();
  updateRecipeActions();
  editor.showModal();
  imageName.focus();
}

function confirmAction(title, message, cancel, action, callback) {
  if (confirmation.open) return;
  get('confirm-title').textContent = title;
  get('confirm-copy').textContent = message;
  get('confirm-cancel').textContent = cancel;
  get('confirm-action').textContent = action;
  currentConfirmation = callback;
  confirmation.showModal();
}
function resolveConfirmation(confirmed) {
  const callback = currentConfirmation;
  currentConfirmation = null;
  confirmation.close();
  if (confirmed) callback();
}
confirmation.addEventListener('submit', (event) => {
  event.preventDefault();
  resolveConfirmation(event.submitter?.value === 'confirm');
});
confirmation.addEventListener('cancel', (event) => {
  event.preventDefault();
  resolveConfirmation(false);
});

function dismissEditor() {
  if (recipeBusy) return;
  const dirty = imageName.value !== (editing?.name ?? '') || dockerfile.value !== (editing?.dockerfile ?? '');
  if (dirty) confirmAction('Discard draft?', 'Your changes to this recipe will be lost.', 'Keep editing', 'Discard draft', () => editor.close());
  else editor.close();
}

editor.addEventListener('cancel', (event) => {
  event.preventDefault();
  dismissEditor();
});
editor.addEventListener('close', () => {
  (recipeOrigin?.isConnected ? recipeOrigin : get('create-recipe')).focus();
});
form.addEventListener('input', () => {
  editorError();
  updateRecipeActions();
});

async function changeRecipe(method) {
  if (recipeBusy) return;
  recipeBusy = true;
  editorError();
  updateRecipeActions();
  const id = editing?.id;
  try {
    await request(id ? 'api/recipes/' + id : 'api/recipes', {
      method,
      ...(method === 'DELETE' ? {} : {
        headers: { 'content-type': 'application/json' },
        body: JSON.stringify({ name: imageName.value, dockerfile: dockerfile.value }),
      }),
    });
    recipeOrigin = get('create-recipe');
    editor.close();
    await reloadRecipes();
  } catch (error) {
    editorError(error);
  } finally {
    recipeBusy = false;
    updateRecipeActions();
  }
}

form.addEventListener('submit', (event) => {
  event.preventDefault();
  if (!get('save-recipe').disabled) changeRecipe(editing ? 'PUT' : 'POST');
});
get('delete-recipe').addEventListener('click', () => {
  if (recipeBusy || !editing) return;
  confirmAction('Remove recipe?', 'Removing ' + editing.name + ' keeps any images built from it.', 'Cancel', 'Remove recipe', () => changeRecipe('DELETE'));
});
get('create-recipe').addEventListener('click', (event) => { if (!recipeBusy) openRecipe(null, event.currentTarget); });
get('close-editor').addEventListener('click', dismissEditor);
get('reload-recipes').addEventListener('click', reloadRecipes);
workspace.inert = false;
