// Pure workshop-board state: statuses, storage keys, validation, import
// (board exports and the readiness export's workshopImport block), merge,
// JSON and CSV export, and the roadmap report rules. No DOM, no storage, no
// network: the board and report pages call these functions, and
// tests/node/board-state.test.mjs tests them with node --test.
//
// Formats follow the Zero Trust Workshop board where it is public (research
// 8.1 and 8.8): the JSON envelope (metadata.formatVersion "1.0",
// configuration.pillars.<id>.taskOverrides), the 13 statuses and the report
// rules. The 13 base CSV columns, their order and the raw status keys follow
// the ZT board's single-pillar reporting export (exportReportingCSV in
// https://zerotrust.microsoft.com/assets/main-BZ8Xx-Ou.js, checked 2026-12-14).

export const FORMAT_VERSION = '1.0';
export const STORAGE_VERSION = 'v1';
export const NOTES_MAX = 1000;
export const FIELD_MAX = 200;
export const EVIDENCE_MAX = 1000;

export const STATUSES = [
  ['not-reviewed', 'Not Reviewed'],
  ['not-started', 'Not Started'],
  ['in-planning', 'In Planning'],
  ['planned', 'Planned'],
  ['in-progress', 'In Progress'],
  ['completed', 'Completed'],
  ['blocked', 'Blocked'],
  ['first-party-other', 'First Party Other'],
  ['third-party', 'Third Party'],
  ['will-not-pursue', 'Will Not Pursue'],
  ['ms-roadmap', 'MS Roadmap'],
  ['follow-up', 'Follow Up'],
  ['not-applicable', 'Not Applicable'],
];
export const STATUS_KEYS = STATUSES.map(([k]) => k);
export const STATUS_LABEL = Object.fromEntries(STATUSES);

/** Statuses that need no further roadmap action: the report leaves them out. */
export const TERMINAL = new Set(['completed', 'not-applicable', 'will-not-pursue', 'third-party', 'first-party-other']);

export const PHASES = ['First', 'Then', 'Next'];
export const PRIORITY_WINDOW = { P0: 'Immediate', P1: '30 days', P2: '60 days', P3: '90+ days' };
const LEVEL = { Low: 1, Medium: 2, High: 3 };
const PRIORITY_RANK = { P0: 0, P1: 1, P2: 2, P3: 3 };
const PHASE_RANK = { First: 0, Then: 1, Next: 2 };

const ID_RE = /^[a-z0-9][a-z0-9-]{0,39}$/;
const TASK_ID_RE = /^[A-Z]{3}-\d{3}$/;
const DATE_RE = /^\d{4}-\d{2}-\d{2}$/;

/** `aai:v1:<workshopId>:<pillar>`. Both parts are lower-case slugs. */
export function storageKey(workshopId, pillar) {
  if (!ID_RE.test(workshopId)) throw new Error(`invalid workshop id: ${workshopId}`);
  if (!ID_RE.test(pillar)) throw new Error(`invalid pillar id: ${pillar}`);
  return `aai:${STORAGE_VERSION}:${workshopId}:${pillar}`;
}

export const isStorageKey = (k) => typeof k === 'string' && k.startsWith(`aai:${STORAGE_VERSION}:`);

/** Normalise a workshop id from user input (for example the ?workshop= parameter); falls back to "default". */
export function workshopIdFrom(raw) {
  const s = String(raw ?? '').trim().toLowerCase();
  return ID_RE.test(s) ? s : 'default';
}

/** Remove control characters (keeps tab and newline) and trim. */
export function sanitizeText(s) {
  return String(s ?? '')
    .replace(/\r\n?/g, '\n')
    // eslint-disable-next-line no-control-regex
    .replace(/[\u0000-\u0008\u000b-\u001f\u007f\u2028\u2029\u202a-\u202e\u2066-\u2069]/g, '')
    .trim();
}

const valid = (iso) => {
  if (!DATE_RE.test(iso)) return false;
  const d = new Date(`${iso}T00:00:00Z`);
  return !Number.isNaN(d.getTime()) && d.toISOString().slice(0, 10) === iso;
};

