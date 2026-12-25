// Post-build checks on dist/ (run `npm run build` first): every internal link
// resolves, the customer edition contains no facilitator page, and the
// audience frontmatter matches the folder rule used by src/content.config.ts.
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync, readdirSync, existsSync, statSync } from 'node:fs';
import { join, resolve, dirname, relative, sep } from 'node:path';
import { fileURLToPath } from 'node:url';
import { loadCatalog, loadLabs, parseSpec, rewriteLinks } from '../../scripts/generate.mjs';

const site = resolve(dirname(fileURLToPath(import.meta.url)), '..', '..');
const dist = join(site, 'dist');
const docs = join(site, 'src', 'content', 'docs');
const BASE = '/foundry-claude-workshop/';

function walk(dir, out = []) {
  for (const f of readdirSync(dir)) {
    const p = join(dir, f);
    if (statSync(p).isDirectory()) walk(p, out);
    else out.push(p);
  }
  return out;
}

test('customer build exists', () => {
  assert.ok(existsSync(join(dist, 'index.html')), 'run `npm run build` before `npm test`');
});

test('published pages use the workshop name once in the title and in social metadata', () => {
  const name = 'Claude on Microsoft Foundry Workshop';
  for (const file of walk(dist).filter((f) => f.endsWith('.html'))) {
    const html = readFileSync(file, 'utf8');
    const title = /<title>([^<]*)<\/title>/.exec(html)?.[1];
    assert.equal(title?.split(name).length, 2, `${file}: ${title}`);
    assert.ok(html.includes(`property="og:site_name" content="${name}"`), file);
    assert.doesNotMatch(html, /Agentic AI Immersion/i, file);
  }
});

test('every internal link in the customer build resolves', () => {
  const broken = [];
  for (const file of walk(dist).filter((f) => f.endsWith('.html'))) {
    const html = readFileSync(file, 'utf8');
    for (const m of html.matchAll(/\shref="([^"#?]*)(?:[#?][^"]*)?"/g)) {
      let href = m[1];
      if (!href || /^(https?:|mailto:|data:|\/\/)/.test(href)) continue;
      let target;
      if (href.startsWith('/')) {
        if (!href.startsWith(BASE)) {
          broken.push(`${relative(dist, file)} -> ${href} (outside base)`);
          continue;
        }
        target = join(dist, href.slice(BASE.length));
      } else {
        target = resolve(dirname(file), href);
      }
      const ok = existsSync(target) && (statSync(target).isFile() || existsSync(join(target, 'index.html')));
      if (!ok) broken.push(`${relative(dist, file)} -> ${href}`);
    }
  }
  assert.deepEqual(broken, [], `broken links:\n${broken.join('\n')}`);
});

test('customer build contains no facilitator pages', () => {
  assert.equal(existsSync(join(dist, 'facilitator')), false);
  for (const file of walk(dist).filter((f) => f.endsWith('.html'))) {
    assert.doesNotMatch(readFileSync(file, 'utf8'), /This page is in the facilitator edition only/, file);
  }
});

test('audience frontmatter matches the facilitator/ folder rule', () => {
  for (const file of walk(docs).filter((f) => /\.mdx?$/.test(f))) {
    const fm = readFileSync(file, 'utf8').split('---')[1] ?? '';
    const audience = /^audience:\s*(\S+)/m.exec(fm)?.[1];
    assert.ok(audience === 'customer' || audience === 'facilitator', `${file}: audience missing`);
    const inFacilitator = relative(docs, file).split(sep)[0] === 'facilitator';
    assert.equal(audience === 'facilitator', inFacilitator, `${file}: audience ${audience} in wrong folder`);
  }
});

test('one generated page per catalog task and per pillar', () => {
  const catalog = loadCatalog();
  assert.equal(catalog.length, 9);
  for (const p of catalog) {
    assert.ok(existsSync(join(dist, 'pillars', p.pillar, 'index.html')), p.pillar);
    for (const t of p.tasks) assert.ok(existsSync(join(dist, 'tasks', t.id.toLowerCase(), 'index.html')), t.id);
  }
});

test('no third-party scripts in the customer build', () => {
  for (const file of walk(dist).filter((f) => f.endsWith('.html'))) {
    for (const m of readFileSync(file, 'utf8').matchAll(/<script[^>]*\ssrc="([^"]+)"/g)) {
      assert.ok(!/^(https?:)?\/\//.test(m[1]), `${file} loads ${m[1]}`);
    }
  }
});

test('one generated lab page per notebook spec, with its code cells', () => {
  const labs = [...loadLabs().values()].filter((l) => l.spec);
  assert.ok(labs.length >= 62, `expected at least 62 built notebooks, found ${labs.length}`);
  const index = readFileSync(join(dist, 'labs', 'index.html'), 'utf8');
  assert.ok(index.includes(`${labs.length} notebooks`), 'the lab count should exclude setup and planned labs');
  for (const lab of labs) {
    const page = join(dist, 'labs', lab.slug, 'index.html');
    assert.ok(existsSync(page), `${lab.slug}: no lab page`);
    const codeCells = parseSpec(readFileSync(lab.spec, 'utf8')).filter((c) => c.type === 'code').length;
    const blocks = (readFileSync(page, 'utf8').match(/<pre[\s>]/g) ?? []).length;
    assert.ok(blocks >= codeCells, `${lab.slug}: ${blocks} code blocks for ${codeCells} code cells`);
  }
});

test('notebook spec parsing and link rewriting', () => {
  assert.deepEqual(parseSpec('#%% md\n# T\n\ntext\n#%% code\nprint(1)\n#%% md\n\n'), [
    { type: 'md', text: '# T\n\ntext' },
    { type: 'code', text: 'print(1)' },
  ]);
  assert.match(rewriteLinks('[d](../docs/x.md)', '01-messages-api'), /\(https:\/\/github\.com\/.+\/blob\/main\/docs\/x\.md\)/);
  assert.equal(rewriteLinks('[a](https://x.y/) [b](#h)', '01-messages-api'), '[a](https://x.y/) [b](#h)');
});

test("every pillar lists every lab in its declared lab folders", () => {
  const labs = [...loadLabs().values()];
  for (const p of loadCatalog()) {
    const html = readFileSync(join(dist, 'pillars', p.pillar, 'index.html'), 'utf8');
    for (const lab of labs.filter((l) => (p.lab_folders ?? []).includes(l.folder))) {
      assert.match(html, new RegExp(`Lab ${String(lab.n).padStart(2, '0')}:`), `${p.pillar} misses lab ${lab.n}`);
    }
  }
});

test("What's new marks exactly the labs that are not built as planned", () => {
  const labs = loadLabs();
  const md = readFileSync(join(docs, 'whats-new.md'), 'utf8');
  const wrong = [];
  for (const line of md.split('\n')) {
    const cells = line.split('|');
    if (cells.length !== 6 || !/\d/.test(cells[4])) continue;
    for (const item of cells[4].split(',')) {
      const m = /^\s*(\d+)(?:\s+to\s+(\d+))?\s*(\*\(planned\)\*)?\s*$/.exec(item);
      if (!m) continue;
      for (let n = Number(m[1]); n <= Number(m[2] ?? m[1]); n++) {
        const lab = labs.get(n);
        if (!lab) wrong.push(`${line}: lab ${n} unknown`);
        else if (lab.built === Boolean(m[3])) wrong.push(`${line}: lab ${n} is ${lab.built ? 'built' : 'planned'}`);
      }
    }
  }
  assert.deepEqual(wrong, []);
});
