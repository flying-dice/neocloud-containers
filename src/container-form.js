/** The New Container form (stories 007 and 011): a blank form, its checks and the request it makes. */

export const restartPolicies = [['no', 'No'], ['always', 'Always'], ['unless-stopped', 'Unless Stopped'], ['on-failure', 'On Failure']];

export function blankForm() {
  return {
    image: '', name: '', command: '', entrypoint: '', env: [], showValues: false, ports: [], publishAll: false, mounts: [],
    network: 'bridge', restart: 'no', retries: '', labels: [], workdir: '', user: '', hostname: '', startNow: true,
  };
}

export const blankRow = {
  env: () => ({ name: '', value: '' }),
  labels: () => ({ name: '', value: '' }),
  ports: () => ({ address: '', host: '', container: '', protocol: 'tcp' }),
  mounts: () => ({ kind: 'folder', source: '', target: '', readOnly: false }),
};

const NAME = /^[A-Za-z0-9][A-Za-z0-9_.-]+$/;
const COMPONENT = '[a-z0-9]+(?:(?:[._]|__|-+)[a-z0-9]+)*';
const IMAGE = new RegExp(`^(?:(?:localhost|[a-zA-Z0-9-]+(?:\\.[a-zA-Z0-9-]+)+|[a-zA-Z0-9-]+:[0-9]+)(?::[0-9]+)?/)?${COMPONENT}(?:/${COMPONENT})*`
  + '(?::[A-Za-z0-9_][A-Za-z0-9_.-]{0,127})?(?:@sha256:[a-f0-9]{64})?$');
const NAME_RULE = 'start with a letter or digit, use at least 2 characters, then letters, digits, “.”, “_” or “-”, like web-1.';
const filled = row => Object.entries(row).some(([key, value]) => typeof value === 'string' && value.trim() && key !== 'protocol' && key !== 'kind');
const whole = (text, min, max) => /^\d+$/.test(text) && Number(text) >= min && Number(text) <= max;
const capital = text => text.charAt(0).toLocaleUpperCase() + text.slice(1);

/** Words as a shell splits them: quotes group, a backslash escapes. `null` for an unclosed quote. */
export function shellWords(text) {
  const words = [];
  let word = null;
  let quote = '';
  for (let i = 0; i < text.length; i++) {
    const c = text[i];
    if (quote === "'") {
      if (c === "'") quote = ''; else word += c;
    } else if (quote === '"') {
      if (c === '"') quote = '';
      else if (c === '\\' && i + 1 < text.length && '"\\$`'.includes(text[i + 1])) word += text[++i];
      else word += c;
    } else if (/\s/.test(c)) {
      if (word !== null) words.push(word);
      word = null;
    } else {
      word ??= '';
      if (c === "'" || c === '"') quote = c;
      else if (c === '\\' && i + 1 < text.length) word += text[++i];
      else word += c;
    }
  }
  if (quote) return null;
  if (word !== null) words.push(word);
  return words;
}

function isAddress(text) {
  if (/^(25[0-5]|2[0-4]\d|1?\d?\d)(\.(25[0-5]|2[0-4]\d|1?\d?\d)){3}$/.test(text)) return true;
  try { return text.includes(':') && new URL(`http://[${text}]/`).hostname.length > 2; } catch { return false; }
}

/**
 * The form's problems, one sentence under each group, naming its row among the filled rows; `fields` holds the
 * fields at fault. Empty required fields are not problems: they only keep Create unavailable (decision 008).
 */
