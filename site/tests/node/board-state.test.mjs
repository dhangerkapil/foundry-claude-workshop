import { test } from 'node:test';
import assert from 'node:assert/strict';
import {
  STATUS_KEYS,
  storageKey,
  workshopIdFrom,
  validateOverride,
  parseStored,
  serializeStored,
  parseImport,
  applyImport,
  mergeImport,
  resolveConflicts,
  exportJson,
  exportCsv,
  parseCsv,
  csvCell,
  CSV_COLUMNS,
  ZT_CSV_COLUMNS,
  buildReport,
  NOTES_MAX,
  EVIDENCE_MAX,
} from '../../src/lib/board-state.mjs';

const catalog = new Map([
  ['SEC-001', 'secure-govern'],
  ['SEC-002', 'secure-govern'],
  ['FND-001', 'foundations'],
]);
const tasks = [
  { id: 'SEC-001', pillar: 'secure-govern', pillarTitle: 'Secure and govern', area: 'A', swimlane: 'S', title: 'Lock it', phase: 'First', priority: 'P0', effort: 'Low', user_impact: 'Low', risk_tier: 'High', zt_refs: ['AI_025'], checks: ['RA-N03'] },
  { id: 'SEC-002', pillar: 'secure-govern', pillarTitle: 'Secure and govern', area: 'A', swimlane: 'S', title: 'Watch it', phase: 'Then', priority: 'P2', effort: 'Medium', user_impact: 'Low', risk_tier: 'Low' },
  { id: 'FND-001', pillar: 'foundations', pillarTitle: 'Foundations', area: 'B', swimlane: 'T', title: '=HYPERLINK("x")', phase: 'First', priority: 'P1', effort: 'Low', user_impact: 'Low', risk_tier: 'Medium' },
];
const pillars = [
  { pillar: 'foundations', title: 'Foundations' },
  { pillar: 'secure-govern', title: 'Secure and govern' },
];

test('13 statuses and the versioned storage key', () => {
  assert.equal(STATUS_KEYS.length, 13);
  assert.equal(storageKey('default', 'secure-govern'), 'aai:v1:default:secure-govern');
  assert.throws(() => storageKey('Bad Id', 'x'));
  assert.equal(workshopIdFrom('Contoso-Bank'), 'contoso-bank');
  assert.equal(workshopIdFrom('<script>'), 'default');
});

test('validateOverride is strict', () => {
  assert.deepEqual(validateOverride({ status: 'planned', owner: ' Ana ', targetDate: '2027-01-31' }).value, {
    status: 'planned',
    owner: 'Ana',
    targetDate: '2027-01-31',
  });
  assert.match(validateOverride({ status: 'done' }).errors[0], /13 statuses/);
  assert.match(validateOverride({ notes: 'x'.repeat(NOTES_MAX + 1) }).errors[0], /limit 1000/);
  assert.equal(validateOverride({ notes: 'x'.repeat(NOTES_MAX) }).errors.length, 0);
  assert.match(validateOverride({ targetDate: '2027-02-30' }).errors[0], /YYYY-MM-DD/);
  assert.match(validateOverride({ colour: 'red' }).errors[0], /unknown field/);
  assert.match(validateOverride({ owner: 7 }).errors[0], /text/);
  assert.equal(validateOverride({ notes: 'a\u0000b‮c' }).value.notes, 'abc');
});

test('stored state round-trips and ignores bad or foreign data', () => {
  const s = serializeStored({ 'SEC-001': { status: 'planned' }, 'SEC-002': { status: 'not-reviewed' } });
  assert.deepEqual(parseStored(s, new Set(catalog.keys())).tasks, { 'SEC-001': { status: 'planned' } });
  assert.deepEqual(parseStored('{bad', null).tasks, {});
  assert.equal(parseStored('{bad', null).errors.length, 1);
  assert.equal(parseStored(JSON.stringify({ version: 'v0', tasks: {} })).errors.length, 1);
  assert.deepEqual(parseStored(null).tasks, {});
});

