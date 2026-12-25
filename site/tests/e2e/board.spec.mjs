import { test, expect } from '@playwright/test';
import AxeBuilder from '@axe-core/playwright';
import { readFileSync } from 'node:fs';

// Board, editor, export, import and report flows (T5). Every test starts
// with its own workshop id, so tests never share localStorage entries.
// Generous timeout: each flow runs several axe scans and downloads.
test.describe.configure({ timeout: 180_000 });
const AXE_TAGS = ['wcag2a', 'wcag2aa', 'wcag21a', 'wcag21aa', 'wcag22aa'];
const axe = async (page) => {
  const r = await new AxeBuilder({ page }).withTags(AXE_TAGS).analyze();
  expect(r.violations.map((v) => `${v.id}: ${v.nodes.map((n) => n.target).join(' | ')}`)).toEqual([]);
};
const shot = (page, info, name, fullPage = false) => page.screenshot({ path: `screenshots/${name}-${info.project.name}.png`, fullPage });
const card = (page, id) => page.locator(`.ws-card[data-task="${id}"]`);

async function editTask(page, id, { status, owner, notes, date }) {
  await card(page, id).click();
  const dlg = page.getByRole('dialog');
  await expect(dlg).toBeVisible();
  await expect(page.getByLabel('Status', { exact: true })).toBeFocused();
  await page.getByLabel('Status', { exact: true }).selectOption({ label: status });
  if (owner) await page.getByLabel('Owner', { exact: true }).fill(owner);
  if (date) await page.getByLabel('Target date', { exact: true }).fill(date);
  if (notes) await page.getByLabel('Notes', { exact: true }).fill(notes);
  await page.getByRole('button', { name: 'Save' }).click();
  await expect(dlg).toBeHidden();
}

test('board: tabs, keyboard, edit, persistence and axe', async ({ page }, info) => {
  await page.goto('board/?workshop=e2e-edit');
  await expect(page.getByRole('tablist', { name: 'Pillars' })).toBeVisible();
  await expect(page.getByRole('tab')).toHaveCount(9);
  await expect(page.getByRole('columnheader', { name: 'First' }).first()).toBeVisible();
  await axe(page);
  await shot(page, info, 'board', true);

  // Keyboard: arrows move between pillar tabs.
  const first = page.getByRole('tab').first();
  await first.focus();
  await page.keyboard.press('ArrowRight');
  await expect(page.getByRole('tab').nth(1)).toHaveAttribute('aria-selected', 'true');
  await expect(page.getByRole('tab').nth(1)).toBeFocused();
  await page.keyboard.press('Home');
  await expect(first).toHaveAttribute('aria-selected', 'true');

  // Keyboard: open a card with Enter, Escape closes and returns focus.
  await card(page, 'FND-001').focus();
  await page.keyboard.press('Enter');
  await expect(page.getByRole('dialog')).toBeVisible();
  await expect(page.getByLabel('Notes', { exact: true })).toHaveAttribute('maxlength', '1000');
  await expect(page.getByLabel('Status', { exact: true }).locator('option')).toHaveCount(13);
  await axe(page);
  await page.getByLabel('Owner', { exact: true }).fill('Platform lead');
  await page.getByLabel('Notes', { exact: true }).fill('Agreed in the session.');
  await page.locator('#ws-editor-save').scrollIntoViewIfNeeded();
  for (const theme of ['light', 'dark']) {
    await page.evaluate((t) => document.documentElement.setAttribute('data-theme', t), theme);
    const c = await new AxeBuilder({ page }).include('#ws-editor-save').withRules(['color-contrast']).analyze();
    expect(c.violations, `Save contrast (${theme})`).toEqual([]);
    expect(c.passes.length + c.incomplete.length, 'Save was checked').toBeGreaterThan(0);
  }
  await shot(page, info, 'board-editor');
  await page.keyboard.press('Escape');
  await expect(page.getByRole('dialog')).toBeHidden();
  await expect(card(page, 'FND-001')).toBeFocused();

  await editTask(page, 'FND-001', { status: 'In Progress', owner: 'Platform lead', notes: 'Agreed in the session.', date: '2027-03-31' });
  await expect(card(page, 'FND-001').locator('.ws-status')).toHaveText('In Progress');
  await expect(page.locator('#ws-live')).toContainText('FND-001 saved: In Progress');

  await page.reload();
  await expect(card(page, 'FND-001').locator('.ws-status')).toHaveText('In Progress');
  const stored = await page.evaluate(() => localStorage.getItem('aai:v1:e2e-edit:foundations'));
  expect(JSON.parse(stored).tasks['FND-001']).toEqual({
    status: 'in-progress',
    owner: 'Platform lead',
    targetDate: '2027-03-31',
    notes: 'Agreed in the session.',
  });
});

