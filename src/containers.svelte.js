import { tick } from 'svelte';
import { observeWorkspaceBreakpointFocus } from 'uikit-lit/foundation';
import { isUp, normalize, stackOf, stackTitle } from './container.js';
import { reloadRecipes, recipes } from './recipes.svelte.js';

const compact = matchMedia('(width < 700px)');
const wide = matchMedia('(width >= 900px)');
const names = new Intl.Collator(undefined, { numeric: true, sensitivity: 'base' });

/** The sidebar's places below the stacks. Images, Volumes and Networks need provider inventory (NEOC-615). */
export const places = [
  { key: 'images', label: 'Images', symbol: 'square.stack.3d.up' },
  { key: 'volumes', label: 'Volumes', symbol: 'externaldrive' },
  { key: 'networks', label: 'Networks', symbol: 'point.3.connected.trianglepath.dotted' },
  { key: 'recipes', label: 'Recipes', symbol: 'doc.text' },
];

export const app = $state({
  section: 'containers', stack: '', query: '',
  health: null, rows: null, status: { kind: 'loading', title: 'Loading Containers', message: 'Loading scoped containers…' },
  selection: '', detail: null, detailStatus: '', view: 'details', logs: null, logsError: '',
  resources: null, resourcesError: '',
  primaryOpen: false, showDetail: false, compact: compact.matches, wide: wide.matches,
  busy: '', actionError: '',
});

let listRequest;
let detailRequest;
let logsRequest;
let resourceRequest;
const element = id => document.getElementById(id);
export const focus = async id => { await tick(); element(id)?.focus(); };

/** One request to the app's own API. Changes carry the workspace header the API requires. */
export async function request(path, { signal, ...options } = {}) {
  const response = await fetch(new URL(path, location.href), {
    cache: 'no-store', redirect: 'error', ...options,
    signal: signal ? AbortSignal.any([signal, AbortSignal.timeout(10000)]) : AbortSignal.timeout(10000),
    headers: { accept: 'application/json', ...(options.method ? { 'X-Workspace-Request': '1' } : {}), ...options.headers },
  });
  if (response.status === 204) return undefined;
  const result = await response.json().catch(() => null);
  if (!response.ok || !result) {
    const message = result?.error || 'The request failed.';
    throw Object.assign(new Error(message), { status: response.status, code: result?.code, field: result?.field });
  }
  return result;
}

/** What the provider offers beyond listing and inspecting. The qualified provider reports `list` and `inspect` only. */
export const can = operation => !!app.health?.operations?.includes(operation);
export const lifecycle = () => can('start') && can('stop');
export const containers = () => app.rows ?? [];
export const selected = () => containers().find(record => record.id === app.selection);

/** Compose stacks by name with their containers, from the containers' labels. */
export function stacks() {
  const found = new Map();
  for (const record of containers()) {
    const stack = stackOf(record);
    if (stack) found.set(stack, (found.get(stack) ?? 0) + 1);
  }
  return [...found].sort(([a], [b]) => names.compare(a, b)).map(([name, size]) => ({ name, title: stackTitle(name), size }));
}

/** A place's count: inventory the provider reports, and the recipes the app keeps. */
export function placeCount(key) {
  if (key === 'recipes') return recipes.list?.length ?? '';
  return can(key) ? app.health?.inventory?.[key] ?? '' : '';
}

export const showsContainers = () => app.section === 'containers';
export function sectionLabel() {
  if (app.section === 'containers') return app.stack ? stackTitle(app.stack) : 'All Containers';
  return places.find(place => place.key === app.section).label;
}

/** The place the provider's Docker runs: this node for a local socket, otherwise its host. */
export function dockerPlace() {
  const endpoint = app.health?.docker?.endpoint;
  if (!endpoint || endpoint.startsWith('unix:') || endpoint.startsWith('npipe:')) return 'This Node';
  try { return new URL(endpoint).hostname || 'This Node'; } catch { return 'This Node'; }
}

export function scopeLabel() {
  const scope = app.health?.scope;
  return scope?.value ? 'Scoped to ' + scope.value : 'Operator-managed connection';
}

const query = () => app.query.trim().toLocaleLowerCase();
const matches = record => !query() || record.name.toLocaleLowerCase().includes(query())
  || (record.image || '').toLocaleLowerCase().includes(query());
