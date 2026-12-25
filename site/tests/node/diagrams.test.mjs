// The workshop diagrams (T30): the build copies docs/diagrams/ unchanged, every
// embedded diagram resolves and carries the README's alt text, a caption and links
// to the full-size SVG, the draw.io source and the text version. Run after `npm run build`.
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync, readdirSync, existsSync, statSync } from 'node:fs';
import { join, resolve, dirname, relative } from 'node:path';
import { fileURLToPath } from 'node:url';
import { parseDiagramsReadme, expandDiagrams, figureHtml, svgSize, slug } from '../../src/lib/diagrams.mjs';
import { withFolderDiagram } from '../../scripts/generate.mjs';

const site = resolve(dirname(fileURLToPath(import.meta.url)), '..', '..');
const repo = resolve(site, '..');
const dist = join(site, 'dist');
const src = join(repo, 'docs', 'diagrams');
const BASE = '/foundry-claude-workshop/';
const readme = readFileSync(join(src, 'README.md'), 'utf8');
const diagrams = parseDiagramsReadme(readme);

// The architecture lives on the diagrams page, outside the introductory hub.
const PLACEMENTS = {
  'guide/index.html': ['engagement-model'],
  'guide/delivery-guide/index.html': ['engagement-model'],
  'pillars/index.html': ['pillar-map'],
  'pillars/operate-cost/index.html': ['story-spine'],
  'labs/index.html': ['story-spine'],
  'labs/folders/18-capstone/index.html': ['story-spine'],
  'diagrams/index.html': ['reference-architecture', 'engagement-model', 'story-spine', 'pillar-map'],
};

function walk(dir, out = []) {
  for (const f of readdirSync(dir)) {
    const p = join(dir, f);
    if (statSync(p).isDirectory()) walk(p, out);
    else out.push(p);
  }
  return out;
}

const decode = (s) => s.replace(/&quot;/g, '"').replace(/&lt;/g, '<').replace(/&gt;/g, '>').replace(/&amp;/g, '&');

function target(file, href) {
  const path = href.split('#')[0];
  return path.startsWith('/') ? join(dist, path.slice(BASE.length)) : resolve(dirname(file), path);
}

const exists = (t) => existsSync(t) && (statSync(t).isFile() || existsSync(join(t, 'index.html')));

test('the README describes the four diagrams, each with alt text and a caption', () => {
  assert.deepEqual(diagrams.map((d) => d.name).sort(), ['engagement-model', 'pillar-map', 'reference-architecture', 'story-spine']);
  for (const d of diagrams) {
    assert.ok(d.alt.length > 80, `${d.name}: alt text too short`);
    assert.ok(d.caption.endsWith('.'), `${d.name}: caption "${d.caption}"`);
    assert.match(d.anchor, /^\d-[a-z-]+$/);
  }
  assert.equal(slug('1. Reference architecture'), '1-reference-architecture');
});

test('the build copies every diagram export from docs/diagrams unchanged', () => {
  const files = readdirSync(src).filter((f) => /\.(svg|png|drawio)$/.test(f));
  assert.ok(files.length >= 12, `${files.length} exports`);
  for (const f of files) {
    const built = join(dist, 'diagrams', f);
    assert.ok(existsSync(built), `dist/diagrams/${f} missing`);
    assert.ok(readFileSync(built).equals(readFileSync(join(src, f))), `dist/diagrams/${f} differs from docs/diagrams/${f}`);
  }
});