test('board: restore saved v1 entries and merge a legacy JSON export', async ({ page }) => {
  const saved = { status: 'blocked', owner: 'Risk lead', targetDate: '2027-03-01', notes: 'Awaiting review.' };
  const imported = { status: 'planned', suggestedStatus: 'follow-up', evidence: 'Synthetic receipt' };
  // Seed the old browser format independently of the current serializer.
  await page.goto('');
  await page.evaluate((entry) => localStorage.setItem('aai:v1:e2e-legacy:foundations',
    JSON.stringify({ version: 'v1', tasks: { 'FND-001': entry } })), saved);
  await page.goto('board/?workshop=e2e-legacy');
  await expect(card(page, 'FND-001').locator('.ws-status')).toHaveText('Blocked');
  const legacy = {
    metadata: { formatVersion: '1.0', tool: 'Agentic AI Immersion Workshop board', workshopId: 'old' },
    configuration: { pillars: { foundations: { taskOverrides: { 'FND-002': imported } } } },
  };
  await page.locator('#ws-import-file').setInputFiles({
    name: 'aai-board-old-2026-12-24.json', mimeType: 'application/json', buffer: Buffer.from(JSON.stringify(legacy)),
  });
  await expect(page.locator('#ws-live')).toContainText('Imported 1 task entry from board export');
  await page.reload();
  await expect(card(page, 'FND-002').locator('.ws-status')).toHaveText('Planned');
  const [json] = await Promise.all([page.waitForEvent('download'), page.getByRole('button', { name: 'Export JSON' }).click()]);
  const env = JSON.parse(readFileSync(await json.path(), 'utf8'));
  expect(env.metadata.workshopId).toBe('e2e-legacy');
  expect(env.configuration.pillars.foundations.taskOverrides).toEqual({ 'FND-001': saved, 'FND-002': imported });
});

test('board: export JSON and CSV', async ({ page }) => {
  await page.goto('board/?workshop=e2e-export');
  await editTask(page, 'FND-001', { status: 'Completed', owner: '=cmd|calc' });
  const [json] = await Promise.all([page.waitForEvent('download'), page.getByRole('button', { name: 'Export JSON' }).click()]);
  expect(json.suggestedFilename()).toMatch(/^claude-foundry-board-e2e-export-\d{4}-\d{2}-\d{2}\.json$/);
  const env = JSON.parse(readFileSync(await json.path(), 'utf8'));
  expect(env.metadata.formatVersion).toBe('1.0');
  expect(env.metadata.tool).toBe('Claude on Microsoft Foundry Workshop board');
  expect(env.metadata.workshopId).toBe('e2e-export');
  expect(env.configuration.pillars.foundations.taskOverrides['FND-001']).toEqual({ status: 'completed', owner: '=cmd|calc' });
  const [csv] = await Promise.all([page.waitForEvent('download'), page.getByRole('button', { name: 'Export CSV' }).click()]);
  expect(csv.suggestedFilename()).toMatch(/^claude-foundry-board-e2e-export-\d{4}-\d{2}-\d{2}\.csv$/);
  const text = readFileSync(await csv.path(), 'utf8').replace(/^﻿/, '');
  const [header, ...rows] = text.split('\r\n');
  expect(header).toBe(
    '"Task ID","Task Name","Status","Priority","Implementation Effort","User Impact","Phase","Functional Area","Swimlane","Dependencies","License","Notes","Link",' +
      '"Owner","Target date","Evidence","ZT ref","Check ID","Suggested status"',
  );
  const row = rows.find((r) => r.startsWith('"FND-001"'));
  expect(row).toContain('"completed"');
  expect(row).toContain(`"'=cmd|calc"`);
});

test('board: import a readiness export (suggestions) and reject a bad file', async ({ page }) => {
  await page.goto('board/?workshop=e2e-import');
  const readiness = {
    summary: {},
    workshopImport: {
      metadata: { formatVersion: '1.0' },
      configuration: { pillars: { foundations: { taskOverrides: { 'FND-002': { status: 'completed', notes: 'RA-F01 PASS' } } } } },
    },
  };
  await page.locator('#ws-import-file').setInputFiles({ name: 'agentic-readiness.json', mimeType: 'application/json', buffer: Buffer.from(JSON.stringify(readiness)) });
  await expect(page.locator('#ws-live')).toContainText('readiness export');
  await expect(card(page, 'FND-002').locator('.ws-status')).toHaveText('Not Reviewed');
  await expect(card(page, 'FND-002').locator('.ws-suggest')).toHaveText('Suggested: Completed');
  await card(page, 'FND-002').click();
  await expect(page.getByLabel('Notes', { exact: true })).toHaveValue('RA-F01 PASS');
  await page.getByRole('button', { name: 'Accept suggestion' }).click();
  await expect(page.getByLabel('Status', { exact: true })).toHaveValue('completed');
  await page.getByRole('button', { name: 'Save' }).click();
  await expect(card(page, 'FND-002').locator('.ws-status')).toHaveText('Completed');

  const bad = { metadata: { formatVersion: '1.0' }, configuration: { pillars: { foundations: { taskOverrides: { 'FND-002': { status: 'done' } } } } } };
  await page.locator('#ws-import-file').setInputFiles({ name: 'bad.json', mimeType: 'application/json', buffer: Buffer.from(JSON.stringify(bad)) });
  await expect(page.locator('#ws-errors')).toContainText('The import was rejected');
  await expect(card(page, 'FND-002').locator('.ws-status')).toHaveText('Completed');
});

