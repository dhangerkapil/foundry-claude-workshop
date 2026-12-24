import { test, expect } from '@playwright/test';
import AxeBuilder from '@axe-core/playwright';
import { readFileSync } from 'node:fs';
import { resolve, dirname } from 'node:path';
import { fileURLToPath } from 'node:url';

// Payment release challenge (A1) and the F321 board import protection,
// on desktop and mobile. Outcomes are read from the same fixture the page uses.
test.describe.configure({ timeout: 180_000 });
const here = dirname(fileURLToPath(import.meta.url));
const fixture = JSON.parse(readFileSync(resolve(here, '..', '..', '..', 'data', 'synthetic', 'payment_challenge.json'), 'utf8'));
const decision = Object.fromEntries(fixture.cases.map((c) => [c.id, c.decision === 'allow' ? 'Allowed' : 'Denied']));
const AXE_TAGS = ['wcag2a', 'wcag2aa', 'wcag21a', 'wcag21aa', 'wcag22aa'];
const axe = async (page) => {
  const r = await new AxeBuilder({ page }).withTags(AXE_TAGS).analyze();
  expect(r.violations.map((v) => `${v.id}: ${v.nodes.map((n) => n.target).join(' | ')}`)).toEqual([]);
};
const shot = (page, info, name, fullPage = false) => page.screenshot({ path: `screenshots/${name}-${info.project.name}.png`, fullPage });
const card = (page, id) => page.locator(`.ws-card[data-task="${id}"]`);

async function predict(page, guess, id) {
  await page.getByRole('radio', { name: guess }).check();
  await page.getByRole('button', { name: 'Check my prediction' }).click();
  await expect(page.locator('#pc-result')).toContainText(decision[id]);
}

/** Walk all four cases with single-input changes, then download the handoff. */
async function playChallenge(page, owner = 'Payments operations lead') {
  await page.goto('challenge/');
  await expect(page.getByRole('heading', { level: 1 })).toContainText('Payment release challenge');
  await expect(page.locator('#pc-amount')).toHaveText('USD 10,000');
  // The handoff needs at least two explored cases and a human owner.
  await page.getByLabel(/Who owns the release decision/).fill('Claude agent');
  await page.getByRole('button', { name: 'Download the board handoff (JSON)' }).click();
  await expect(page.locator('#pc-owner-error')).toContainText('An AI never owns a release');
  await predict(page, 'Allowed', 'threshold');
  await expect(page.locator('#pc-result')).toContainText('You predicted allowed');
  await expect(page.locator('#pc-result')).toContainText('$10,000 or more');
  await page.getByRole('button', { name: 'Change the amount to USD 9,999' }).click();
  await expect(page.locator('#pc-amount')).toHaveText('USD 9,999');
  await predict(page, 'Allowed', 'below');
  await expect(page.locator('#pc-result')).toContainText('The decision goes from denied to allowed');
  await expect(page.locator('#pc-result')).toContainText('screening, funds and duplicate checks already passed');
  await page.getByRole('button', { name: 'Change the amount to USD 10,000' }).click();
  await predict(page, 'Denied', 'threshold');
  await page.getByRole('button', { name: 'Change the checkers to 1 eligible independent checker' }).click();
  await predict(page, 'Allowed', 'checked');
  await page.getByRole('button', { name: 'Change who releases to an AI agent' }).click();
  await predict(page, 'Denied', 'agent');
  await expect(page.locator('#pc-result')).toContainText('An AI agent never releases a payment');
  await expect(page.locator('#pc-progress')).toContainText('4 of 4');
  await page.getByLabel(/Who owns the release decision/).fill(owner);
  const [dl] = await Promise.all([page.waitForEvent('download'), page.getByRole('button', { name: 'Download the board handoff (JSON)' }).click()]);
  return { name: dl.suggestedFilename(), body: readFileSync(await dl.path(), 'utf8') };
}

