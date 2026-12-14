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
  ['whats-new', 'whats-new/'],
  ['faq-general', 'faq/general/'],
  ['faq-facilitator', 'faq/facilitator/'],
  ['board', 'board/'],
  ['assess', 'assess/'],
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

for (const [name, path] of [['hub', ''], ['guide', 'guide/']]) {
  test(`screenshot ${name}`, async ({ page }, info) => {
    await page.goto(path);
    await page.screenshot({ path: `screenshots/${name}-${info.project.name}.png`, fullPage: true });
  });
}
