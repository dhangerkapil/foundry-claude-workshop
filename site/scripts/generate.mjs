// Generates the pillar pages, one page per catalog task, the labs index and one
// page per lab notebook (converted from its notebooks_src/ spec) from
// ../catalog/tasks/*.yaml and the lab folders. Output folders are gitignored and
// rebuilt on every `npm run build`, so the catalog and the notebook specs stay
// the single source of truth.
import { readFileSync, writeFileSync, mkdirSync, rmSync, readdirSync, existsSync, copyFileSync } from 'node:fs';
import { dirname, join, resolve, posix } from 'node:path';
import { fileURLToPath } from 'node:url';
import { parse } from 'yaml';
import { parseDiagramsReadme, svgSize } from '../src/lib/diagrams.mjs';

const here = dirname(fileURLToPath(import.meta.url));
const site = resolve(here, '..');
const repo = resolve(site, '..');
const docs = join(site, 'src', 'content', 'docs');
const REPOSITORY = 'https://github.com/dhangerkapil/foundry-claude-workshop';
const REPO_URL = `${REPOSITORY}/blob/main`;
const WORKSHOP = 'Claude on Microsoft Foundry Workshop';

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
      const slug = f.slice(0, -6);
      const spec = join(root, 'notebooks_src', folder, `${slug}.py`);
      labs.set(n, {
        n,
        title: title[0].toUpperCase() + title.slice(1),
        path: `${folder}/${f}`,
        folder,
        slug,
        built: true,
        spec: existsSync(spec) ? spec : null,
      });
    }
  }
  const planned = JSON.parse(readFileSync(join(site, 'src', 'data', 'planned-labs.json'), 'utf8'));
  for (const [num, lab] of Object.entries(planned.labs)) {
    const n = Number(num);
    if (!labs.has(n)) {
      const folder = planned.folders[lab.folder];
      labs.set(n, { n, title: lab.title, path: `${folder}/`, folder, built: false, ext: !!lab.ext });
    }
  }
  return labs;
}

const esc = (s) => String(s).replace(/[<>{}]/g, (c) => ({ '<': '&lt;', '>': '&gt;', '{': '&#123;', '}': '&#125;' })[c]);
const yamlStr = (s) => JSON.stringify(String(s));
const pad = (n) => String(n).padStart(2, '0');
const figure = (name) => `<div data-diagram="${name}"></div>`;

/** Prefer generated pages, then GitHub. Planned labs have no destination yet. */
function labLink(lab, label, toLabs = './') {
  if (!lab?.built) return label;
  const href = lab.spec ? `${toLabs}${lab.slug}/` : `${REPO_URL}/${lab.path}`;
  return `[${label}](${href})`;
}

function labLine(lab, toLabs = '../../labs/') {
  if (!lab) return '';
  const state = lab.built ? 'built' : lab.ext ? 'planned, extension' : 'planned';
  const link = labLink(lab, esc(lab.title), toLabs);
  return `- Lab ${pad(lab.n)}: ${link} (${state})`;
}

/** Every lab a pillar covers: the labs its tasks reference plus every lab in its declared lab folders. */
function pillarLabs(p, labs) {
  const nums = new Set(p.tasks.flatMap((t) => t.labs ?? []));
  const folders = new Set(p.lab_folders ?? []);
  for (const lab of labs.values()) if (folders.has(lab.folder)) nums.add(lab.n);
  return [...nums].sort((a, b) => a - b);
}

/** Split a notebook spec (`#%% md` / `#%% code` markers) into non-empty cells. */
export function parseSpec(text) {
  const cells = [];
  let cur = null;
  for (const line of text.replace(/\r\n/g, '\n').split('\n')) {
    const m = /^#%%\s+(md|code)\s*$/.exec(line);
    if (m) {
      cur = { type: m[1], lines: [] };
      cells.push(cur);
    } else if (cur) cur.lines.push(line);
  }
  return cells.map((c) => ({ type: c.type, text: c.lines.join('\n').trim() })).filter((c) => c.text);
}