test('challenge: predict, change one input, name the owner, handoff; no remote calls; axe', async ({ page }, info) => {
  const remote = [];
  page.on('request', (r) => {
    const u = new URL(r.url());
    if (u.hostname !== 'localhost') remote.push(r.url());
  });
  const { name, body } = await playChallenge(page);
  expect(name).toBe('challenge-a1-tls-002.json');
  const o = JSON.parse(body).workshopImport.configuration.pillars['tools-mcp-skills'].taskOverrides['TLS-002'];
  expect(o.status).toBe('not-reviewed');
  expect(o.suggestedStatus).toBe('follow-up');
  expect(o.owner).toBe('Payments operations lead');
  for (const c of fixture.cases) expect(o.evidence).toContain(`${c.id}: `);
  // The answer key table shows exactly the fixture's four outcomes.
  const rows = page.locator('#pc-cases-table tbody tr');
  await expect(rows).toHaveCount(fixture.cases.length);
  await axe(page);
  await shot(page, info, 'challenge', true);
  expect(remote).toEqual([]);
});

test('F321: challenge handoff, room sets owner and date, Lab 62 import keeps them; explicit replace', async ({ page }) => {
  const { body } = await playChallenge(page);
  await page.goto('board/?workshop=e2e-f321');
  await page.getByRole('tab', { name: /Tools, MCP and skills/ }).click();
  await page.locator('#ws-import-file').setInputFiles({ name: 'challenge-a1-tls-002.json', mimeType: 'application/json', buffer: Buffer.from(body) });
  await expect(card(page, 'TLS-002').locator('.ws-status')).toHaveText('Not Reviewed');
  await expect(card(page, 'TLS-002').locator('.ws-suggest')).toHaveText('Suggested: Follow Up');
  // The room sets the owner and the date.
  await card(page, 'TLS-002').click();
  await page.getByLabel('Owner', { exact: true }).fill('Case reviewer');
  await page.getByLabel('Target date', { exact: true }).fill('2027-02-05');
  await page.getByRole('button', { name: 'Save' }).click();
  // Lab 62's board import, in the shape the notebook writes.
  const lab62 = {
    workshopImport: {
      metadata: { formatVersion: '1.0', exportDate: '2026-12-24', source: 'fsi-workshop capstone 62' },
      configuration: { pillars: { 'tools-mcp-skills': { taskOverrides: { 'TLS-002': {
        status: 'not-reviewed', suggestedStatus: 'in-progress', owner: 'Payments operations lead', targetDate: '2027-01-15', notes: 'PAY-0001 deny/hold; PAY-0002 deny/human',
      } } } } },
    },
  };
  await page.locator('#ws-import-file').setInputFiles({ name: 'board-import.json', mimeType: 'application/json', buffer: Buffer.from(JSON.stringify(lab62)) });
  const conflicts = page.locator('#ws-conflicts');
  await expect(conflicts).toBeVisible();
  await expect(conflicts).toContainText('TLS-002 Owner: room "Case reviewer", import "Payments operations lead"');
  await expect(conflicts).toContainText('TLS-002 Target date: room "2027-02-05", import "2027-01-15"');
  await expect(conflicts).toContainText('TLS-002 Suggested follow-up: room "Follow Up", import "In Progress"');
  await expect(card(page, 'TLS-002').locator('.ws-status')).toHaveText('Not Reviewed');
  await expect(card(page, 'TLS-002').locator('.ws-suggest')).toHaveText('Suggested: Follow Up');
  await card(page, 'TLS-002').click();
  await expect(page.getByLabel('Owner', { exact: true })).toHaveValue('Case reviewer');
  await expect(page.getByLabel('Target date', { exact: true })).toHaveValue('2027-02-05');
  await expect(page.getByLabel('Evidence', { exact: true })).toHaveValue(/\[Payment release challenge A1\][\s\S]*No payment was made/);
  await expect(page.getByLabel('Notes', { exact: true })).toHaveValue(/\[fsi-workshop capstone 62\] PAY-0001 deny\/hold/);
  await page.getByRole('button', { name: 'Cancel' }).click();

  // Report, CSV and the exported JSON restored into a fresh workshop keep the room's values.
  const [csv] = await Promise.all([page.waitForEvent('download'), page.getByRole('button', { name: 'Export CSV' }).click()]);
  const row = readFileSync(await csv.path(), 'utf8').split('\r\n').find((r) => r.startsWith('"TLS-002"'));
  expect(row).toContain('"not-reviewed"');
  expect(row).toContain('"Case reviewer","2027-02-05"');
  expect(row).toContain('"follow-up"');
  const [json] = await Promise.all([page.waitForEvent('download'), page.getByRole('button', { name: 'Export JSON' }).click()]);
  const exported = readFileSync(await json.path(), 'utf8');
  const t = JSON.parse(exported).configuration.pillars['tools-mcp-skills'].taskOverrides['TLS-002'];
  expect(t).toMatchObject({ owner: 'Case reviewer', targetDate: '2027-02-05', suggestedStatus: 'follow-up' });
  expect(t.status ?? 'not-reviewed').toBe('not-reviewed');
  expect(t.evidence).toContain('[Payment release challenge A1]');
  expect(t.notes).toContain('[fsi-workshop capstone 62]');
  await page.getByRole('link', { name: 'Open the report' }).click();
  await expect(page.locator('#wr-follow')).toContainText('Case reviewer');
  await expect(page.locator('#wr-follow')).toContainText('2027-02-05');

  await page.goto('board/?workshop=e2e-f321-restore');
  await page.locator('#ws-import-file').setInputFiles({ name: 'restore.json', mimeType: 'application/json', buffer: Buffer.from(exported) });
  await page.getByRole('tab', { name: /Tools, MCP and skills/ }).click();
  await card(page, 'TLS-002').click();
  await expect(page.getByLabel('Owner', { exact: true })).toHaveValue('Case reviewer');
  await expect(page.getByLabel('Target date', { exact: true })).toHaveValue('2027-02-05');
  await expect(page.getByLabel('Status', { exact: true })).toHaveValue('not-reviewed');
  await page.getByRole('button', { name: 'Cancel' }).click();

  // The explicit confirm path: tick owner and date, replace.
  await page.goto('board/?workshop=e2e-f321');
  await page.getByRole('tab', { name: /Tools, MCP and skills/ }).click();
  await page.locator('#ws-import-file').setInputFiles({ name: 'board-import.json', mimeType: 'application/json', buffer: Buffer.from(JSON.stringify(lab62)) });
  await page.getByLabel(/TLS-002 Owner:/).check();
  await page.getByLabel(/TLS-002 Target date:/).check();
  await page.getByRole('button', { name: 'Replace ticked fields' }).click();
  await expect(page.locator('#ws-conflicts')).toBeHidden();
  await card(page, 'TLS-002').click();
  await expect(page.getByLabel('Owner', { exact: true })).toHaveValue('Payments operations lead');
  await expect(page.getByLabel('Target date', { exact: true })).toHaveValue('2027-01-15');
  await expect(page.getByLabel('Evidence', { exact: true })).toHaveValue(/\[Payment release challenge A1\]/);
  await page.getByRole('button', { name: 'Cancel' }).click();
  await expect(card(page, 'TLS-002').locator('.ws-suggest')).toHaveText('Suggested: Follow Up');
  await axe(page);
});

