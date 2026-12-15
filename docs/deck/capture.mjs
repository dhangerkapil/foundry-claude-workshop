// Capture the hub, board and roadmap report for the deck at 2x (device scale
// factor 2), light theme, 1280 px wide, full page. Run from site/ against a
// served build (see docs/deck/README.md):
//
//   node ../docs/deck/capture.mjs http://localhost:4321/foundry-claude-workshop/
//
// It writes hub.png, board.png and report.png to site/screenshots/deck/
// (not committed). The board and report use a throwaway workshop id, so they
// show the catalog with no entries.
import { createRequire } from 'node:module';
import { mkdirSync } from 'node:fs';
import path from 'node:path';

const require = createRequire(path.resolve('package.json'));
const { chromium } = require('@playwright/test');

const base = process.argv[2] || 'http://localhost:4321/foundry-claude-workshop/';
const out = path.resolve('screenshots', 'deck');
mkdirSync(out, { recursive: true });

const browser = await chromium.launch({ channel: process.env.PW_CHANNEL || 'msedge' });
const ctx = await browser.newContext({
  viewport: { width: 1280, height: 900 },
  deviceScaleFactor: 2,
  colorScheme: 'light',
});
const page = await ctx.newPage();
for (const [name, url] of [
  ['hub', ''],
  ['board', 'board/?workshop=deck-capture'],
  ['report', 'report/?workshop=deck-capture'],
]) {
  await page.goto(base + url, { waitUntil: 'networkidle' });
  await page.evaluate(() => document.documentElement.setAttribute('data-theme', 'light'));
  await page.waitForTimeout(500);
  await page.screenshot({ path: path.join(out, `${name}.png`), fullPage: true });
  console.log('wrote', path.join(out, `${name}.png`));
}
await browser.close();