/**
 * Validate one task override. Returns { value, errors }. Unknown fields are
 * errors (strict). Empty strings are dropped so the stored state stays small.
 */
export function validateOverride(raw, where = 'override') {
  const errors = [];
  const value = {};
  if (!raw || typeof raw !== 'object' || Array.isArray(raw)) return { value: null, errors: [`${where}: not an object`] };
  const allowed = new Set(['status', 'notes', 'owner', 'targetDate', 'evidence', 'suggestedStatus']);
  for (const k of Object.keys(raw)) if (!allowed.has(k)) errors.push(`${where}: unknown field "${k}"`);
  for (const k of ['status', 'suggestedStatus']) {
    if (raw[k] === undefined || raw[k] === null || raw[k] === '') continue;
    if (typeof raw[k] !== 'string') errors.push(`${where}.${k}: must be one of the 13 status keys (found ${Array.isArray(raw[k]) ? 'an array' : typeof raw[k] === 'object' ? 'an object' : `a ${typeof raw[k]}`})`);
    else if (!STATUS_KEYS.includes(raw[k])) errors.push(`${where}.${k}: ${JSON.stringify(raw[k].slice(0, 60))} is not one of the 13 statuses`);
    else value[k] = raw[k];
  }
  const text = [
    ['notes', NOTES_MAX],
    ['owner', FIELD_MAX],
    ['evidence', EVIDENCE_MAX],
  ];
  for (const [k, max] of text) {
    if (raw[k] === undefined || raw[k] === null) continue;
    if (typeof raw[k] !== 'string') {
      errors.push(`${where}.${k}: must be text`);
      continue;
    }
    const s = sanitizeText(raw[k]);
    if (s.length > max) errors.push(`${where}.${k}: ${s.length} characters (limit ${max})`);
    else if (s) value[k] = s;
  }
  if (raw.targetDate !== undefined && raw.targetDate !== null && raw.targetDate !== '') {
    if (typeof raw.targetDate !== 'string' || !valid(raw.targetDate)) errors.push(`${where}.targetDate: use YYYY-MM-DD`);
    else value.targetDate = raw.targetDate;
  }
  return { value, errors };
}

/** True when an override carries nothing beyond the catalog default. */
export function isEmptyOverride(o) {
  return !o || Object.keys(o).every((k) => (k === 'status' ? o[k] === 'not-reviewed' : !o[k]));
}

/**
 * Parse stored state (one pillar) from a localStorage string. Bad or foreign
 * data yields an empty state plus an error, never an exception.
 */
export function parseStored(text, known) {
  if (text === null || text === undefined) return { tasks: {}, errors: [] };
  let data;
  try {
    data = JSON.parse(text);
  } catch {
    return { tasks: {}, errors: ['stored data is not valid JSON'] };
  }
  if (!data || data.version !== STORAGE_VERSION || typeof data.tasks !== 'object' || !data.tasks) {
    return { tasks: {}, errors: ['stored data has an unknown version'] };
  }
  const tasks = {};
  const errors = [];
  for (const [id, o] of Object.entries(data.tasks)) {
    if (known && !known.has(id)) continue;
    const r = validateOverride(o, id);
    if (r.errors.length) errors.push(...r.errors);
    else if (!isEmptyOverride(r.value)) tasks[id] = r.value;
  }
  return { tasks, errors };
}

export function serializeStored(tasks) {
  const clean = {};
  for (const [id, o] of Object.entries(tasks)) if (!isEmptyOverride(o)) clean[id] = o;
  return JSON.stringify({ version: STORAGE_VERSION, updated: new Date().toISOString(), tasks: clean });
}

/**
 * Parse an import file (JSON text). Accepts a board export
 * ({ metadata, configuration }) or a readiness export with a workshopImport
 * block holding the same envelope. Validation is strict: any error rejects the
 * whole file. `catalog` maps task id -> pillar id.
 *
 * Returns { source: 'board' | 'readiness', label, pillars: { [pillar]: { [taskId]: override } }, errors, warnings }.
 * From a readiness export, status stays not-reviewed: a status it carries
 * becomes suggestedStatus, for the room to accept or reject.
 */