test('parseImport accepts a board export and rejects invalid files', () => {
  const env = exportJson('default', { 'secure-govern': { 'SEC-001': { status: 'completed', notes: 'done' } } });
  assert.equal(env.metadata.formatVersion, '1.0');
  const r = parseImport(JSON.stringify(env), catalog);
  assert.equal(r.source, 'board');
  assert.deepEqual(r.pillars['secure-govern']['SEC-001'], { status: 'completed', notes: 'done' });
  assert.match(parseImport('nope', catalog).errors[0], /not valid JSON/);
  const wrongVersion = { ...env, metadata: { formatVersion: '2.0' } };
  assert.match(parseImport(JSON.stringify(wrongVersion), catalog).errors[0], /formatVersion/);
  const unknownTask = exportJson('default', { 'secure-govern': { 'FND-001': { status: 'planned' } } });
  assert.match(parseImport(JSON.stringify(unknownTask), catalog).errors[0], /unknown task/);
  const badStatus = exportJson('default', { 'secure-govern': { 'SEC-001': { status: 'finished' } } });
  assert.equal(parseImport(JSON.stringify(badStatus), catalog).source, null);
});

test("parseImport takes the readiness export's workshopImport block as suggestions", () => {
  const readiness = {
    summary: { pass: 1 },
    checks: [],
    workshopImport: {
      metadata: { formatVersion: '1.0' },
      configuration: { pillars: { 'secure-govern': { taskOverrides: { 'SEC-001': { status: 'completed', notes: 'RA-N03 PASS' } } } } },
    },
  };
  const r = parseImport(JSON.stringify(readiness), catalog);
  assert.equal(r.source, 'readiness');
  assert.deepEqual(r.pillars['secure-govern']['SEC-001'], { suggestedStatus: 'completed', notes: 'RA-N03 PASS' });
  assert.equal(r.warnings.length, 1);
});

test('applyImport replaces, or merges keeping the room decisions', () => {
  const current = { 'SEC-001': { status: 'planned', owner: 'Ana', notes: 'old' }, 'SEC-002': { status: 'blocked' } };
  const incoming = { 'SEC-001': { status: 'completed' } };
  assert.deepEqual(applyImport(current, incoming, 'replace'), { 'SEC-001': { status: 'completed' } });
  // F321: the room set "planned"; a merge never overwrites it.
  assert.deepEqual(applyImport(current, incoming, 'merge'), {
    'SEC-001': { status: 'planned', owner: 'Ana', notes: 'old' },
    'SEC-002': { status: 'blocked' },
  });
  // A status restores only into a task the room has not reviewed.
  assert.equal(applyImport({}, incoming, 'merge')['SEC-001'].status, 'completed');
  const merged = applyImport(current, { 'SEC-001': { notes: 'new', suggestedStatus: 'completed' } }, 'merge', 'readiness');
  assert.equal(merged['SEC-001'].notes, 'old\n\nnew');
  assert.equal(merged['SEC-001'].status, 'planned');
  assert.equal(current['SEC-001'].notes, 'old', 'input not mutated');
  assert.throws(() => applyImport(current, incoming, 'append'));
});