export function check(form, taken = []) {
  const errors = {};
  const fields = new Set();
  const fail = (group, field, message) => {
    fields.add(field);
    errors[group] ??= message;
  };
  const image = form.image.trim();
  if (image.length > 512) fail('image', 'image', 'An image name is at most 512 characters.');
  else if (image && !IMAGE.test(image)) {
    fail('image', 'image', `“${image}” isn’t an image name Docker accepts. Use lowercase letters, digits and “.”, “_” or “-”, `
      + 'with “/” between parts, like registry.example/tools:1.');
  }
  const name = form.name.trim();
  if (name && !NAME.test(name)) fail('name', 'name', capital(NAME_RULE));
  else if (name && taken.includes(name)) fail('name', 'name', `A container named “${name}” already exists. Choose another name.`);
  for (const [key, label] of [['command', 'command'], ['entrypoint', 'entrypoint']]) {
    if (form[key].includes('\0')) fail('command', key, `The ${label} contains a NUL character.`);
    else if (shellWords(form[key]) === null) fail('command', key, `The ${label} has an opening quote with no closing quote.`);
  }
  for (const [group, noun] of [['env', 'Variable'], ['labels', 'Label']]) {
    const rows = form[group].map((row, index) => [row, index]).filter(([row]) => filled(row));
    rows.forEach(([row, index], n) => {
      if (!row.name.trim() || /[=\s]/.test(row.name)) {
        fail(group, `${group}.${index}.name`, `${noun} ${n + 1} of ${rows.length}: a name can’t be empty or contain “=” or a space.`);
      }
    });
  }
  const ports = form.ports.map((row, index) => [row, index]).filter(([row]) => filled(row));
  const bound = new Map();
  ports.forEach(([row, index], n) => {
    const where = `Port ${n + 1} of ${ports.length}: `;
    const host = row.host.trim();
    if (!whole(row.container.trim(), 1, 65535)) fail('ports', `ports.${index}.container`, where + 'the container port is a whole number from 1 to 65535.');
    else if (host && !whole(host, 1, 65535)) fail('ports', `ports.${index}.host`, where + 'the host port is empty or a whole number from 1 to 65535.');
    else if (row.address.trim() && !isAddress(row.address.trim())) fail('ports', `ports.${index}.address`, where + 'the host address is an IPv4 or IPv6 address.');
    else if (host && bound.has(host + '/' + row.protocol)) {
      fail('ports', `ports.${index}.host`, where + `host port ${host}/${row.protocol} is already used by port ${bound.get(host + '/' + row.protocol)}.`);
    } else if (host) bound.set(host + '/' + row.protocol, n + 1);
  });
  const mounts = form.mounts.map((row, index) => [row, index]).filter(([row]) => filled(row));
  const targets = new Map();
  mounts.forEach(([row, index], n) => {
    const where = `Mount ${n + 1} of ${mounts.length}: `;
    const source = row.source.trim();
    const target = row.target.trim();
    if (row.kind === 'folder' && !source.startsWith('/')) fail('mounts', `mounts.${index}.source`, where + 'the folder is a whole path, starting with “/”.');
    else if (row.kind === 'volume' && !NAME.test(source)) fail('mounts', `mounts.${index}.source`, where + 'a volume name must ' + NAME_RULE);
    else if (!target.startsWith('/')) fail('mounts', `mounts.${index}.target`, where + 'the target is a whole path, starting with “/”.');
    else if (targets.has(target)) fail('mounts', `mounts.${index}.target`, where + `mount ${targets.get(target)} already uses ${target}.`);
    else targets.set(target, n + 1);
  });
  if (form.restart === 'on-failure' && form.retries.trim() && !whole(form.retries.trim(), 0, 2 ** 31 - 1)) {
    fail('run', 'retries', 'Retries is a whole number, or empty for no limit.');
  }
  if (form.workdir.trim() && !form.workdir.trim().startsWith('/')) fail('other', 'workdir', 'The working folder is a whole path, starting with “/”.');
  return { errors, fields, ready: !!image && !!form.network.trim() && !Object.keys(errors).length };
}

/** The request the provider receives: blank rows dropped, words split as a shell would. */
export function request(form) {
  const pairs = rows => rows.filter(filled).map(row => [row.name.trim(), row.value]);
  const optional = text => text.trim() || undefined;
  const words = text => shellWords(text)?.length ? shellWords(text) : undefined;
  return {
    image: form.image.trim(), name: optional(form.name), command: words(form.command), entrypoint: words(form.entrypoint),
    env: pairs(form.env).map(([name, value]) => name + '=' + value),
    ports: form.ports.filter(filled).map(row => ({
      host_ip: optional(row.address), host_port: row.host.trim() ? Number(row.host) : undefined,
      container_port: Number(row.container), protocol: row.protocol,
    })),
    publish_all: form.publishAll,
    mounts: form.mounts.filter(filled).map(row => ({
      type: row.kind === 'folder' ? 'bind' : 'volume', source: row.source.trim(), target: row.target.trim(), read_only: row.readOnly,
    })),
    network: form.network.trim(),
    restart_policy: { name: form.restart, ...(form.restart === 'on-failure' && form.retries.trim() ? { maximum_retry_count: Number(form.retries) } : {}) },
    labels: Object.fromEntries(pairs(form.labels)),
    working_dir: optional(form.workdir), user: optional(form.user), hostname: optional(form.hostname), start: form.startNow,
  };
}

/** A Docker address (story 018): empty for this node, otherwise unix://, tcp:// or ssh://. */
export const dockerAddress = text => !text.trim() || /^(unix:\/\/\/\S+|tcp:\/\/[^\s/]+|ssh:\/\/[^\s/]+)\/?$/.test(text.trim());