export function parseImport(text, catalog) {
  const fail = (e) => ({ source: null, label: '', pillars: {}, errors: Array.isArray(e) ? e : [e], warnings: [] });
  if (typeof text !== 'string' || text.length > 5_000_000) return fail('the file is empty or larger than 5 MB');
  let data;
  try {
    data = JSON.parse(text);
  } catch {
    return fail('the file is not valid JSON');
  }
  if (!data || typeof data !== 'object' || Array.isArray(data)) return fail('the file is not a JSON object');
  let source = 'board';
  let env = data;
  if (data.workshopImport !== undefined) {
    source = 'readiness';
    env = data.workshopImport;
    if (!env || typeof env !== 'object') return fail('workshopImport is not an object');
  }
  const errors = [];
  const warnings = [];
  const fv = env.metadata?.formatVersion;
  if (fv !== FORMAT_VERSION) errors.push(`metadata.formatVersion must be "${FORMAT_VERSION}" (found ${JSON.stringify(fv ?? null)})`);
  const pillarsIn = env.configuration?.pillars;
  if (!pillarsIn || typeof pillarsIn !== 'object' || Array.isArray(pillarsIn)) errors.push('configuration.pillars is missing');
  if (errors.length) return fail(errors);
  const pillarIds = new Set(catalog.values());
  const pillars = {};
  for (const [pid, p] of Object.entries(pillarsIn)) {
    if (!pillarIds.has(pid)) {
      errors.push(`unknown pillar "${pid}"`);
      continue;
    }
    const overrides = p?.taskOverrides;
    if (!overrides || typeof overrides !== 'object' || Array.isArray(overrides)) {
      errors.push(`configuration.pillars.${pid}.taskOverrides is missing`);
      continue;
    }
    pillars[pid] = {};
    for (const [tid, o] of Object.entries(overrides)) {
      if (!TASK_ID_RE.test(tid) || catalog.get(tid) !== pid) {
        errors.push(`${pid}: unknown task "${tid}"`);
        continue;
      }
      const r = validateOverride(o, `${pid}.${tid}`);
      if (r.errors.length) {
        errors.push(...r.errors);
        continue;
      }
      const v = r.value;
      if (source === 'readiness') {
        if (v.status && v.status !== 'not-reviewed') {
          v.suggestedStatus = v.suggestedStatus ?? v.status;
          warnings.push(`${tid}: status from the readiness export kept as a suggestion`);
        }
        delete v.status;
      }
      pillars[pid][tid] = v;
    }
  }
  if (errors.length) return fail(errors);
  // The source label (for example "fsi-workshop capstone 62") tags imported
  // evidence and notes so the room can tell where each entry came from.
  const rawLabel = env.metadata?.source;
  const label = typeof rawLabel === 'string' ? sanitizeText(rawLabel).replace(/[[\]\n]/g, ' ').slice(0, 60) : '';
  return { source, label, pillars, errors: [], warnings };
}

/**
 * Fields the room decides. In a merge, an import never overwrites a value the
 * room already set to something different: the room's value is kept and the
 * difference is reported as a conflict (F321). Replacing one needs an explicit
 * choice (resolveConflicts).
 */
export const PROTECTED_FIELDS = ['status', 'owner', 'targetDate', 'suggestedStatus'];
export const FIELD_LABEL = { status: 'Status', owner: 'Owner', targetDate: 'Target date', suggestedStatus: 'Suggested follow-up' };
const TEXT_LIMIT = { notes: NOTES_MAX, evidence: EVIDENCE_MAX };

/**
 * The value a room has set for a protected field, or undefined when it set
 * none. A task the room already has an entry for (for example from a challenge
 * handoff) has an effective status even when none is stored: Not Reviewed. An
 * import that would change it is a conflict, never applied silently (F332).
 * Only a task with no entry at all takes a status from a board export.
 */