test('F321: challenge then Lab 62 import keeps the room owner, date, status and follow-up; evidence from both kept', () => {
  const sgCatalog = new Map([['TLS-002', 'tools-mcp-skills']]);
  const challenge = JSON.stringify({
    workshopImport: {
      metadata: { formatVersion: '1.0', source: 'Challenge A1' },
      configuration: { pillars: { 'tools-mcp-skills': { taskOverrides: { 'TLS-002': {
        status: 'not-reviewed', suggestedStatus: 'follow-up', evidence: 'A1: USD 10,000 by a human with no eligible checker is denied (checker_required).',
      } } } } },
    },
  });
  const lab62 = JSON.stringify({
    workshopImport: {
      metadata: { formatVersion: '1.0', source: 'fsi-workshop capstone 62' },
      configuration: { pillars: { 'tools-mcp-skills': { taskOverrides: { 'TLS-002': {
        status: 'not-reviewed', suggestedStatus: 'in-progress', owner: 'Payments operations lead', targetDate: '2027-01-15',
        evidence: 'PAY-1 hold/human', notes: 'PAY-1 hold/human',
      } } } } },
    },
  });
  const a = parseImport(challenge, sgCatalog);
  assert.equal(a.label, 'Challenge A1');
  let s = mergeImport({}, a.pillars['tools-mcp-skills'], a).state;
  assert.equal(s['TLS-002'].status, undefined, 'a handoff never sets a status');
  assert.equal(s['TLS-002'].suggestedStatus, 'follow-up');
  // The room assigns the owner and the date.
  s = { 'TLS-002': { ...s['TLS-002'], owner: 'Case reviewer', targetDate: '2027-02-05' } };
  const b = parseImport(lab62, sgCatalog);
  const r = mergeImport(s, b.pillars['tools-mcp-skills'], b);
  const t = r.state['TLS-002'];
  assert.equal(t.owner, 'Case reviewer');
  assert.equal(t.targetDate, '2027-02-05');
  assert.equal(t.suggestedStatus, 'follow-up');
  assert.equal(t.status, undefined);
  assert.match(t.evidence, /\[Challenge A1\] A1: USD 10,000/);
  assert.match(t.evidence, /\[fsi-workshop capstone 62\] PAY-1 hold\/human/);
  assert.deepEqual(r.conflicts.map((c) => c.field).sort(), ['owner', 'suggestedStatus', 'targetDate']);
  assert.deepEqual(r.conflicts.find((c) => c.field === 'owner'), { taskId: 'TLS-002', field: 'owner', room: 'Case reviewer', imported: 'Payments operations lead' });
  // Re-importing the same file adds no duplicate evidence.
  assert.equal(mergeImport(r.state, b.pillars['tools-mcp-skills'], b).state['TLS-002'].evidence, t.evidence);
  // The explicit confirm path replaces only the chosen fields.
  const chosen = resolveConflicts(r.state, r.conflicts, ['TLS-002:owner', 'TLS-002:targetDate']);
  assert.equal(chosen['TLS-002'].owner, 'Payments operations lead');
  assert.equal(chosen['TLS-002'].targetDate, '2027-01-15');
  assert.equal(chosen['TLS-002'].suggestedStatus, 'follow-up');
  assert.equal(chosen['TLS-002'].evidence, t.evidence);
  // A room status is never raised by an import, even from a board export.
  const blocked = mergeImport({ 'TLS-002': { status: 'blocked' } }, { 'TLS-002': { status: 'completed' } });
  assert.equal(blocked.state['TLS-002'].status, 'blocked');
  assert.deepEqual(blocked.conflicts, [{ taskId: 'TLS-002', field: 'status', room: 'blocked', imported: 'completed' }]);
});

test('F332: an existing room entry keeps its effective Not Reviewed status; an empty task restores it', () => {
  const room = { 'TLS-002': { owner: 'Case reviewer', suggestedStatus: 'follow-up', evidence: '[Payment release challenge A1] x' } };
  const m = mergeImport(room, { 'TLS-002': { ...room['TLS-002'], status: 'completed' } });
  assert.equal(m.state['TLS-002'].status, undefined, 'never completed silently');
  assert.deepEqual(m.conflicts, [{ taskId: 'TLS-002', field: 'status', room: 'not-reviewed', imported: 'completed' }]);
  assert.equal(resolveConflicts(m.state, m.conflicts, ['TLS-002:status'])['TLS-002'].status, 'completed', 'only by explicit choice');
  // Restoring into a genuinely empty workshop still works.
  const fresh = mergeImport({}, { 'TLS-002': { status: 'completed', owner: 'Case reviewer' } });
  assert.equal(fresh.state['TLS-002'].status, 'completed');
  assert.deepEqual(fresh.conflicts, []);
});

