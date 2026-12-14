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
];

for (const [name, path] of PAGES) {
  test(`${name} has no WCAG 2.2 AA violations`, async ({ page }) => {
    await page.goto(path);
    const results = await new AxeBuilder({ page })
      .withTags(['wcag2a', 'wcag2aa', 'wcag21a', 'wcag21aa', 'wcag22aa'])
      .analyze();
    expect(results.violations.map((v) => `${v.id}: ${v.nodes.map((n) => n.target).join(' | ')}`)).toEqual([]);
  });
}

test('hub mirrors the Zero Trust Workshop home', async ({ page }) => {
  await page.goto('');
  await expect(page.getByRole('heading', { level: 1 })).toHaveText('Agentic AI Immersion Workshop for Financial Services');
  for (const label of ['Launch the workshop board', 'Run the readiness assessment', 'Learn how to deliver', 'Start the labs']) {
    await expect(page.getByRole('link', { name: label }).first()).toBeVisible();
  }
  await expect(page.getByRole('heading', { name: 'Three tools, one mission' })).toBeVisible();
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

for (const [name, path] of [['hub', ''], ['guide', 'guide/']]) {
  test(`screenshot ${name}`, async ({ page }, info) => {
    await page.goto(path);
    await page.screenshot({ path: `screenshots/${name}-${info.project.name}.png`, fullPage: true });
  });
}