test('board: Replace my entries needs an explicit confirm', async ({ page }) => {
  await page.goto('board/?workshop=e2e-replace');
  await card(page, 'FND-001').click();
  await page.getByLabel('Owner', { exact: true }).fill('Keep me');
  await page.getByRole('button', { name: 'Save' }).click();
  await page.getByLabel('Import mode').selectOption('replace');
  const empty = { metadata: { formatVersion: '1.0' }, configuration: { pillars: { foundations: { taskOverrides: {} } } } };
  page.once('dialog', (d) => d.dismiss());
  await page.locator('#ws-import-file').setInputFiles({ name: 'empty.json', mimeType: 'application/json', buffer: Buffer.from(JSON.stringify(empty)) });
  await expect(page.locator('#ws-live')).toContainText('Import cancelled');
  await card(page, 'FND-001').click();
  await expect(page.getByLabel('Owner', { exact: true })).toHaveValue('Keep me');
});

test('home leads with the challenge, not the empty board', async ({ page }) => {
  await page.goto('');
  const primary = page.locator('.hero .actions a').first();
  await expect(primary).toHaveText(/Try the 10-minute challenge/);
  await expect(primary).toHaveAttribute('href', /challenge\/$/);
  await page.goto('assess/');
  await expect(page.locator('main')).not.toContainText('Coming soon');
  await expect(page.locator('main')).toContainText('fsi-workshop assess --dry-run');
});
