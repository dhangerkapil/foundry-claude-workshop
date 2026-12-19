import { test } from 'node:test';
import assert from 'node:assert/strict';
import { existsSync, readFileSync } from 'node:fs';
import { boardData, folderPage, runSheetPage, loadCatalog } from '../../scripts/generate.mjs';

test('board data has every catalog task with its pillar and guidance URL', () => {
  const catalog = loadCatalog();
  const d = boardData(catalog);
  assert.equal(d.pillars.length, catalog.length);
  assert.equal(d.tasks.length, catalog.reduce((n, p) => n + p.tasks.length, 0));
  for (const t of d.tasks) {
    assert.match(t.url, /^tasks\/[a-z]{3}-\d{3}\/$/);
    assert.ok(['First', 'Then', 'Next'].includes(t.phase), t.id);
  }
  if (existsSync(new URL('../../src/data/board-catalog.json', import.meta.url))) {
    const built = JSON.parse(readFileSync(new URL('../../src/data/board-catalog.json', import.meta.url), 'utf8'));
    assert.equal(built.tasks.length, d.tasks.length);
  }
});

test('folder README pages are customer pages with links to GitHub', () => {
  const page = folderPage('03-structured-outputs', '# Structured outputs\r\n\r\nOpen [the lab](10-json-from-prompt.ipynb).\n');
  assert.match(page, /^title: "Structured outputs"$/m);
  assert.match(page, /^audience: customer$/m);
  assert.match(page, /\(https:\/\/github\.com\/dhangerkapil\/foundry-claude-workshop\/blob\/main\/03-structured-outputs\/10-json-from-prompt\.ipynb\)/);
});

test('run sheets are facilitator-only pages', () => {
  const page = runSheetPage('07-cache-ordering', '# Run sheet: Lab 07\n\nSay this.\n');
  assert.match(page, /^audience: facilitator$/m);
  assert.match(page, /^title: "Run sheet: Lab 07"$/m);
});
