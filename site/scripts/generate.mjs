// Generates the pillar pages, one page per catalog task and the labs index
// from ../catalog/tasks/*.yaml. Output folders are gitignored and rebuilt on
// every `npm run build`, so the catalog stays the single source of truth.
import { readFileSync, writeFileSync, mkdirSync, rmSync, readdirSync, existsSync } from 'node:fs';
import { dirname, join, resolve } from 'node:path';
import { fileURLToPath } from 'node:url';
import { parse } from 'yaml';

const here = dirname(fileURLToPath(import.meta.url));
const site = resolve(here, '..');
const repo = resolve(site, '..');
const docs = join(site, 'src', 'content', 'docs');
const REPO_URL = 'https://github.com/dhangerkapil/foundry-claude-workshop/blob/main';

export const STATUS_LABELS = {
  'not-reviewed': 'Not Reviewed',
  'not-started': 'Not Started',
  'in-planning': 'In Planning',
  planned: 'Planned',
  'in-progress': 'In Progress',
  completed: 'Completed',
  blocked: 'Blocked',
  'first-party-other': 'First Party Other',
  'third-party': 'Third Party',
  'will-not-pursue': 'Will Not Pursue',
  'ms-roadmap': 'MS Roadmap',
  'follow-up': 'Follow Up',
  'not-applicable': 'Not Applicable',
};

export function loadCatalog(root = repo) {
  const dir = join(root, 'catalog', 'tasks');
  return readdirSync(dir)
    .filter((f) => f.endsWith('.yaml'))
    .map((f) => parse(readFileSync(join(dir, f), 'utf8')))
    .sort((a, b) => a.order - b.order);
}

/** Lab number -> { n, title, path, built, ext } from the notebooks on disk and the planned list. */
export function loadLabs(root = repo) {
  const labs = new Map();
  labs.set(0, { n: 0, title: 'Setup and preflight', path: '00-setup/README.md', built: true });
  for (const folder of readdirSync(root).filter((d) => /^\d\d-/.test(d))) {
    const full = join(root, folder);
    let files;
    try {
      files = readdirSync(full);
    } catch {
      continue;
    }
    for (const f of files.filter((x) => /^\d\d-.*\.ipynb$/.test(x))) {
      const n = Number(f.slice(0, 2));
      const title = f.slice(3, -6).replace(/-/g, ' ');
      labs.set(n, { n, title: title[0].toUpperCase() + title.slice(1), path: `${folder}/${f}`, built: true });
    }
  }
  const planned = JSON.parse(readFileSync(join(site, 'src', 'data', 'planned-labs.json'), 'utf8'));
  for (const [num, lab] of Object.entries(planned.labs)) {
    const n = Number(num);
    if (!labs.has(n)) {
      labs.set(n, { n, title: lab.title, path: `${planned.folders[lab.folder]}/`, built: false, ext: !!lab.ext });
    }
  }
  return labs;
}

const esc = (s) => String(s).replace(/[<>{}]/g, (c) => ({ '<': '&lt;', '>': '&gt;', '{': '&#123;', '}': '&#125;' })[c]);
const yamlStr = (s) => JSON.stringify(String(s));
const pad = (n) => String(n).padStart(2, '0');

function labLine(lab) {
  if (!lab) return '';
  const state = lab.built ? 'built' : lab.ext ? 'planned, extension' : 'planned';
  const link = lab.built ? `[${esc(lab.title)}](${REPO_URL}/${lab.path})` : esc(lab.title);
  return `- Lab ${pad(lab.n)}: ${link} (${state})`;
}