const inPlace = record => !app.stack || stackOf(record) === app.stack;

/** The chosen stack's or every container, searched by name and image, in natural name order. */
export function visible() {
  return containers().filter(record => inPlace(record) && matches(record)).sort((a, b) => names.compare(a.name, b.name));
}

export function summary() {
  const shown = visible();
  if (!shown.length) return query() ? 'No containers match “' + app.query.trim() + '”.' : 'No containers';
  // As on the card: restarting containers count as running (their switch is on).
  const running = shown.filter(isUp).length;
  return shown.length + (shown.length === 1 ? ' container' : ' containers') + ' · ' + running + ' running';
}

const showingCompactDetail = () => compact.matches && app.showDetail && showsContainers();

export function setPrimaryOpen(open, moveFocus = true) {
  app.primaryOpen = open && !wide.matches;
  if (!moveFocus) return;
  if (app.primaryOpen) {
    void tick().then(() => element('sidebar').querySelector('[aria-current=true]')?.focus());
  } else {
    void focus(showingCompactDetail() ? 'inspector-title' : 'sidebar-toggle');
  }
}

export function showList(moveFocus = true) {
  app.showDetail = false;
  if (moveFocus) void focus(app.selection && selected() && visible().includes(selected()) ? 'row-' + app.selection : 'inventory-title');
}

function clearSelection() {
  detailRequest?.abort();
  logsRequest?.abort();
  app.selection = '';
  app.detail = null;
  app.detailStatus = '';
  app.logs = null;
  app.actionError = '';
  showList(false);
}

/** Open a sidebar place: All Containers, a stack, a Docker inventory or the recipes. */
export function choose(section, stack = '') {
  app.section = section;
  app.stack = stack;
  if (app.selection && (section !== 'containers' || !visible().some(record => record.id === app.selection))) clearSelection();
  app.showDetail = false;
  setPrimaryOpen(false, false);
  void focus('inventory-title');
  if (section === 'recipes') void reloadRecipes();
  else if (section !== 'containers') void readResources(section);
}

export function search(text) {
  app.query = text;
  if (app.selection && !visible().some(record => record.id === app.selection)) clearSelection();
}

/** Open a container in the inspector: on Logs where the provider has them (story 003), otherwise on Details. */
export function open(id) {
  if (id !== app.selection) {
    app.actionError = '';
    app.logs = null;
    app.view = can('logs') ? 'logs' : 'details';
  }
  app.selection = id;
  app.showDetail = true;
  app.detail = null;
  app.detailStatus = 'Loading container…';
  void inspect(id);
  void focus('inspector-title');
}

export function setView(view) {
  app.view = view;
  if (view === 'logs') void readLogs();
}

async function inspect(id) {
  detailRequest?.abort();
  const controller = new AbortController();
  detailRequest = controller;
  try {
    const { container } = await request('api/workspace/containers/' + id, { signal: controller.signal });
    if (controller.signal.aborted || app.selection !== id) return;
    app.detail = { ...selected(), ...normalize(container) };
    app.detailStatus = '';
    if (app.view === 'logs') void readLogs();
  } catch (error) {
    if (controller.signal.aborted || app.selection !== id) return;
    app.detail = null;
    app.detailStatus = error.message;
  }
}

/** The last lines the container wrote, read again while it runs (story 003). */
async function readLogs() {
  const id = app.selection;
  if (!id || !can('logs') || logsRequest) return;
  const controller = new AbortController();
  logsRequest = controller;
  try {
    const { lines } = await request('api/workspace/containers/' + id + '/logs', { signal: controller.signal });
    if (app.selection !== id) return;
    app.logs = Array.isArray(lines) ? lines.map(String) : [];
    app.logsError = '';
  } catch (error) {
    if (!controller.signal.aborted && app.selection === id) app.logsError = error.message;
  } finally {
    if (logsRequest === controller) logsRequest = undefined;
  }
}

