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
  exportJson,
  exportCsv,
  parseCsv,
  csvCell,
  CSV_COLUMNS,
  buildReport,
  NOTES_MAX,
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

test('applyImport replaces or merges', () => {
  const current = { 'SEC-001': { status: 'planned', owner: 'Ana', notes: 'old' }, 'SEC-002': { status: 'blocked' } };
  const incoming = { 'SEC-001': { status: 'completed' } };
  assert.deepEqual(applyImport(current, incoming, 'replace'), { 'SEC-001': { status: 'completed' } });
  assert.deepEqual(applyImport(current, incoming, 'merge'), {
    'SEC-001': { status: 'completed', owner: 'Ana', notes: 'old' },
    'SEC-002': { status: 'blocked' },
  });
  const merged = applyImport(current, { 'SEC-001': { notes: 'new', suggestedStatus: 'completed' } }, 'merge', 'readiness');
  assert.equal(merged['SEC-001'].notes, 'old\n\nnew');
  assert.equal(merged['SEC-001'].status, 'planned');
  assert.equal(current['SEC-001'].notes, 'old', 'input not mutated');
  assert.throws(() => applyImport(current, incoming, 'append'));
});

test('CSV export has the 19 columns, guards formulas and round-trips', () => {
  assert.equal(CSV_COLUMNS.length, 19);
  assert.equal(csvCell('=1+1'), `"'=1+1"`);
  assert.equal(csvCell('@SUM(A1)'), `"'@SUM(A1)"`);
  assert.equal(csvCell('-2'), `"'-2"`);
  assert.equal(csvCell('say "hi"'), '"say ""hi"""');
  const state = { 'secure-govern': { 'SEC-001': { status: 'in-progress', owner: '+Ana', notes: 'line 1\nline, 2', suggestedStatus: 'completed' } } };
  const csv = exportCsv(tasks, state);
  assert.ok(csv.endsWith('\r\n'));
  const rows = parseCsv(csv);
  assert.equal(rows.length, 4);
  assert.deepEqual(rows[0], CSV_COLUMNS);
  const sec = rows.find((r) => r[3] === 'SEC-001');
  assert.equal(sec[10], 'In Progress');
  assert.equal(sec[11], 'line 1\nline, 2');
  assert.equal(sec[13], "'+Ana");
  assert.equal(sec[16], 'AI_025');
  assert.equal(sec[17], 'RA-N03');
  assert.equal(sec[18], 'Completed');
  assert.equal(rows.find((r) => r[3] === 'FND-001')[4], `'=HYPERLINK("x")`);
  assert.equal(rows.find((r) => r[3] === 'SEC-002')[10], 'Not Reviewed');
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
});