/** Rewrite relative Markdown links in a notebook cell to the file on GitHub, resolved from the notebook's folder. */
export function rewriteLinks(md, folder) {
  const linked = md.replace(/(\]\()([^)\s]+)(\))/g, (all, open, target, close) => {
    if (/^(?:[a-z][a-z0-9+.-]*:|#|\/)/i.test(target)) return all;
    const resolved = posix.normalize(posix.join(folder, target));
    if (resolved.startsWith('..')) return all;
    return `${open}${REPO_URL}/${resolved}${close}`;
  });
  return inlineLocalSvgImages(linked, folder);
}

/** Embed repository SVG images so generated pages work under every SITE_BASE.
 * Notebook-relative img paths otherwise resolve under /labs/<slug>/, where the
 * source asset does not exist. Keep alt/size attributes and the source SVG intact.
 */
export function inlineLocalSvgImages(md, folder, root = repo) {
  return md.replace(/(<img\b[^>]*\bsrc=["'])([^"']+)(["'])/gi, (all, open, src, close) => {
    if (/^(?:[a-z][a-z0-9+.-]*:|#|\/)/i.test(src) || !src.endsWith('.svg')) return all;
    const relative = posix.normalize(posix.join(folder, src));
    if (relative.startsWith('..') || relative.includes('\\')) return all;
    const path = join(root, relative);
    if (!existsSync(path)) throw new Error(`Local SVG image not found: ${relative}`);
    const encoded = readFileSync(path).toString('base64');
    return `${open}data:image/svg+xml;base64,${encoded}${close}`;
  });
}

/** One lab page from its notebook spec: Markdown cells as prose, code cells as Python blocks. */
export function labPage(lab) {
  const cells = parseSpec(readFileSync(lab.spec, 'utf8'));
  let title = lab.title;
  const h1 = cells[0]?.type === 'md' ? /^#\s+(.+)$/.exec(cells[0].text.split('\n')[0]) : null;
  if (h1) {
    title = h1[1].replace(/^\d+\s*[-:]\s*/, '').trim();
    cells[0].text = cells[0].text.split('\n').slice(1).join('\n').trim();
  }
  const specRel = `notebooks_src/${lab.folder}/${lab.slug}.py`;
  const lines = [
    '---',
    `title: ${yamlStr(`Lab ${pad(lab.n)}: ${title}`)}`,
    `description: ${yamlStr(`Lab ${pad(lab.n)} of the ${WORKSHOP}: ${title}.`)}`,
    'audience: customer',
    'sidebar:',
    '  hidden: true',
    '---',
    '',
    ':::note[Run this lab]',
    `Open the notebook [${lab.path}](${REPO_URL}/${lab.path}) in VS Code or Jupyter after [setup and preflight](${REPO_URL}/00-setup/README.md), and run the cells in order. This page is generated from [the notebook spec](${REPO_URL}/${specRel}): it shows the steps and the code, not the outputs.`,
    ':::',
    '',
  ];
  for (const c of cells) {
    if (c.type === 'md') {
      lines.push(rewriteLinks(c.text, lab.folder), '');
    } else {
      const longest = Math.max(0, ...(c.text.match(/`+/g) ?? []).map((x) => x.length));
      const fence = '`'.repeat(Math.max(3, longest + 1));
      lines.push(`${fence}python`, c.text, fence, '');
    }
  }
  lines.push('[Back to the hands-on labs](../)', '');
  return lines.join('\n');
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
  const labNums = pillarLabs(p, labs);
  lines.push('## Labs for this pillar', '', ...labNums.map((n) => labLine(labs.get(n))).filter(Boolean), '');
  if ((p.lab_folders ?? []).includes('18-capstone')) {
    lines.push(
      '## The capstone story',
      '',
      'The capstone (lab folder 18) replays the Meridian story from the front door to the examiner. The story spine shows the acts, the anchor customers, the datasets and the pillars each act draws on.',
      '',
      figure('story-spine'),
      '',
    );
  }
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
    `description: The nine pillars of the ${WORKSHOP}, each with labs and a task catalog.`,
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
    '## Pillar map',
    '',
    'Every pillar with its proposed session, its task prefix, its existing lab folders and the new lab folder from the Ignite 2026 upgrade.',
    '',
    figure('pillar-map'),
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
  // Lab 00 is a setup guide. Only count notebooks found on disk.
  const notebooks = [...labs.values()].filter((lab) => lab.slug);
  const lines = [
    '---',
    'title: Hands-on labs',
    `description: Set up the ${WORKSHOP}, make your first Claude call and explore hands-on labs by pillar.`,
    'audience: customer',
    '---',
    '',
    `1. **${labLink(labs.get(0), 'Lab 00: Setup and preflight')}**. Sign in with Microsoft Entra ID and check your Claude deployment. Live labs require authorized Azure access. Preflight makes a model call by default.`,
    `2. **${labLink(labs.get(2), 'Lab 02: Your first Claude call')}**. Run the notebook in VS Code or Jupyter. Send a synthetic complaint to Claude and inspect the response and token usage.`,
    `3. **Optional browser practice**. Try the [payment release exercise](../challenge/) in 10 minutes with no account or installation. Follow the case in ${labLink(labs.get(57), 'Lab 57')} and ${labLink(labs.get(62), 'Lab 62')}.`,
    '',
    `${labLink(labs.get(1), 'Lab 01')} checks hosting and capacity without calling a model. Browse all ${notebooks.length} notebooks in the [GitHub repository](${REPOSITORY}) or read the steps and code by pillar below. A lab can appear under more than one pillar.`,
    '',
  ];
  // State what is on disk, never a fixed release claim: a lab is "planned"
  // only while its notebook does not exist.
  const notBuilt = [...labs.values()].filter((l) => !l.built).map((l) => pad(l.n));
  if (notBuilt.length) {
    lines.push(':::note', `Labs ${notBuilt.join(', ')} are marked "planned" because their notebooks are not in the repository yet.`, ':::', '');
  }
  const folders = [...new Set(notebooks.map((l) => l.folder))].sort();
  lines.push(
    '## The Meridian story',
    '',
    'The labs follow one synthetic bank, Meridian Financial Group, from the front door to the examiner. The story spine maps each act to its anchor customers, datasets, pillars and lab folders.',
    '',
    figure('story-spine'),
    '',
  );
  lines.push('## Lab folders', '', 'Each folder README explains what its labs cover and what you need before you start:', '', ...folders.map((f) => `- [${f}](./folders/${f}/)`), '');
  for (const p of catalog) {
    const nums = pillarLabs(p, labs);
    lines.push(`## ${p.order}. ${esc(p.title)}`, '', ...nums.map((n) => labLine(labs.get(n), './')).filter(Boolean), '');
  }
  return lines.join('\n');
}

/** Flat catalog rows for the board and report (src/data/board-catalog.json, gitignored). */
export function boardData(catalog) {
  return {
    pillars: catalog.map((p) => ({ pillar: p.pillar, title: p.title, order: p.order, areas: p.areas })),
    tasks: catalog.flatMap((p) =>
      p.tasks.map((t) => ({
        id: t.id,
        pillar: p.pillar,
        pillarTitle: p.title,
        area: t.area,
        swimlane: t.swimlane,
        title: t.title,
        phase: t.phase,
        priority: t.priority,
        effort: t.effort,
        user_impact: t.user_impact,
        risk_tier: t.risk_tier,
        status: t.status,
        prerequisites: t.prerequisites ?? [],
        zt_refs: t.zt_refs ?? [],
        checks: t.checks ?? [],
        url: `tasks/${t.id.toLowerCase()}/`,
      })),
    ),
  };
}

/** Lab folders whose page embeds a diagram at the end of its Scenario section (or of the intro when it has none). */
const FOLDER_DIAGRAMS = { '18-capstone': 'story-spine' };

/** Inserts the figure placeholder before the heading that follows "## Scenario" (or before the first "## "). */
export function withFolderDiagram(folder, md) {
  const name = FOLDER_DIAGRAMS[folder];
  if (!name) return md;
  const scenario = /^## Scenario[ \t]*$/m.exec(md);
  const from = scenario ? scenario.index + scenario[0].length : 0;
  const next = /^## /m.exec(md.slice(from));
  if (!next) return `${md}\n\n${figure(name)}`;
  const at = from + next.index;
  return `${md.slice(0, at)}${figure(name)}\n\n${md.slice(at)}`;
}

/** A page from a lab folder README (links rewritten to GitHub). */
export function folderPage(folder, text) {
  const body = text.replace(/\r\n/g, '\n');
  const h1 = /^#\s+(.+)$/m.exec(body);
  const title = h1 ? h1[1].trim() : folder;
  const rest = withFolderDiagram(folder, h1 ? body.replace(h1[0], '').trim() : body.trim());
  return [
    '---',
    `title: ${yamlStr(title)}`,
    `description: ${yamlStr(`The ${folder} lab folder of the ${WORKSHOP}.`)}`,
    'audience: customer',
    'sidebar:',
    '  hidden: true',
    '---',
    '',
    ':::note[Source]',
    `Generated from [${folder}/README.md](${REPO_URL}/${folder}/README.md).`,
    ':::',
    '',
    rewriteLinks(rest, folder),
    '',
    '[Back to the hands-on labs](../../)',
    '',
  ].join('\n');
}

/** A facilitator run-sheet page (facilitator edition only: it lives under facilitator/). */
export function runSheetPage(name, text) {
  const body = text.replace(/\r\n/g, '\n');
  const h1 = /^#\s+(.+)$/m.exec(body);
  const title = h1 ? h1[1].trim() : name;
  const rest = h1 ? body.replace(h1[0], '').trim() : body.trim();
  return [
    '---',
    `title: ${yamlStr(title)}`,
    `description: ${yamlStr(`Facilitator run sheet: ${title}.`)}`,
    'audience: facilitator',
    '---',
    '',
    rewriteLinks(rest, 'docs/facilitator/run-sheets'),
    '',
  ].join('\n');
}

/** README links that point at site sources become site routes (relative to /diagrams/); the rest go to GitHub. */
const DIAGRAM_LINKS = {
  '../../catalog/tasks/': '../tasks/',
  '../../site/src/content/docs/whats-new.md': '../whats-new/',
  '../../site/src/content/docs/guide/index.mdx': '../guide/',
  '../../site/src/content/docs/guide/delivery-guide.md': '../guide/delivery-guide/',
  '../../site/src/data/planned-labs.json': '../labs/',
};

/** The /diagrams/ page from docs/diagrams/README.md: every diagram as a figure, with its prose equivalent. */
export function diagramsPage(text) {
  const body = text.replace(/\r\n/g, '\n');
  const h1 = /^#\s+(.+)$/m.exec(body);
  const rest = (h1 ? body.replace(h1[0], '') : body)
    .trim()
    .replace(/^!\[[^\]]*\]\(([a-z0-9-]+)\.svg\)[ \t]*$/gm, (_, name) => figure(name))
    .replace(/(\]\()([^)\s]+)(\))/g, (all, open, target, close) => {
      // Diagram files sit next to this page in the build (public/diagrams/); site sources map to their routes.
      if (/^[a-z0-9-]+\.(svg|png|drawio)$/.test(target)) return all;
      if (DIAGRAM_LINKS[target]) return `${open}${DIAGRAM_LINKS[target]}${close}`;
      return rewriteLinks(all, 'docs/diagrams');
    });
  return [
    '---',
    'title: Workshop diagrams',
    `description: The reference architecture, engagement model, story spine and pillar map of the ${WORKSHOP}, each with a text version.`,
    'audience: customer',
    '---',
    '',
    ':::note[Source]',
    // No GitHub link here: the diagrams reach main only when the upgrade branch merges.
    'Generated from `docs/diagrams/README.md` in the repository. Select a diagram to open it full size.',
    ':::',
    '',
    rest,
    '',
  ].join('\n');
}

/**
 * Copies the diagram exports (SVG, PNG, draw.io) into public/diagrams/ and writes
 * src/data/diagrams.json (alt text, captions and sizes) from the diagrams README.
 */
export function copyDiagrams(root = repo, out = site) {
  const src = join(root, 'docs', 'diagrams');
  const dest = join(out, 'public', 'diagrams');
  rmSync(dest, { recursive: true, force: true });
  mkdirSync(dest, { recursive: true });
  const files = readdirSync(src).filter((f) => /\.(svg|png|drawio)$/.test(f));
  for (const f of files) copyFileSync(join(src, f), join(dest, f));
  const readme = readFileSync(join(src, 'README.md'), 'utf8');
  const diagrams = parseDiagramsReadme(readme).map((d) => {
    for (const ext of ['svg', 'drawio']) {
      if (!files.includes(`${d.name}.${ext}`)) throw new Error(`docs/diagrams/${d.name}.${ext} is missing`);
    }
    return { ...d, ...svgSize(readFileSync(join(src, `${d.name}.svg`), 'utf8')) };
  });
  writeFileSync(join(out, 'src', 'data', 'diagrams.json'), JSON.stringify(diagrams, null, 2));
  return { diagrams, files: files.length, readme };
}

export function generate() {
  const catalog = loadCatalog();
  const labs = loadLabs();
  for (const d of ['pillars', 'tasks', 'labs', 'diagrams', join('facilitator', 'run-sheets')]) rmSync(join(docs, d), { recursive: true, force: true });
  mkdirSync(join(site, 'src', 'data'), { recursive: true });
  // Keep the published GitHub source path stable and give the Pages download the workshop name.
  const downloads = join(site, 'public', 'downloads');
  mkdirSync(downloads, { recursive: true });
  copyFileSync(join(repo, 'docs', 'deck', 'agentic-ai-immersion-workshop.pptx'), join(downloads, 'claude-on-microsoft-foundry-workshop.pptx'));
  const diagrams = copyDiagrams();
  mkdirSync(join(docs, 'diagrams'), { recursive: true });
  writeFileSync(join(docs, 'diagrams', 'index.md'), diagramsPage(diagrams.readme));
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
  let labPages = 0;
  for (const lab of labs.values()) {
    if (!lab.spec) continue;
    writeFileSync(join(docs, 'labs', `${lab.slug}.md`), labPage(lab));
    labPages += 1;
  }
  let folderPages = 0;
  mkdirSync(join(docs, 'labs', 'folders'), { recursive: true });
  for (const folder of readdirSync(repo).filter((d) => /^\d\d-/.test(d)).sort()) {
    const readme = join(repo, folder, 'README.md');
    if (!existsSync(readme)) continue;
    writeFileSync(join(docs, 'labs', 'folders', `${folder}.md`), folderPage(folder, readFileSync(readme, 'utf8')));
    folderPages += 1;
  }
  let runSheets = 0;
  const sheets = join(repo, 'docs', 'facilitator', 'run-sheets');
  if (existsSync(sheets)) {
    mkdirSync(join(docs, 'facilitator', 'run-sheets'), { recursive: true });
    for (const f of readdirSync(sheets).filter((x) => x.endsWith('.md') && x !== 'README.md').sort()) {
      writeFileSync(join(docs, 'facilitator', 'run-sheets', f), runSheetPage(f.slice(0, -3), readFileSync(join(sheets, f), 'utf8')));
      runSheets += 1;
    }
  }
  mkdirSync(join(site, 'src', 'data'), { recursive: true });
  writeFileSync(join(site, 'src', 'data', 'board-catalog.json'), JSON.stringify(boardData(catalog)));
  const n = catalog.reduce((a, p) => a + p.tasks.length, 0);
  console.log(
    `generated ${catalog.length} pillar pages, ${n} task pages, the labs index, ${labPages} lab pages, ${folderPages} lab folder pages, ${runSheets} run sheets, the board data and the diagrams page (${diagrams.diagrams.length} diagrams, ${diagrams.files} files copied)`,
  );
}

if (process.argv[1] && resolve(process.argv[1]) === fileURLToPath(import.meta.url)) {
  if (!existsSync(join(repo, 'catalog', 'tasks'))) throw new Error('catalog/tasks not found');
  generate();
}