async function readResources(kind) {
  resourceRequest?.abort();
  app.resources = null;
  app.resourcesError = '';
  if (!can(kind)) return;
  const controller = new AbortController();
  resourceRequest = controller;
  try {
    const result = await request('api/workspace/' + kind, { signal: controller.signal });
    if (app.section !== kind) return;
    app.resources = (Array.isArray(result[kind]) ? result[kind] : []).filter(item => typeof item?.name === 'string')
      .sort((a, b) => names.compare(a.name, b.name));
  } catch (error) {
    if (!controller.signal.aborted && app.section === kind) app.resourcesError = error.message;
  }
}

/** Read the scope again: the provider's health, then its containers. Docker being unreachable is a state (decision 002). */
export async function refresh() {
  if (listRequest) return;
  const controller = new AbortController();
  listRequest = controller;
  if (!app.rows) app.status = { kind: 'loading', title: 'Loading Containers', message: 'Loading scoped containers…' };
  try {
    const health = await request('api/workspace/docker', { signal: controller.signal });
    const result = await request('api/workspace/containers', { signal: controller.signal });
    app.health = health;
    app.health.scope = result.scope || health.scope;
    app.rows = (Array.isArray(result.containers) ? result.containers : []).flatMap(record => {
      try { return [normalize(record)]; } catch { return []; }
    });
    app.status = null;
    if (app.stack && !stacks().some(stack => stack.name === app.stack)) app.stack = '';
    const open = selected();
    if (app.selection && !open) clearSelection();
    else if (open && !app.busy) {
      void inspect(open.id);
    }
  } catch (error) {
    if (controller.signal.aborted) return;
    app.rows = null;
    app.detail = null;
    app.detailStatus = '';
    app.status = { kind: 'unavailable', title: 'Docker Unavailable', message: error.message };
  } finally {
    if (listRequest === controller) listRequest = undefined;
  }
}

/** Start, stop or restart the open container and show what Docker reports after (story 005). */
export async function perform(id, action) {
  app.busy = id;
  app.actionError = '';
  try {
    const { container } = await request('api/workspace/containers/' + id + '/' + action, { method: 'POST' });
    const record = normalize(container);
    app.rows = containers().map(entry => entry.id === id ? { ...entry, ...record } : entry);
    if (app.selection === id) {
      app.detail = { ...app.detail, ...record };
      if (app.view === 'logs') void readLogs();
    }
  } catch (error) {
    app.actionError = error.message || 'Docker didn’t make the change.';
  } finally {
    if (app.busy === id) app.busy = '';
  }
}

/** The row switch: on starts (or resumes) the container, off stops it (decision 009). */
export const toggle = (record, on) => perform(record.id, on ? 'start' : 'stop');

export function start() {
  const stopObserving = observeWorkspaceBreakpointFocus(element('workspace'), {
    breakpoints: [wide, compact],
    onChange(breakpoint) {
      app.compact = compact.matches;
      app.wide = wide.matches;
      if (breakpoint === wide || app.primaryOpen) setPrimaryOpen(false, false);
    },
    fallback(previousFocus) {
      const compactDetail = showingCompactDetail();
      if (previousFocus === element('sidebar-toggle') || element('sidebar').contains(previousFocus)) {
        if (wide.matches) return element('sidebar-title');
        if (!compactDetail) return element('sidebar-toggle');
      }
      return element(compactDetail || previousFocus === element('back') ? 'inspector-title' : 'inventory-title');
    },
  });
  const escape = event => {
    if (event.key !== 'Escape' || document.querySelector('dialog[open]')) return;
    if (app.primaryOpen) setPrimaryOpen(false);
    else if (showingCompactDetail()) showList();
  };
  const visibility = () => { if (!document.hidden) void refresh(); };
  document.addEventListener('keydown', escape);
  window.addEventListener('online', refresh);
  document.addEventListener('visibilitychange', visibility);
  // Docker is read live (decision 006): the scope every five seconds, an open container's output every two.
  const timer = setInterval(refresh, 5000);
  const logTimer = setInterval(() => {
    if (app.view === 'logs' && app.detail && isUp(app.detail) && !document.hidden) void readLogs();
  }, 2000);
  void refresh();
  void reloadRecipes();
  return () => {
    stopObserving();
    clearInterval(timer);
    clearInterval(logTimer);
    document.removeEventListener('keydown', escape);
    window.removeEventListener('online', refresh);
    document.removeEventListener('visibilitychange', visibility);
  };
}