test('F330: an entry that will not fit is reported as overflow, never dropped or cut; dedupe needs the identical labelled entry', () => {
  for (const [field, max] of [['notes', NOTES_MAX], ['evidence', EVIDENCE_MAX]]) {
    const roomText = 'r'.repeat(960);
    const lab62 = 'PAY-2026-120003 checker_required hold';
    const m = mergeImport({ 'TLS-002': { status: 'blocked', [field]: roomText } }, { 'TLS-002': { [field]: lab62 } }, { source: 'readiness', label: 'fsi-workshop capstone 62' });
    assert.equal(m.overflow.length, 1, field);
    assert.deepEqual({ ...m.overflow[0], length: undefined }, { taskId: 'TLS-002', field, length: undefined, max, room: 960 });
    assert.ok(m.overflow[0].length > max);
    // Exactly at the limit it fits, in full and labelled.
    const entry = `[fsi-workshop capstone 62] ${lab62}`;
    const fit = 'f'.repeat(max - entry.length - 2);
    const ok = mergeImport({ 'TLS-002': { [field]: fit } }, { 'TLS-002': { [field]: lab62 } }, { source: 'readiness', label: 'fsi-workshop capstone 62' });
    assert.deepEqual(ok.overflow, []);
    assert.equal(ok.state['TLS-002'][field], `${fit}\n\n${entry}`);
    assert.equal(ok.state['TLS-002'][field].length, max);
  }
  // The same text from another source is still added: dedupe checks the label too.
  const a = mergeImport({ 'TLS-002': { notes: '[Room] hold' } }, { 'TLS-002': { notes: 'hold' } }, { label: 'fsi-workshop capstone 62' });
  assert.equal(a.state['TLS-002'].notes, '[Room] hold\n\n[fsi-workshop capstone 62] hold');
  // A substring of a longer entry is not a duplicate.
  const b = mergeImport({ 'TLS-002': { notes: '[fsi-workshop capstone 62] hold; PAY-1' } }, { 'TLS-002': { notes: 'hold' } }, { label: 'fsi-workshop capstone 62' });
  assert.match(b.state['TLS-002'].notes, /PAY-1\n\n\[fsi-workshop capstone 62\] hold$/);
  // Re-importing the board's own export (unlabelled, identical text) adds nothing.
  const own = '[A] x\n\n[B] y';
  assert.equal(mergeImport({ 'TLS-002': { notes: own } }, { 'TLS-002': { notes: own } }).state['TLS-002'].notes, own);
});

test('F330 hold: a labelled import is never deduped against unlabelled room text, and never loses its label into an empty field', () => {
  const label = 'fsi-workshop capstone 62';
  for (const [field, max] of [['notes', NOTES_MAX], ['evidence', EVIDENCE_MAX]]) {
    // The room typed the same text, unlabelled: the Lab 62 entry is still added, labelled.
    const lab62 = 'PAY-2026-120001 allow; PAY-2026-120002 checker_required hold; PAY-2026-120003 hold';
    const room = { 'TLS-002': { status: 'blocked', owner: 'Case reviewer', due: '2027-02-05', [field]: lab62 } };
    const same = mergeImport(room, { 'TLS-002': { [field]: lab62 } }, { source: 'readiness', label });
    assert.deepEqual(same.overflow, [], field);
    assert.equal(same.state['TLS-002'][field], `${lab62}\n\n[${label}] ${lab62}`, field);
    // A labelled import from a board export is not a round trip either.
    const boardLabelled = mergeImport(room, { 'TLS-002': { [field]: lab62 } }, { source: 'board', label });
    assert.equal(boardLabelled.state['TLS-002'][field], `${lab62}\n\n[${label}] ${lab62}`, field);
    // Into an empty field, a full-length entry whose label would pass the limit overflows; nothing is stored unlabelled.
    const full = 'x'.repeat(max);
    const empty = mergeImport({}, { 'TLS-002': { [field]: full } }, { source: 'readiness', label });
    assert.equal(empty.overflow.length, 1, field);
    assert.deepEqual(empty.overflow[0], { taskId: 'TLS-002', field, length: max + label.length + 3, max, room: 0 });
    assert.equal(empty.state['TLS-002'], undefined, field);
    // Unlabelled (no source label, readiness): stored as is at exactly the limit.
    assert.equal(mergeImport({}, { 'TLS-002': { [field]: full } }, { source: 'readiness' }).state['TLS-002'][field], full);
  }
  // Both fields at once, as in the reviewer's repro: two overflow entries, both reported.
  const both = mergeImport({}, { 'TLS-002': { notes: 'n'.repeat(NOTES_MAX), evidence: 'e'.repeat(EVIDENCE_MAX) } }, { source: 'readiness', label });
  assert.deepEqual(both.overflow.map((o) => o.field).sort(), ['evidence', 'notes']);
});