function taskPage(pillar, t, labs) {
  const labLines = (t.labs ?? []).map((n) => labLine(labs.get(n))).filter(Boolean);
  const lines = [
    '---',
    `title: ${yamlStr(`${t.id}: ${t.title}`)}`,
    `description: ${yamlStr(t.overview.trim().split('. ')[0])}`,
    'audience: customer',
    'sidebar:',
    '  hidden: true',
    'pagefind: true',
    '---',
    '',
    `<dl class="ws-meta">`,
    `<dt>Pillar</dt><dd><a href="../../pillars/${pillar.pillar}/">${esc(pillar.title)}</a></dd>`,
    `<dt>Area / swimlane</dt><dd>${esc(t.area)} / ${esc(t.swimlane)}</dd>`,
    `<dt>Phase</dt><dd>${t.phase}</dd>`,
    `<dt>Priority</dt><dd>${t.priority}</dd>`,
    `<dt>Implementation effort</dt><dd>${t.effort}</dd>`,
    `<dt>User impact</dt><dd>${t.user_impact}</dd>`,
    `<dt>Risk tier</dt><dd>${t.risk_tier}</dd>`,
    `<dt>Default status</dt><dd>${STATUS_LABELS[t.status]}</dd>`,
    `</dl>`,
    '',
    '## Overview',
    '',
    esc(t.overview.trim()),
    '',
  ];
  if (t.fsi_angle) lines.push('## Financial services angle', '', esc(t.fsi_angle.trim()), '');
  if (t.prerequisites?.length) {
    lines.push('## Prerequisites', '', ...t.prerequisites.map((p) => `- ${esc(p)}`), '');
  }
  lines.push('## Labs', '', ...(labLines.length ? labLines : ['No lab yet: discuss this task in the board session.']), '');
  if (t.checks?.length) {
    lines.push(
      '## Readiness checks',
      '',
      `The [readiness assessment](../../assess/) reports these checks: ${t.checks.map((c) => `\`${c}\``).join(', ')}.`,
      '',
    );
  }
  lines.push('## References', '', ...t.learn.map((u) => `- <${u}>`), '');
  if (t.zt_refs?.length) {
    lines.push(
      '## Zero Trust Workshop cross-references',
      '',
      `Related tasks in the [Zero Trust Workshop AI pillar](https://learn.microsoft.com/en-us/security/zero-trust/workshop-zero-trust-ai-security), by ID only: ${t.zt_refs.join(', ')}.`,
      '',
    );
  }
  return lines.join('\n');
}

function pillarPage(p, labs) {
  const lines = [
    '---',
    `title: ${yamlStr(`${p.order}. ${p.title}`)}`,
    `description: ${yamlStr(p.summary.trim())}`,
    'audience: customer',
    'sidebar:',
    `  order: ${p.order}`,
    `  label: ${yamlStr(p.title)}`,
    '---',
    '',
    esc(p.summary.trim()),
    '',
    `**${p.tasks.length} tasks** in ${p.areas.length} areas. Prefix \`${p.prefix}-\`. Use them in the [board](../../board/) session for this pillar after the labs.`,
    '',
  ];
  const labNums = [...new Set(p.tasks.flatMap((t) => t.labs ?? []))].sort((a, b) => a - b);
  lines.push('## Labs for this pillar', '', ...labNums.map((n) => labLine(labs.get(n))).filter(Boolean), '');
  for (const area of p.areas) {
    lines.push(`## ${esc(area.name)}`, '');
    for (const lane of area.swimlanes) {
      const tasks = p.tasks.filter((t) => t.area === area.name && t.swimlane === lane);
      if (!tasks.length) continue;
      lines.push(`### ${esc(lane)}`, '');
      lines.push('| Task | Phase | Priority | Effort | User impact |', '|---|---|---|---|---|');
      for (const t of tasks) {
        lines.push(`| [${t.id}: ${esc(t.title)}](../../tasks/${t.id.toLowerCase()}/) | ${t.phase} | ${t.priority} | ${t.effort} | ${t.user_impact} |`);
      }
      lines.push('');
    }
  }
  const zt = [...new Set(p.tasks.flatMap((t) => t.zt_refs ?? []))].sort();
  if (zt.length) {
    lines.push(
      '## Zero Trust Workshop cross-references',
      '',
      `This pillar's tasks relate to these [Zero Trust Workshop AI pillar](https://learn.microsoft.com/en-us/security/zero-trust/workshop-zero-trust-ai-security) task IDs (reference only): ${zt.join(', ')}.`,
      '',
    );
  }
  return lines.join('\n');
}