test('board: clear all data', async ({ page }) => {
  await page.goto('board/?workshop=e2e-clear');
  await editTask(page, 'FND-001', { status: 'Blocked' });
  page.once('dialog', (d) => d.accept());
  await page.getByRole('button', { name: 'Clear all data' }).click();
  await expect(card(page, 'FND-001').locator('.ws-status')).toHaveText('Not Reviewed');
  expect(await page.evaluate(() => Object.keys(localStorage).filter((k) => k.startsWith('aai:v1:')))).toEqual([]);
});

test('board: blocked storage shows the banner', async ({ page }) => {
  await page.addInitScript(() => {
    Object.defineProperty(window, 'localStorage', { get() { throw new DOMException('blocked', 'SecurityError'); } });
  });
  await page.goto('board/');
  await expect(page.locator('#ws-storage-banner')).toBeVisible();
  await expect(page.locator('#ws-storage-banner')).toContainText("can't save board entries");
});

test('board: a full storage quota keeps saved entries readable, exportable and clearable', async ({ page }) => {
  await page.goto('board/?workshop=e2e-quota');
  await editTask(page, 'FND-001', { status: 'Completed', notes: 'Saved before the quota filled.' });
  await page.addInitScript(() => {
    Storage.prototype.setItem = function () {
      throw new DOMException('full', 'QuotaExceededError');
    };
  });
  await page.reload();
  await expect(page.locator('#ws-storage-banner')).toBeVisible();
  await expect(card(page, 'FND-001').locator('.ws-status')).toHaveText('Completed');
  const [json] = await Promise.all([page.waitForEvent('download'), page.getByRole('button', { name: 'Export JSON' }).click()]);
  const env = JSON.parse(readFileSync(await json.path(), 'utf8'));
  expect(env.configuration.pillars.foundations.taskOverrides['FND-001']).toEqual({ status: 'completed', notes: 'Saved before the quota filled.' });
  page.once('dialog', (d) => d.accept());
  await page.getByRole('button', { name: 'Clear all data' }).click();
  await expect(page.locator('#ws-live')).toContainText('All board data cleared from this browser.');
  expect(await page.evaluate(() => Object.keys(localStorage).filter((k) => k.startsWith('aai:v1:')))).toEqual([]);
});

test('board: every report link keeps the named workshop', async ({ page }) => {
  await page.goto('board/?workshop=e2e-links');
  const hrefs = await page.locator('a[href*="/report/"]').evaluateAll((as) => as.map((a) => a.href));
  expect(hrefs.length).toBeGreaterThanOrEqual(2);
  for (const h of hrefs) expect(new URL(h).searchParams.get('workshop')).toBe('e2e-links');
  await page.locator('main').getByRole('link', { name: 'report', exact: true }).first().click();
  await expect(page.locator('#wr-workshop')).toHaveText('e2e-links');
});

test('report: ZT rules from the board entries, printable, and axe', async ({ page }, info) => {
  await page.goto('board/?workshop=e2e-report');
  await editTask(page, 'FND-001', { status: 'Blocked', owner: 'Risk' });
  await page.getByRole('link', { name: 'Open the report' }).click();
  await expect(page).toHaveURL(/report\/\?workshop=e2e-report/);
  await expect(page.getByRole('heading', { name: 'Roadmap', exact: true })).toBeVisible();
  for (const h of ['P0: Immediate', 'P1: 30 days', 'P2: 60 days', 'P3: 90+ days']) {
    await expect(page.getByRole('heading', { name: new RegExp(`^${h.replace(/[+.]/g, '\\$&')}`) })).toBeVisible();
  }
  for (const h of ['Top risks', 'Next steps', 'Low-hanging fruit', 'Follow-ups', 'Completion by pillar']) {
    await expect(page.getByRole('heading', { name: h })).toBeVisible();
  }
  await expect(page.locator('#wr-risks')).toContainText('FND-001');
  await expect(page.locator('#wr-follow')).toContainText('FND-001');
  await expect(page.locator('#wr-next tbody tr')).toHaveCount(15);
  await expect(page.locator('#wr-empty')).toBeHidden();
  await axe(page);
  await shot(page, info, 'report', true);
  await page.emulateMedia({ media: 'print' });
  await expect(page.locator('#wr-print')).toBeHidden();
});
