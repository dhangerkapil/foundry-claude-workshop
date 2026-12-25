import { test, expect } from '@playwright/test';
import AxeBuilder from '@axe-core/playwright';
import { readFileSync } from 'node:fs';

const WORKSHOP = 'Claude on Microsoft Foundry Workshop';
const REPO = 'https://github.com/dhangerkapil/foundry-claude-workshop/blob/main';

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

test('hub introduces the workshop and links directly to labs and the guide', async ({ page, baseURL, isMobile }) => {
  await page.goto('');
  await expect(page.getByRole('heading', { level: 1 })).toHaveText(WORKSHOP);
  await expect(page).toHaveTitle(WORKSHOP);
  for (const property of ['og:title', 'og:site_name']) {
    await expect(page.locator(`meta[property="${property}"]`)).toHaveAttribute('content', WORKSHOP);
  }
  const description = await page.locator('meta[name="description"]').getAttribute('content');
  expect(description).toMatch(/hands-on labs.*Claude on Microsoft Foundry.*synthetic/i);
  await expect(page.locator('meta[property="og:description"]')).toHaveAttribute('content', description);
  const canonical = new URL(new URL(baseURL).pathname, 'https://dhangerkapil.github.io').href;
  await expect(page.locator('link[rel="canonical"]')).toHaveAttribute('href', canonical);
  await expect(page.locator('meta[property="og:url"]')).toHaveAttribute('content', canonical);

  const main = page.locator('main');
  await expect(main.getByRole('heading', { name: 'What you will do' })).toBeVisible();
  const example = main.getByRole('link', { name: 'Lab 02: First call' });
  await expect(example).toHaveAttribute('href', 'labs/02-first-call/');
  if (!isMobile) await expect(example).toBeInViewport();
  await expect(main).toContainText('synthetic data');
  expect(await main.innerText()).not.toMatch(/[?？]|\b(quiz|vote|predict|allow or deny|readiness assessment)\b/i);
  await expect(main.locator('input, form, [role="radio"], figure.ws-diagram')).toHaveCount(0);
  const actions = page.locator('.hero .actions a');
  await expect(actions).toHaveText(['Start the labs', 'Read the workshop guide']);
  await expect(actions.first()).toHaveClass(/\bprimary\b/);
  await expect(actions.last()).toHaveClass(/\bsecondary\b/);
  for (const [label, path] of [['Start the labs', 'labs/'], ['Read the workshop guide', 'guide/']]) {
    const link = main.getByRole('link', { name: label, exact: true });
    await expect(link).toBeVisible();
    expect(await link.evaluate((a) => a.href)).toBe(new URL(path, baseURL).href);
  }
  await actions.last().click();
  await expect(page).toHaveURL(new URL('guide/', baseURL).href);
  await expect(page.getByRole('heading', { level: 1 })).toHaveText('Workshop guide');
});

test('Start the labs goes straight to setup and the first Claude notebook', async ({ page }) => {
  await page.goto('');
  await page.getByRole('link', { name: 'Start the labs', exact: true }).click();
  await expect(page).toHaveURL(/\/labs\/$/);
  await expect(page.getByRole('heading', { level: 1 })).toHaveText('Hands-on labs');
  const steps = page.locator('main .sl-markdown-content > ol').first().locator('> li');
  await expect(steps).toHaveCount(3);
  await expect(steps.nth(0).getByRole('link', { name: /Lab 00/ })).toHaveAttribute('href', `${REPO}/00-setup/README.md`);
  await expect(steps.nth(0)).toContainText('authorized Azure access');
  await expect(steps.nth(2)).toContainText(/Optional.*no account/i);
  await steps.nth(1).getByRole('link', { name: /Lab 02.*Claude call/ }).click();
  await expect(page).toHaveURL(/\/labs\/02-first-call\/$/);
  await expect(page.getByRole('heading', { level: 1 })).toContainText('Claude call on Microsoft Foundry');
  const notebook = '01-messages-api/02-first-call.ipynb';
  await expect(page.getByRole('link', { name: notebook, exact: true })).toHaveAttribute('href', `${REPO}/${notebook}`);
});

test('guide has the three steps and a direct download of the public deck', async ({ page, baseURL }) => {
  await page.goto('guide/');
  for (const h of ['Step 1: Prepare', 'Step 2: Run the hands-on sessions', 'Step 3: Build an action plan', 'Help improve the workshop']) {
    await expect(page.getByRole('heading', { name: h })).toBeVisible();
  }
  const deck = page.getByRole('link', { name: `${WORKSHOP} customer deck (PowerPoint)` });
  const url = await deck.evaluate((a) => a.href);
  expect(url).toBe(new URL('downloads/claude-on-microsoft-foundry-workshop.pptx', baseURL).href);
  const response = await page.request.get(url);
  expect(response.status()).toBe(200);
  const source = readFileSync(new URL('../../../docs/deck/agentic-ai-immersion-workshop.pptx', import.meta.url));
  expect((await response.body()).equals(source)).toBe(true);
});

test('workshop title fits the header in light and dark themes', async ({ page, isMobile }) => {
  // Check both header layouts, including either side of the 50rem menu breakpoint.
  for (const path of ['', 'labs/']) {
    await page.goto(path);
    const title = page.locator('header.header .site-title');
    await expect(title).toHaveAccessibleName(WORKSHOP);
    await page.evaluate(() => document.fonts.ready);
    for (const width of isMobile ? [320, 360, 375, 385, 799] : [800, 801, 1024, 1366]) {
      await page.setViewportSize({ width, height: 850 });
      for (const theme of ['light', 'dark']) {
        await page.emulateMedia({ colorScheme: theme });
        await expect(page.locator('html')).toHaveAttribute('data-theme', theme);
        const overflow = await title.evaluate((a) => {
          const rect = a.getBoundingClientRect();
          const bar = a.closest('header').getBoundingClientRect();
          const box = a.parentElement;
          return {
            above: Math.max(0, bar.top - rect.top),
            below: Math.max(0, rect.bottom - bar.bottom),
            title: box.scrollWidth - box.clientWidth,
            page: document.documentElement.scrollWidth - innerWidth,
          };
        });
        const context = `${path || 'hub'} at ${width}px in ${theme} mode`;
        expect(Math.max(overflow.above, overflow.below, overflow.title), `${context} ${JSON.stringify(overflow)}`).toBeLessThanOrEqual(1);
        expect(overflow.page, context).toBeLessThanOrEqual(0);
      }
    }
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
  ['diagrams', 'diagrams/', 'reference-architecture'],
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

for (const [name, path] of [['hub', ''], ['guide', 'guide/'], ['diagrams', 'diagrams/']]) {
  test(`screenshot ${name}`, async ({ page }, info) => {
    await page.goto(path);
    const imgs = await loadDiagrams(page);
    // Back to the top, or the sticky header is painted over the page where the scroll stopped.
    await page.evaluate(() => window.scrollTo(0, 0));
    await page.screenshot({ path: `screenshots/${name}-${info.project.name}.png`, fullPage: true });
    if (name === 'hub') return;
    // The figure on its own, with the header hidden so it can't cover the diagram.
    await page.addStyleTag({ content: 'header.header { visibility: hidden !important; }' });
    await imgs.first().locator('xpath=ancestor::figure').screenshot({ path: `screenshots/${name}-diagram-${info.project.name}.png` });
  });
}