function pillarsIndex(catalog) {
  const lines = [
    '---',
    'title: Pillars',
    'description: The nine pillars of the Agentic AI Immersion Workshop, each with labs and a task catalog.',
    'audience: customer',
    'sidebar:',
    '  order: 0',
    '  label: Overview',
    '---',
    '',
    'Each pillar has hands-on labs and a set of tasks you review on the board. Pick the pillars that matter to you; the [workshop guide](../guide/) proposes an order.',
    '',
    '| # | Pillar | Tasks | Lab folders |',
    '|---|---|---|---|',
    ...catalog.map((p) => `| ${p.order} | [${esc(p.title)}](./${p.pillar}/) | ${p.tasks.length} | ${(p.lab_folders ?? []).map((f) => `\`${f}\``).join(', ')} |`),
    '',
  ];
  return lines.join('\n');
}

function tasksIndex(catalog) {
  const lines = [
    '---',
    'title: Task catalog',
    'description: Every task in the workshop catalog, by pillar, with phase, priority, effort and user impact.',
    'audience: customer',
    '---',
    '',
    `The catalog has ${catalog.reduce((n, p) => n + p.tasks.length, 0)} tasks across ${catalog.length} pillars. It lives in \`catalog/tasks/*.yaml\` and these pages are generated from it.`,
    '',
    '**Phase:** First, Then or Next. **Priority:** P0 (immediate) to P3. **Effort** and **user impact** use the Zero Trust Workshop definitions: Low, Medium, High.',
    '',
    '## Statuses',
    '',
    'Every task starts as Not Reviewed. On the board you set one of these 13 statuses: ' + Object.values(STATUS_LABELS).join(', ') + '.',
    '',
  ];
  for (const p of catalog) {
    lines.push(`## ${esc(p.title)}`, '', '| Task | Phase | Priority | Effort | User impact |', '|---|---|---|---|---|');
    for (const t of p.tasks) {
      lines.push(`| [${t.id}: ${esc(t.title)}](./${t.id.toLowerCase()}/) | ${t.phase} | ${t.priority} | ${t.effort} | ${t.user_impact} |`);
    }
    lines.push('');
  }
  return lines.join('\n');
}

function labsIndex(catalog, labs) {
  const lines = [
    '---',
    'title: Hands-on labs',
    'description: The workshop labs by pillar, with what is built today and what is planned for the Ignite 2026 upgrade.',
    'audience: customer',
    '---',
    '',
    'The labs are Jupyter notebooks in the [GitHub repository](https://github.com/dhangerkapil/foundry-claude-workshop). Start with [Lab 00: Setup and preflight](https://github.com/dhangerkapil/foundry-claude-workshop/blob/main/00-setup/README.md), then follow the pillars you chose.',
    '',
    ':::note',
    'Labs 37 to 62 are planned for the Ignite 2026 upgrade and are marked "planned" until their notebooks are built and run live.',
    ':::',
    '',
  ];
  for (const p of catalog) {
    const nums = [...new Set(p.tasks.flatMap((t) => t.labs ?? []))].sort((a, b) => a - b);
    lines.push(`## ${p.order}. ${esc(p.title)}`, '', ...nums.map((n) => labLine(labs.get(n))).filter(Boolean), '');
  }
  return lines.join('\n');
}

export function generate() {
  const catalog = loadCatalog();
  const labs = loadLabs();
  for (const d of ['pillars', 'tasks', 'labs']) rmSync(join(docs, d), { recursive: true, force: true });
  mkdirSync(join(docs, 'pillars'), { recursive: true });
  mkdirSync(join(docs, 'tasks'), { recursive: true });
  mkdirSync(join(docs, 'labs'), { recursive: true });
  writeFileSync(join(docs, 'pillars', 'index.md'), pillarsIndex(catalog));
  for (const p of catalog) {
    writeFileSync(join(docs, 'pillars', `${p.pillar}.md`), pillarPage(p, labs));
    for (const t of p.tasks) writeFileSync(join(docs, 'tasks', `${t.id.toLowerCase()}.md`), taskPage(p, t, labs));
  }
  writeFileSync(join(docs, 'tasks', 'index.md'), tasksIndex(catalog));
  writeFileSync(join(docs, 'labs', 'index.md'), labsIndex(catalog, labs));
  const n = catalog.reduce((a, p) => a + p.tasks.length, 0);
  console.log(`generated ${catalog.length} pillar pages, ${n} task pages and the labs index`);
}

if (process.argv[1] && resolve(process.argv[1]) === fileURLToPath(import.meta.url)) {
  if (!existsSync(join(repo, 'catalog', 'tasks'))) throw new Error('catalog/tasks not found');
  generate();
}
