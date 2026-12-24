import { test, expect } from '@playwright/test';
import AxeBuilder from '@axe-core/playwright';

// Representative pages: hub, guide, delivery guide, a pillar, a task, the
// catalog index, what's new, FAQs and the two placeholders.
const PAGES = [
  ['hub', ''],
  ['guide', 'guide/'],
  ['delivery-guide', 'guide/delivery-guide/'],
  ['pillar', 'pillars/secure-govern/'],
  ['task', 'tasks/sec-001/'],
  ['tasks', 'tasks/'],
  ['labs', 'labs/'],
  ['lab', 'labs/07-cache-ordering/'],
  ['lab-fenced', 'labs/36-hosted-claude-agent/'],
  ['whats-new', 'whats-new/'],
  ['faq-general', 'faq/general/'],
  ['faq-facilitator', 'faq/facilitator/'],
  ['board', 'board/'],
  ['assess', 'assess/'],
  ['report', 'report/'],
  ['lab-folder', 'labs/folders/03-structured-outputs/'],
  ['diagrams', 'diagrams/'],
  ['pillars', 'pillars/'],
  ['capstone-folder', 'labs/folders/18-capstone/'],
];

for (const [name, path] of PAGES) {
  test(`${name} has no WCAG 2.2 AA violations`, async ({ page }) => {
    await page.goto(path);
    // Expressive Code makes wide code blocks focusable from a debounced idle callback;
    // wait for it, or axe can race it on a busy machine (scrollable-region-focusable).
    await page.waitForFunction(() =>
      [...document.querySelectorAll('.expressive-code pre')].every((p) => p.scrollWidth <= p.clientWidth || p.hasAttribute('tabindex')),
    );
    const results = await new AxeBuilder({ page })
      .withTags(['wcag2a', 'wcag2aa', 'wcag21a', 'wcag21aa', 'wcag22aa'])
      .analyze();
    expect(results.violations.map((v) => `${v.id}: ${v.nodes.map((n) => n.target).join(' | ')}`)).toEqual([]);
  });
}

test('hub mirrors the Zero Trust Workshop home', async ({ page }) => {
  await page.goto('');
  await expect(page.getByRole('heading', { level: 1 })).toHaveText('Agentic AI Immersion Workshop for Financial Services');
  for (const label of ['Try the 10-minute challenge', 'Start the labs', 'Read the workshop guide', 'Run the readiness assessment']) {
    await expect(page.getByRole('link', { name: label }).first()).toBeVisible();
  }
  await expect(page.getByRole('heading', { name: 'One decision, three tools' })).toBeVisible();
  await expect(page.getByRole('heading', { name: 'How it works' })).toBeVisible();
  await expect(page.getByRole('heading', { name: 'Ready to get started?' })).toBeVisible();
  await expect(page.getByText('NEW', { exact: true })).toBeVisible();
});

test('guide has the three steps', async ({ page }) => {
  await page.goto('guide/');
  for (const h of ['Step 1: Prepare', 'Step 2: Run the immersion', 'Step 3: Build an action plan', 'Help improve the workshop']) {
    await expect(page.getByRole('heading', { name: h })).toBeVisible();
  }
});

test('hub navigation works at the current width', async ({ page }, info) => {
  await page.goto('');
  if (info.project.name === 'mobile') {
    await expect(page.locator('nav[aria-label="Workshop"]')).toBeHidden();
    const menu = page.locator('.ws-mobilenav');
    await menu.locator('summary').click();
    const nav = page.getByRole('navigation', { name: 'Workshop menu' });
    for (const label of ['Plan', 'Pillars', 'Hands-on labs', 'Delivery guide', 'Board', 'Assess', 'General', 'Facilitator']) {
      await expect(nav.getByRole('link', { name: label, exact: true })).toBeVisible();
    }
    const results = await new AxeBuilder({ page }).withTags(['wcag2a', 'wcag2aa', 'wcag21a', 'wcag21aa', 'wcag22aa']).analyze();
    expect(results.violations.map((v) => v.id)).toEqual([]);
    await page.screenshot({ path: 'screenshots/hub-mobile-menu-open.png' });
    await nav.getByRole('link', { name: 'General', exact: true }).click();
    await expect(page).toHaveURL(/\/faq\/general\/$/);
  } else {
    await expect(page.locator('.ws-mobilenav')).toBeHidden();
    await expect(page.locator('nav[aria-label="Workshop"]').getByRole('link', { name: 'Plan' })).toBeVisible();
  }
});