const roomValue = (o, field) => {
  if (field === 'status' && o && !isEmptyOverride(o)) return o.status ?? 'not-reviewed';
  const v = o?.[field];
  if (!v) return undefined;
  return field === 'status' && v === 'not-reviewed' ? undefined : v;
};

/**
 * Append imported text to the room's text, labelled by its source. Returns
 * { text, overflow }. A labelled entry is skipped only when the identical
 * labelled entry is already there; raw equality of the whole text counts as a
 * duplicate only for an unlabelled round trip of the board's own export
 * (`roundTrip`). Imported text is never shortened, dropped or stripped of its
 * label: when the labelled entry (plus the room's text) would pass the limit,
 * even into an empty field, `overflow` is true and the caller must reject the
 * import (F330).
 */
function appendText(prev, text, label, max, roundTrip) {
  if (!text) return { text: prev, overflow: false };
  const entry = label ? `[${label}] ${text}` : text;
  // Entries are separated by a blank line; split on that to compare whole entries.
  if (prev && ((roundTrip && prev === text) || prev.split('\n\n').includes(entry))) return { text: prev, overflow: false };
  const joined = prev ? `${prev}\n\n${entry}` : entry;
  return joined.length <= max ? { text: joined, overflow: false } : { text: prev, overflow: true, need: joined.length };
}

/**
 * Merge imported overrides into one pillar's state, protecting the room's
 * decisions. Returns { state, conflicts, overflow }:
 * - owner, target date, suggested follow-up and status already set by the room
 *   are kept when the import differs; each difference is a conflict
 *   { taskId, field, room, imported };
 * - fields the room has not set are taken from the import (a board export can
 *   restore a status only into a task the room has not reviewed; a readiness
 *   or challenge handoff carries no status at all, so it never raises one);
 * - evidence and notes from the import are appended, labelled with `label`
 *   (the source), never shortened or dropped. `overflow` lists every
 *   { taskId, field, length, max, room } where the labelled entry does not fit
 *   (room: the length of the room's text, 0 when empty): the
 *   caller must then reject the whole import and change nothing.
 */
export function mergeImport(current, incoming, { source = 'board', label = '' } = {}) {
  const state = structuredClone(current);
  const conflicts = [];
  const overflow = [];
  for (const [id, o] of Object.entries(incoming)) {
    const prev = state[id] ?? {};
    const next = { ...prev };
    for (const field of PROTECTED_FIELDS) {
      const imp = o[field];
      if (!imp || (field === 'status' && imp === 'not-reviewed')) continue;
      const mine = roomValue(prev, field);
      if (mine === undefined) next[field] = imp;
      else if (mine !== imp) conflicts.push({ taskId: id, field, room: mine, imported: imp });
    }
    for (const [field, max] of Object.entries(TEXT_LIMIT)) {
      if (!o[field]) continue;
      // Both sources are kept. An unlabelled board export appended to the
      // room's text is tagged "import" so the two stay distinguishable.
      const had = prev[field];
      const tag = label || (had && source !== 'readiness' ? 'import' : '');
      const m = appendText(had, o[field], tag, max, !label && source !== 'readiness');
      if (m.overflow) overflow.push({ taskId: id, field, length: m.need, max, room: had?.length ?? 0 });
      next[field] = m.text;
    }
    if (!isEmptyOverride(next)) state[id] = next;
    else delete state[id];
  }
  return { state, conflicts, overflow };
}

/** Apply the room's explicit choices: `chosen` holds `${taskId}:${field}` keys whose imported value replaces the room's. */
export function resolveConflicts(state, conflicts, chosen) {
  const out = structuredClone(state);
  const pick = new Set(chosen);
  for (const c of conflicts) {
    if (!pick.has(`${c.taskId}:${c.field}`)) continue;
    out[c.taskId] = { ...(out[c.taskId] ?? {}), [c.field]: c.imported };
  }
  return out;
}

