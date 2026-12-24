// Payment release challenge (A1), F322 and F323. The pure-library tests run
// any time; the dist/ checks need `npm run build` first, like site.test.mjs.
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync, existsSync } from 'node:fs';
import { join, resolve, dirname } from 'node:path';
import { fileURLToPath } from 'node:url';
import { loadCases, findCase, oneChangeAway, explain, ownerProblem, handoff, HUMAN_ROLES, TASK_ID, PILLAR } from '../../src/lib/challenge.mjs';
import { parseImport, mergeImport } from '../../src/lib/board-state.mjs';

const site = resolve(dirname(fileURLToPath(import.meta.url)), '..', '..');
const repo = resolve(site, '..');
const dist = join(site, 'dist');
const fixture = JSON.parse(readFileSync(join(repo, 'data', 'synthetic', 'payment_challenge.json'), 'utf8'));
const cases = loadCases(fixture);

test('fixture has the four contract cases and the library only looks them up', () => {
  assert.deepEqual(cases.map((c) => c.id).sort(), ['agent', 'below', 'checked', 'threshold']);
  for (const c of cases) assert.equal(findCase(cases, c), c);
  assert.equal(findCase(cases, { amount: 5, actor: 'human', checkers: 0 }), undefined);
  const threshold = cases.find((c) => c.id === 'threshold');
  assert.deepEqual(oneChangeAway(cases, threshold).map((o) => o.case.id).sort(), ['below', 'checked']);
  const checked = cases.find((c) => c.id === 'checked');
  assert.deepEqual(oneChangeAway(cases, checked).map((o) => o.case.id).sort(), ['agent', 'threshold']);
  assert.match(explain(cases.find((c) => c.id === 'below')), /screening, funds and duplicate checks already passed/);
  assert.match(explain(threshold), /\$10,000 or more/);
});

test('owner must be a human role; the handoff is a valid not-reviewed TLS-002 import with no status', () => {
  assert.ok(ownerProblem(''));
  assert.ok(ownerProblem('Claude agent'));
  assert.ok(ownerProblem('AI'));
  // F333: Lab 57's AI agent identity, and any other free text, is refused.
  for (const bad of ['AGT-016', 'agt-016', 'Payments bot', 'Ops lead']) assert.match(ownerProblem(bad), /never owns a release/, bad);
  assert.equal(ownerProblem('Payments operations lead'), '');
  for (const r of HUMAN_ROLES) assert.equal(ownerProblem(r), '', r);
  assert.throws(() => handoff({ owner: 'AGT-016', explored: cases, predictions: {} }), /never owns a release/);
  const h = handoff({ owner: 'Treasury manager', explored: cases, predictions: { threshold: 'allow' } }, new Date('2027-01-01T00:00:00Z'));
  const o = h.workshopImport.configuration.pillars[PILLAR].taskOverrides[TASK_ID];
  assert.equal(o.status, 'not-reviewed');
  assert.equal(o.suggestedStatus, 'follow-up');
  assert.match(o.evidence, /No payment was made/);
  assert.match(o.evidence, /threshold: USD 10,000, human, 0 checkers -> deny \(checker_required\) \(predicted allow, missed\)/);
  const imp = parseImport(JSON.stringify(h), new Map([[TASK_ID, PILLAR]]));
  assert.deepEqual(imp.errors, []);
  const s = mergeImport({}, imp.pillars[PILLAR], imp).state[TASK_ID];
  assert.equal(s.status, undefined, 'the board import never sets a status');
  assert.equal(s.owner, 'Treasury manager');
});

const page = (p) => readFileSync(join(dist, p, 'index.html'), 'utf8');
const text = (html) => html.replace(/<script[\s\S]*?<\/script>/g, '').replace(/<[^>]+>/g, ' ').replace(/&#36;/g, '$').replace(/\s+/g, ' ');

test('F323: /challenge/ renders exactly the fixture\'s outcomes, nothing else', { skip: !existsSync(join(dist, 'challenge', 'index.html')) && 'run `npm run build` first' }, () => {
  const html = page('challenge');
  const rows = [...html.matchAll(/<tr[^>]*data-case="([^"]+)"[^>]*data-decision="([^"]+)"/g)].map((m) => [m[1], m[2]]);
  assert.deepEqual(rows.sort(), cases.map((c) => [c.id, c.decision]).sort());
  const embedded = JSON.parse(/<script type="application\/json" id="pc-cases">([\s\S]*?)<\/script>/.exec(html)[1]);
  assert.deepEqual(embedded, cases);
  assert.doesNotMatch(html, /https?:\/\/(?!dhangerkapil\.github\.io|github\.com\/dhangerkapil)[^"' ]*\.(?:js|mjs)["']/, 'no third-party script');
});

test('F322: generated TLS-002 and SEC-005 pages say "$10,000 or more"', { skip: !existsSync(join(dist, 'tasks', 'tls-002', 'index.html')) && 'run `npm run build` first' }, () => {
  for (const id of ['tls-002', 'sec-005']) {
    const t = text(page(join('tasks', id)));
    assert.match(t, /\$10,000 or more/, `${id} must say "$10,000 or more"`);
    assert.doesNotMatch(t, /over (?:\$10,000|10,000 dollars)/, `${id} must not say "over $10,000"`);
  }
});
