// Capture only the portions the deck uses at 2x, light theme, 1280 px wide
// (the hub 1024 px wide).
// The full roadmap can exceed the browser's maximum image height. Run from site/ against a
// served build (see docs/deck/README.md):
//
//   node ../docs/deck/capture.mjs http://localhost:4321/foundry-claude-workshop/
//
// It writes hub.png, board.png, report.png and challenge.png to
// site/screenshots/deck/ (not committed). The board and report use a
// throwaway workshop id, so they show the catalog with no entries. The
// challenge is captured as its first step only, before any prediction (the
// release request and the question), so the slide never gives the answer away.
import { createRequire } from 'node:module';
import { mkdirSync } from 'node:fs';
import path from 'node:path';

const require = createRequire(path.resolve('package.json'));
const { chromium } = require('@playwright/test');

const base = process.argv[2] || 'http://localhost:4321/foundry-claude-workshop/';
const out = path.resolve('screenshots', 'deck');
mkdirSync(out, { recursive: true });

const browser = await chromium.launch({ channel: process.env.PW_CHANNEL || (process.env.CI ? undefined : 'msedge') });
const ctx = await browser.newContext({
  viewport: { width: 1280, height: 900 },
  deviceScaleFactor: 2,
  colorScheme: 'light',
});
const page = await ctx.newPage();
try {
  for (const [name, url, height] of [
    ['challenge', 'challenge/'],
    ['hub', '', 960],
    ['board', 'board/?workshop=deck-capture', 1900],
    ['report', 'report/?workshop=deck-capture', 1400],
  ]) {
    // The hub is captured 1024 px wide so its hero and first row of lab cards
    // fit one legible crop; the other pages stay 1280 px wide.
    await page.setViewportSize({ width: name === 'hub' ? 1024 : 1280, height: 900 });
    const response = await page.goto(base + url, { waitUntil: 'load' });
    if (!response.ok()) throw new Error(`${url}: HTTP ${response.status()}`);
    await page.evaluate(async () => {
      document.documentElement.setAttribute('data-theme', 'light');
      await document.fonts.ready;
    });
    const options = { path: path.join(out, `${name}.png`), animations: 'disabled', timeout: 120_000 };
    if (name === 'challenge') {
      await page.locator('#pc-key[hidden]').waitFor({ state: 'attached' });
      await page.locator('.pc-step').first().screenshot(options);
    } else {
      if (name === 'board') await page.locator('.ws-card').first().waitFor();
      const width = page.viewportSize().width;
      await page.screenshot({ ...options, fullPage: true, clip: { x: 0, y: 0, width, height } });
    }
    console.log('wrote', options.path);
  }
} finally {
  await browser.close();
}