/**
 * Apply imported overrides to the current state of one pillar.
 * mode 'replace': the import becomes the state (tasks it doesn't mention
 * reset); the board asks for an explicit confirmation before using it.
 * mode 'merge': see mergeImport (room decisions kept, conflicts listed,
 * evidence and notes appended). Returns the state only.
 */
export function applyImport(current, incoming, mode, source = 'board', label = '') {
  if (mode === 'replace') {
    const out = {};
    for (const [id, o] of Object.entries(incoming)) if (!isEmptyOverride(o)) out[id] = { ...o };
    return out;
  }
  if (mode !== 'merge') throw new Error(`unknown import mode: ${mode}`);
  return mergeImport(current, incoming, { source, label }).state;
}

/** The JSON export envelope for the given pillars' state ({ [pillar]: { [taskId]: override } }). */
export function exportJson(workshopId, state, now = new Date()) {
  const pillars = {};
  for (const [pid, tasks] of Object.entries(state)) {
    const taskOverrides = {};
    for (const [tid, o] of Object.entries(tasks)) if (!isEmptyOverride(o)) taskOverrides[tid] = o;
    pillars[pid] = { taskOverrides };
  }
  return {
    metadata: {
      formatVersion: FORMAT_VERSION,
      tool: 'Claude on Microsoft Foundry Workshop board',
      workshopId,
      exportedAt: now.toISOString(),
    },
    configuration: { pillars },
  };
}

/**
 * ZT's 13 reporting-export columns, in its order and spelling, with raw status
 * keys, then the workshop's six extra columns. Mapping: Functional Area = the
 * task's area, Dependencies = its prerequisites, License = empty (the catalog
 * tracks no licence; ZT also writes an empty cell when a task has none). As in
 * ZT's single-pillar export there is no Pillar column: each Task ID belongs to
 * exactly one pillar in the catalog.
 */
export const ZT_CSV_COLUMNS = [
  'Task ID',
  'Task Name',
  'Status',
  'Priority',
  'Implementation Effort',
  'User Impact',
  'Phase',
  'Functional Area',
  'Swimlane',
  'Dependencies',
  'License',
  'Notes',
  'Link',
];
export const CSV_COLUMNS = [
  ...ZT_CSV_COLUMNS,
  'Owner',
  'Target date',
  'Evidence',
  'ZT ref',
  'Check ID',
  'Suggested status',
];

/**
 * One CSV cell. CSV-injection guard: a value that starts with = + - @, tab or
 * carriage return is prefixed with a single quote so spreadsheets treat it as
 * text. Every cell is quoted, with quotes doubled.
 */
export function csvCell(v) {
  let s = String(v ?? '');
  // Also guard a formula behind leading whitespace, as ZT's export does.
  if (/^[\t\r]|^\s*[=+\-@]/.test(s)) s = `'${s}`;
  return `"${s.replace(/"/g, '""')}"`;
}

/** CSV (RFC 4180, CRLF) of every catalog task with its current state. `tasks` are catalog rows with a `pillarTitle` and a `url`. */
export function exportCsv(tasks, state) {
  const rows = [CSV_COLUMNS.map(csvCell).join(',')];
  for (const t of tasks) {
    const o = state[t.pillar]?.[t.id] ?? {};
    const status = o.status ?? t.status ?? 'not-reviewed';
    rows.push(
      [
        t.id,
        t.title,
        status,
        t.priority ?? '',
        t.effort,
        t.user_impact,
        t.phase ?? '',
        t.area ?? '',
        t.swimlane ?? '',
        (t.prerequisites ?? []).join('; '),
        t.license ?? '',
        o.notes ?? '',
        t.url ?? '',
        o.owner ?? '',
        o.targetDate ?? '',
        o.evidence ?? '',
        (t.zt_refs ?? []).join('; '),
        (t.checks ?? []).join('; '),
        o.suggestedStatus ?? '',
      ]
        .map(csvCell)
        .join(','),
    );
  }
  return `${rows.join('\r\n')}\r\n`;
}

