const unavailable = 'Unavailable';
const COMPOSE_PROJECT = 'com.docker.compose.project';

/** A container row the provider returned, or an error: rows without a Docker ID and a name are not shown. */
export function normalize(record) {
  if (typeof record?.id !== 'string' || !/^[a-f0-9]{12,64}$/.test(record.id) || typeof record.name !== 'string') {
    throw new Error('The Docker provider returned an invalid container record.');
  }
  return record;
}

/** The approved card's word, tone and glyph for each Docker state: five running states, five distinct glyphs (story 001). */
const looks = {
  running: ['Running', 'green', 'play.circle.fill'],
  restarting: ['Restarting', 'purple', 'arrow.clockwise.circle.fill'],
  paused: ['Paused', 'orange', 'pause.circle.fill'],
  exited: ['Stopped', 'gray', 'stop.circle.fill'],
  created: ['Created', 'gray', 'circle.dashed'],
  dead: ['Dead', 'red', 'xmark.circle.fill'],
  removing: ['Removing', 'gray', 'minus.circle.fill'],
};

export function look(record) {
  const [label, tone, badge] = looks[record.state] ?? ['Unknown', 'gray', 'questionmark.circle.fill'];
  return { label, tone, badge };
}

/** Running and restarting containers have their switch on; Stop stops them (decision 009). */
export const isUp = record => record.state === 'running' || record.state === 'restarting';

/** The Compose project a container belongs to. The qualified provider omits Compose labels. */
export const stackOf = record => record.labels?.[COMPOSE_PROJECT] || '';

/** A stack's name as the sidebar shows it: Compose project names are lower case, the card capitalises them. */
export const stackTitle = name => name.charAt(0).toLocaleUpperCase() + name.slice(1);

/** Published ports, once each (IPv4 and IPv6 bindings are one port): `8443 → 443/tcp`, or `6379/tcp` when unpublished. */
export function ports(record) {
  if (!Array.isArray(record.ports)) return '';
  const seen = new Set();
  for (const port of record.ports) {
    const inner = port.private_port + '/' + (port.type || 'tcp');
    seen.add(port.public_port ? port.public_port + ' → ' + inner : inner);
  }
  return [...seen].join(', ');
}

/** The reading under the state: Docker's status and the ports, when the provider reports them. */
export function detailLine(record) {
  return [record.status, ports(record)].filter(Boolean).join(' · ');
}

const when = value => {
  const date = typeof value === 'string' ? new Date(value) : null;
  return date && !Number.isNaN(date.valueOf()) ? date.toLocaleString(undefined, { dateStyle: 'medium', timeStyle: 'short' }) : unavailable;
};
const yesNo = value => typeof value === 'boolean' ? (value ? 'Yes' : 'No') : unavailable;
const count = (value, one, many) => typeof value === 'number' ? (value ? value + ' ' + (value === 1 ? one : many) : 'None') : unavailable;
const text = value => typeof value === 'string' && value ? value : typeof value === 'number' ? String(value) : unavailable;

/** The inspector's Details: the provider's redacted inspection, grouped. Values it did not report say Unavailable. */
export function facts(record) {
  return [
    ['Container', [
      ['Container ID', text(record.id), true],
      ['Image', text(record.image), true],
      ['Image ID', text(record.image_id), true],
      ['Created', when(record.created)],
      ['Running', yesNo(record.running)],
      ['Exit Code', text(record.exit_code)],
      ['Restart Policy', text(record.restart_policy)],
    ]],
    ['Network and Storage', [
      ['Network Mode', text(record.network_mode)],
      ['Published Ports', ports(record) || count(record.published_ports, 'port', 'ports')],
      ['Mounts', count(record.mounts, 'mount', 'mounts')],
    ]],
    ['Security', [
      ['Privileged', yesNo(record.privileged)],
      ['Read-Only Root Filesystem', yesNo(record.read_only_rootfs)],
      ['Dropped Capabilities', Array.isArray(record.cap_drop) ? (record.cap_drop.join(', ') || 'None') : unavailable],
    ]],
  ].map(([title, rows]) => [title, rows.map(([name, value, mono = false]) => [name, value, mono && value !== unavailable])]);
}

const levels = { INFO: 'green', WARN: 'orange', WARNING: 'orange', ERROR: 'red', DEBUG: 'gray' };

/** A log line split into its time, level and message when it has them; other lines stay whole. */
export function logLine(line) {
  const match = /^(\S+)\s+(INFO|WARN|WARNING|ERROR|DEBUG)\b(.*)$/.exec(line);
  return match ? { time: match[1], level: match[2], tone: levels[match[2]], text: match[3] } : { text: line };
}