// Short landscape phones: every menu link must be reachable (scrolled into the
// viewport inside the bounded menu) and followable, not just "visible".
for (const [w, h] of [[667, 375], [568, 320]]) {
  test(`hub menu links are reachable at ${w}x${h} landscape`, async ({ page }, info) => {
    test.skip(info.project.name !== 'mobile', 'mobile project only');
    await page.setViewportSize({ width: w, height: h });
    const labels = ['Plan', 'Pillars', 'Hands-on labs', 'Delivery guide', 'Board', 'Assess', 'General', 'Facilitator', "What's new"];
    for (const label of labels) {
      await page.goto('');
      await page.locator('.ws-mobilenav summary').click();
      const nav = page.getByRole('navigation', { name: 'Workshop menu' });
      const box = await nav.boundingBox();
      expect(box.y + box.height).toBeLessThanOrEqual(h);
      const link = nav.getByRole('link', { name: label, exact: true });
      await link.scrollIntoViewIfNeeded();
      const lb = await link.boundingBox();
      expect(lb.y).toBeGreaterThanOrEqual(0);
      expect(lb.y + lb.height).toBeLessThanOrEqual(h);
      const target = await link.getAttribute('href');
      await link.click();
      await expect(page).toHaveURL(new RegExp(`${target.replace(/[.*+?^${}()|[\]\\]/g, '\\$&')}$`));
    }
  });
}

// Diagrams are lazy-loaded: scroll each into view and wait until it has decoded.
async function loadDiagrams(page) {
  const imgs = page.locator('figure.ws-diagram img');
  for (let i = 0; i < (await imgs.count()); i++) {
    await imgs.nth(i).scrollIntoViewIfNeeded();
    await expect.poll(() => imgs.nth(i).evaluate((el) => el.complete && el.naturalWidth > 0)).toBe(true);
  }
  return imgs;
}

// T30: each page embeds its diagram, scaled to the content column, with alt text,
// a caption, and a link that opens the SVG full size (to zoom on a phone).
for (const [name, path, diagram] of [
  ['hub', '', 'reference-architecture'],
  ['guide', 'guide/', 'engagement-model'],
  ['delivery-guide', 'guide/delivery-guide/', 'engagement-model'],
  ['pillars', 'pillars/', 'pillar-map'],
  ['capstone pillar', 'pillars/operate-cost/', 'story-spine'],
  ['capstone', 'labs/folders/18-capstone/', 'story-spine'],
]) {
  test(`${name} shows the ${diagram} diagram responsively`, async ({ page }) => {
    await page.goto(path);
    const fig = page.locator(`#figure-${diagram}`);
    await expect(fig).toHaveCount(1);
    await loadDiagrams(page);
    const img = fig.locator('img');
    expect((await img.getAttribute('alt')).length).toBeGreaterThan(80);
    await expect(fig.locator('figcaption')).toContainText(/\S/);
    const { w, vw, sw } = await img.evaluate((el) => ({
      w: el.getBoundingClientRect().width,
      vw: document.documentElement.clientWidth,
      sw: document.documentElement.scrollWidth,
    }));
    expect(w).toBeLessThanOrEqual(vw);
    expect(sw).toBeLessThanOrEqual(vw);
    for (const label of [/^Open full size/, /^Text version/, /^Editable draw\.io source/]) {
      await expect(fig.getByRole('link', { name: label })).toBeVisible();
    }
    const res = await page.request.get(await fig.locator('a.ws-diagram-img').getAttribute('href'));
    expect(res.status()).toBe(200);
    expect(res.headers()['content-type']).toContain('image/svg+xml');
    await fig.locator('a.ws-diagram-img').click();
    await expect(page).toHaveURL(new RegExp(`/diagrams/${diagram}\\.svg$`));
  });
}

test('the text version link lands on the prose equivalent', async ({ page }) => {
  await page.goto('guide/');
  await page.locator('#figure-engagement-model').getByRole('link', { name: /^Text version/ }).click();
  await expect(page).toHaveURL(/\/diagrams\/#2-engagement-model$/);
  await expect(page.getByRole('heading', { name: '2. Engagement model' })).toBeInViewport();
});

for (const [name, path] of [['hub', ''], ['guide', 'guide/']]) {
  test(`screenshot ${name}`, async ({ page }, info) => {
    await page.goto(path);
    const imgs = await loadDiagrams(page);
    // Back to the top, or the sticky header is painted over the page where the scroll stopped.
    await page.evaluate(() => window.scrollTo(0, 0));
    await page.screenshot({ path: `screenshots/${name}-${info.project.name}.png`, fullPage: true });
    // The figure on its own, with the header hidden so it can't cover the diagram.
    await page.addStyleTag({ content: 'header.header { visibility: hidden !important; }' });
    await imgs.first().locator('xpath=ancestor::figure').screenshot({ path: `screenshots/${name}-diagram-${info.project.name}.png` });
  });
}