/** Minimal RFC 4180 parser (used by the tests to round-trip the export). */
export function parseCsv(text) {
  const rows = [];
  let row = [];
  let cell = '';
  let q = false;
  for (let i = 0; i < text.length; i++) {
    const c = text[i];
    if (q) {
      if (c === '"' && text[i + 1] === '"') {
        cell += '"';
        i++;
      } else if (c === '"') q = false;
      else cell += c;
    } else if (c === '"') q = true;
    else if (c === ',') {
      row.push(cell);
      cell = '';
    } else if (c === '\n' || (c === '\r' && text[i + 1] === '\n')) {
      if (c === '\r') i++;
      row.push(cell);
      rows.push(row);
      row = [];
      cell = '';
    } else cell += c;
  }
  if (cell || row.length) {
    row.push(cell);
    rows.push(row);
  }
  return rows;
}

const byPlan = (a, b) =>
  PRIORITY_RANK[a.priority] - PRIORITY_RANK[b.priority] ||
  PHASE_RANK[a.phase] - PHASE_RANK[b.phase] ||
  LEVEL[b.user_impact] - LEVEL[a.user_impact] ||
  LEVEL[a.effort] - LEVEL[b.effort] ||
  a.id.localeCompare(b.id);

/**
 * The roadmap report (ZT rules, research 8.8). `tasks` are catalog rows,
 * `state` is { [pillar]: { [taskId]: override } }, `pillars` is [{ pillar, title }].
 * - roadmap: P0 Immediate, P1 30 days, P2 60 days, P3 90+ days, excluding terminal statuses.
 * - topRisks: open P0/P1 tasks with a High risk tier, plus every blocked task.
 * - nextSteps: the first 15 open tasks by priority, phase, impact and effort.
 * - lowHangingFruit: Not Started, Low effort, Low user impact, phase First (ZT's definition).
 * - followUps: Follow Up and Blocked tasks, and every readiness suggestion not
 *   yet accepted or dismissed, whatever the task's current status.
 * - completion: per pillar, completed / (total - not applicable).
 * - evidence: every task with evidence or notes, whatever its status, with
 *   both texts as stored (each imported entry keeps its [source] label).
 */
export function buildReport(tasks, state, pillars) {
  const rows = tasks.map((t) => {
    const o = state[t.pillar]?.[t.id] ?? {};
    return { ...t, ...o, status: o.status ?? t.status ?? 'not-reviewed' };
  });
  const open = rows.filter((r) => !TERMINAL.has(r.status)).sort(byPlan);
  const roadmap = Object.entries(PRIORITY_WINDOW).map(([p, window]) => ({
    priority: p,
    window,
    tasks: open.filter((r) => r.priority === p),
  }));
  const topRisks = open.filter((r) => r.status === 'blocked' || (r.risk_tier === 'High' && (r.priority === 'P0' || r.priority === 'P1')));
  const nextSteps = open.filter((r) => r.status !== 'blocked').slice(0, 15);
  const lowHangingFruit = rows
    .filter((r) => r.status === 'not-started' && r.effort === 'Low' && r.user_impact === 'Low' && r.phase === 'First')
    .sort(byPlan);
  const followUps = rows
    .filter((r) => r.status === 'follow-up' || r.status === 'blocked' || Boolean(r.suggestedStatus))
    .sort(byPlan);
  const completion = pillars.map(({ pillar, title }) => {
    const mine = rows.filter((r) => r.pillar === pillar);
    const applicable = mine.filter((r) => r.status !== 'not-applicable');
    const done = applicable.filter((r) => r.status === 'completed').length;
    const reviewed = mine.filter((r) => r.status !== 'not-reviewed').length;
    return {
      pillar,
      title,
      total: mine.length,
      applicable: applicable.length,
      completed: done,
      reviewed,
      percent: applicable.length ? Math.round((100 * done) / applicable.length) : 0,
    };
  });
  const evidence = rows.filter((r) => r.evidence || r.notes).sort(byPlan);
  return { roadmap, topRisks, nextSteps, lowHangingFruit, followUps, completion, evidence };
}
