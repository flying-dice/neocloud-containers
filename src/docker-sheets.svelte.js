import { tick } from 'svelte';
import { app, containers, open, refresh, request } from './containers.svelte.js';
import { blankForm, blankRow, check, dockerAddress, request as createRequest } from './container-form.js';
import { normalize } from './container.js';
import { ask } from './recipes.svelte.js';

/** The New Container form (stories 007, 011) and the Docker chooser (story 018). Both need provider operations. */
export const sheets = $state({
  form: blankForm(), banner: '', creating: false, opener: null,
  address: '', connectError: '', connecting: false,
});

const dialog = id => document.getElementById(id);

export const formCheck = () => check(sheets.form, containers().map(record => record.name));

export async function openCreate(opener) {
  if (dialog('create').open) return;
  sheets.form = blankForm();
  sheets.banner = '';
  sheets.opener = opener;
  await tick();
  dialog('create').showModal();
  dialog('create').querySelector('[data-testid=create-image]')?.focus();
}

export const addRow = group => { sheets.form[group].push(blankRow[group]()); };
export const removeRow = (group, index) => { sheets.form[group].splice(index, 1); };

const dirty = () => JSON.stringify(sheets.form) !== JSON.stringify(blankForm());

/** Cancel: a changed form asks once before its values are lost (decision 004). */
export function dismissCreate() {
  if (sheets.creating) return;
  if (dirty()) void ask('Discard this container?', 'The values you typed will be lost.', 'Keep editing', 'Discard', () => dialog('create').close());
  else dialog('create').close();
}

export function createClosed() {
  const opener = sheets.opener;
  if (opener?.isConnected) opener.focus();
}

/** Create: Docker pulls a missing image and starts the container unless Start Now is off; a refusal is a banner and the values stay. */
export async function create() {
  if (sheets.creating || !formCheck().ready) return;
  sheets.creating = true;
  sheets.banner = '';
  const body = createRequest(sheets.form);
  try {
    const { container } = await request('api/workspace/containers', {
      method: 'POST', headers: { 'content-type': 'application/json' }, body: JSON.stringify(body),
    });
    const record = normalize(container);
    sheets.opener = null;
    dialog('create').close();
    // The new container is open in the inspector (story 007): listed at once, shown whatever the stack or search.
    app.rows = [...containers().filter(entry => entry.id !== record.id), record];
    app.stack = '';
    app.query = '';
    open(record.id);
    void refresh();
  } catch (error) {
    sheets.banner = `Couldn’t create “${body.name || body.image}”: ${error.message}`;
    dialog('create').scrollTo?.({ top: 0 });
  } finally {
    sheets.creating = false;
  }
}

/** The address in use: empty means the Docker on this node. */
const currentAddress = () => {
  const endpoint = app.health?.docker?.endpoint || '';
  return /^(tcp|ssh):\/\//.test(endpoint) ? endpoint : '';
};

export async function openConnect(opener) {
  if (dialog('connect').open) return;
  sheets.address = currentAddress();
  sheets.connectError = '';
  sheets.opener = opener;
  await tick();
  dialog('connect').showModal();
  dialog('connect').querySelector('[data-testid=docker-address] input')?.focus();
}

export const addressProblem = () => dockerAddress(sheets.address) ? '' : 'The address is not one Docker can be reached at.';

/** Connect: the provider keeps the chosen Docker between sessions; an empty address returns to this node. */
export async function connect() {
  if (sheets.connecting || addressProblem()) return;
  sheets.connecting = true;
  sheets.connectError = '';
  try {
    await request('api/workspace/docker/endpoint', {
      method: 'PUT', headers: { 'content-type': 'application/json' }, body: JSON.stringify({ address: sheets.address.trim() }),
    });
    dialog('connect').close();
    await refresh();
  } catch (error) {
    sheets.connectError = error.message;
  } finally {
    sheets.connecting = false;
  }
}