test('every embedded diagram resolves and carries alt text, a caption and its links', () => {
  const byName = new Map(diagrams.map((d) => [d.name, d]));
  const seen = {};
  const problems = [];
  for (const file of walk(dist).filter((f) => f.endsWith('.html'))) {
    const html = readFileSync(file, 'utf8');
    const page = relative(dist, file).replace(/\\/g, '/');
    if (html.includes('data-diagram=')) problems.push(`${page}: unexpanded diagram placeholder`);
    for (const m of html.matchAll(/<figure class="ws-diagram" id="figure-([a-z0-9-]+)">([\s\S]*?)<\/figure>/g)) {
      const [, name, body] = m;
      const d = byName.get(name);
      (seen[page] ??= []).push(name);
      const img = /<img src="([^"]+)" alt="([^"]*)"/.exec(body);
      if (!img) {
        problems.push(`${page}: ${name} has no image`);
        continue;
      }
      if (!img[2].trim()) problems.push(`${page}: ${name} has empty alt text`);
      if (decode(img[2]) !== d.alt) problems.push(`${page}: ${name} alt text differs from docs/diagrams/README.md`);
      if (!exists(target(file, img[1]))) problems.push(`${page}: ${name} image ${img[1]} does not resolve`);
      if (!/<figcaption>[\s\S]*\S[\s\S]*<\/figcaption>/.test(body)) problems.push(`${page}: ${name} has no caption`);
      const links = [...body.matchAll(/<a [^>]*href="([^"]+)"/g)].map((x) => x[1]);
      for (const [what, re] of [
        ['full-size SVG link', new RegExp(`/diagrams/${name}\\.svg$`)],
        ['draw.io source link', new RegExp(`/diagrams/${name}\\.drawio$`)],
        ['text version link', new RegExp(`/diagrams/#${d.anchor}$`)],
      ]) {
        const href = links.find((l) => re.test(l));
        if (!href) problems.push(`${page}: ${name} has no ${what}`);
        else if (!exists(target(file, href))) problems.push(`${page}: ${name} ${what} ${href} does not resolve`);
      }
    }
  }
  assert.deepEqual(problems, []);
  assert.deepEqual(seen['index.html'] ?? [], [], 'the hub should link out to diagrams');
  for (const [page, names] of Object.entries(PLACEMENTS)) {
    for (const n of names) assert.ok(seen[page]?.includes(n), `${page} should embed ${n} (found ${seen[page] ?? 'none'})`);
  }
});

test('the text version anchors exist on the diagrams page', () => {
  const html = readFileSync(join(dist, 'diagrams', 'index.html'), 'utf8');
  for (const d of diagrams) assert.match(html, new RegExp(`id="${d.anchor}"`), d.anchor);
});

test('the diagrams page renders its Markdown after each figure (F59)', () => {
  const html = readFileSync(join(dist, 'diagrams', 'index.html'), 'utf8');
  assert.doesNotMatch(html, /\*\*Prose equivalent\.\*\*/);
  assert.equal((html.match(/<strong>Prose equivalent\.<\/strong>/g) ?? []).length, diagrams.length);
});

test('the capstone folder page embeds the story spine at the end of its Scenario section (F58)', () => {
  const md = withFolderDiagram('18-capstone', 'Intro.\n\n## Scenario\n\nStory.\n\n## Prerequisites\n\nX.');
  assert.match(md, /## Scenario\n\nStory\.\n\n<div data-diagram="story-spine"><\/div>\n\n## Prerequisites/);
  assert.equal(withFolderDiagram('03-structured-outputs', 'A\n\n## B'), 'A\n\n## B');
});

test('figure markup: sizes, escaping and unknown names', () => {
  assert.deepEqual(svgSize('<svg width="10px" height="5px" viewBox="0 0 1621 964">'), { width: 1621, height: 964 });
  const d = { name: 'x', title: 'X "y"', anchor: '1-x', alt: 'A <b> & "c"', caption: 'C.', width: 2, height: 1 };
  const html = figureHtml(d, '/b/');
  assert.match(html, /alt="A &lt;b&gt; &amp; &quot;c&quot;"/);
  assert.match(html, /width="2" height="1"/);
  assert.equal(expandDiagrams('<p>a</p><div data-diagram="x"></div>', [d], '/b/'), `<p>a</p>${html}`);
  assert.throws(() => expandDiagrams('<div data-diagram="nope"></div>', [d], '/b/'), /unknown diagram "nope"/);
});