test('F329: the report lists every task with evidence or notes, whatever its status', () => {
  const state = { 'secure-govern': { 'SEC-001': { status: 'blocked', evidence: '[A1] e', notes: '[capstone 62] n' }, 'SEC-002': { status: 'completed', notes: 'done' } } };
  const r = buildReport(tasks, state, pillars);
  assert.deepEqual(r.evidence.map((t) => [t.id, t.evidence, t.notes]), [['SEC-001', '[A1] e', '[capstone 62] n'], ['SEC-002', undefined, 'done']]);
});

test('CSV export keeps the ZT base schema, adds six columns, guards formulas and round-trips', () => {
  // ZT's exportReportingCSV header (zerotrust.microsoft.com, checked 2026-12-14), in order.
  assert.deepEqual(ZT_CSV_COLUMNS, [
    'Task ID', 'Task Name', 'Status', 'Priority', 'Implementation Effort', 'User Impact', 'Phase',
    'Functional Area', 'Swimlane', 'Dependencies', 'License', 'Notes', 'Link',
  ]);
  assert.deepEqual(CSV_COLUMNS, [...ZT_CSV_COLUMNS, 'Owner', 'Target date', 'Evidence', 'ZT ref', 'Check ID', 'Suggested status']);
  assert.equal(csvCell('=1+1'), `"'=1+1"`);
  assert.equal(csvCell('@SUM(A1)'), `"'@SUM(A1)"`);
  assert.equal(csvCell('-2'), `"'-2"`);
  assert.equal(csvCell('  =1+1'), `"'  =1+1"`);
  assert.equal(csvCell('\tx'), `"'\tx"`);
  assert.equal(csvCell('say "hi"'), '"say ""hi"""');
  const withDeps = tasks.map((t) => (t.id === 'SEC-001' ? { ...t, prerequisites: ['FND-001', 'FND-002'], url: 'https://x/tasks/sec-001/' } : t));
  const state = { 'secure-govern': { 'SEC-001': { status: 'in-progress', owner: '+Ana', notes: 'line 1\nline, 2', suggestedStatus: 'completed' } } };
  const csv = exportCsv(withDeps, state);
  assert.ok(csv.endsWith('\r\n'));
  const rows = parseCsv(csv);
  assert.equal(rows.length, 4);
  assert.deepEqual(rows[0], CSV_COLUMNS);
  const col = (row, name) => row[CSV_COLUMNS.indexOf(name)];
  const sec = rows.find((r) => r[0] === 'SEC-001');
  assert.deepEqual(sec.slice(0, 13), ['SEC-001', 'Lock it', 'in-progress', 'P0', 'Low', 'Low', 'First', 'A', 'S', 'FND-001; FND-002', '', 'line 1\nline, 2', 'https://x/tasks/sec-001/']);
  assert.equal(col(sec, 'Owner'), "'+Ana");
  assert.equal(col(sec, 'ZT ref'), 'AI_025');
  assert.equal(col(sec, 'Check ID'), 'RA-N03');
  assert.equal(col(sec, 'Suggested status'), 'completed');
  assert.equal(col(rows.find((r) => r[0] === 'FND-001'), 'Task Name'), `'=HYPERLINK("x")`);
  assert.equal(col(rows.find((r) => r[0] === 'SEC-002'), 'Status'), 'not-reviewed');
});

test('malformed status values are rejected as errors, never thrown', () => {
  const hostile = '{"metadata":{"formatVersion":"1.0"},"configuration":{"pillars":{"foundations":{"taskOverrides":{"FND-001":{"status":{"toString":null},"suggestedStatus":["x"]}}}}}}';
  const r = parseImport(hostile, catalog);
  assert.equal(r.source, null);
  assert.equal(r.errors.length, 2);
  assert.match(r.errors[0], /status: must be one of the 13 status keys \(found an object\)/);
  assert.match(r.errors[1], /suggestedStatus: must be one of the 13 status keys \(found an array\)/);
  const stored = JSON.stringify({ version: 'v1', tasks: { 'FND-001': { status: { toString: null } } } });
  assert.equal(parseStored(stored, null).errors.length, 1);
});

test('report follows the ZT rules', () => {
  const state = {
    foundations: { 'FND-001': { status: 'not-started' } },
    'secure-govern': { 'SEC-002': { status: 'completed' } },
  };
  const r = buildReport(tasks, state, pillars);
  assert.deepEqual(r.roadmap.map((w) => [w.priority, w.window, w.tasks.map((t) => t.id)]), [
    ['P0', 'Immediate', ['SEC-001']],
    ['P1', '30 days', ['FND-001']],
    ['P2', '60 days', []],
    ['P3', '90+ days', []],
  ]);
  assert.deepEqual(r.topRisks.map((t) => t.id), ['SEC-001']);
  assert.deepEqual(r.nextSteps.map((t) => t.id), ['SEC-001', 'FND-001']);
  assert.deepEqual(r.lowHangingFruit.map((t) => t.id), ['FND-001']);
  assert.deepEqual(r.completion.find((c) => c.pillar === 'secure-govern'), {
    pillar: 'secure-govern', title: 'Secure and govern', total: 2, applicable: 2, completed: 1, reviewed: 1, percent: 50,
  });
  const many = Array.from({ length: 20 }, (_, i) => ({ ...tasks[1], id: `SEC-${String(i + 10).padStart(3, '0')}` }));
  assert.equal(buildReport(many, {}, pillars).nextSteps.length, 15);
  const fu = buildReport(tasks, { 'secure-govern': { 'SEC-001': { status: 'blocked' }, 'SEC-002': { suggestedStatus: 'completed' } } }, pillars);
  assert.deepEqual(fu.followUps.map((t) => t.id), ['SEC-001', 'SEC-002']);
  assert.ok(!fu.nextSteps.some((t) => t.id === 'SEC-001'), 'blocked tasks are risks, not next steps');
  // A readiness suggestion against an already reviewed task stays in follow-ups (F33).
  const readiness = JSON.stringify({
    workshopImport: {
      metadata: { formatVersion: '1.0' },
      configuration: { pillars: { 'secure-govern': { taskOverrides: { 'SEC-001': { status: 'blocked', notes: 'RA-N03 FAIL' } } } } },
    },
  });
  const imp = parseImport(readiness, catalog);
  const merged = applyImport({ 'SEC-001': { status: 'completed' } }, imp.pillars['secure-govern'], 'merge', imp.source);
  assert.equal(merged['SEC-001'].status, 'completed');
  assert.equal(merged['SEC-001'].suggestedStatus, 'blocked');
  const after = buildReport(tasks, { 'secure-govern': merged }, pillars);
  assert.deepEqual(after.followUps.map((t) => t.id), ['SEC-001']);
});
