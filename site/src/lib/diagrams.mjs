// Workshop diagrams (docs/diagrams/, made in T25) on the site. scripts/generate.mjs
// copies the exports into public/diagrams/ and writes src/data/diagrams.json from
// docs/diagrams/README.md, so the alt text and captions have one source. Pages embed
// a diagram with `<div data-diagram="NAME"></div>`; MarkdownContent.astro expands
// the placeholder into a figure with expandDiagrams().

/** GitHub-style heading slug, as Starlight and GitHub both produce for "## 1. Reference architecture". */
export const slug = (s) =>
  s
    .trim()
    .toLowerCase()
    .replace(/[^\p{L}\p{N}\s-]/gu, '')
    .replace(/\s/g, '-');

const attr = (s) => String(s).replace(/[&<>"]/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' })[c]);

/** Strip Markdown emphasis and code marks for plain-text captions. */
const plain = (s) => s.replace(/\*\*|`/g, '').trim();

/**
 * One entry per `## N. Title` section of the diagrams README that embeds an SVG:
 * { name, title, anchor, alt, caption }. The alt text is the section's
 * "**Alt text:**" paragraph; the caption is the first sentence of "What it shows".
 */
export function parseDiagramsReadme(text) {
  const out = [];
  const sections = text.replace(/\r\n/g, '\n').split(/^## /m).slice(1);
  for (const sec of sections) {
    const heading = sec.split('\n')[0].trim();
    if (!/^\d+\.\s/.test(heading)) continue;
    const img = /!\[[^\]]*\]\(([a-z0-9-]+)\.svg\)/.exec(sec);
    const alt = /^\*\*Alt text:\*\*\s*(.+)$/m.exec(sec);
    if (!img || !alt) throw new Error(`docs/diagrams/README.md: section "${heading}" needs an SVG image and an "**Alt text:**" line`);
    const shows = /^\*\*What it shows\.\*\*\s*(.+)$/m.exec(sec);
    const first = shows ? plain(shows[1]).match(/^.+?[.!?](?=\s|$)/)?.[0] ?? plain(shows[1]) : '';
    out.push({
      name: img[1],
      title: heading.replace(/^\d+\.\s*/, ''),
      anchor: slug(heading),
      alt: plain(alt[1]),
      caption: first,
    });
  }
  return out;
}

/** Width and height from an SVG's root element (viewBox first), so the page reserves the space. */
export function svgSize(svg) {
  const root = /<svg\b[^>]*>/.exec(svg)?.[0] ?? '';
  const vb = /viewBox="\s*[-\d.]+[\s,]+[-\d.]+[\s,]+([\d.]+)[\s,]+([\d.]+)\s*"/.exec(root);
  if (vb) return { width: Math.round(Number(vb[1])), height: Math.round(Number(vb[2])) };
  const w = /\swidth="([\d.]+)/.exec(root);
  const h = /\sheight="([\d.]+)/.exec(root);
  return w && h ? { width: Math.round(Number(w[1])), height: Math.round(Number(h[1])) } : null;
}

/** The figure for one diagram. `base` is the site base URL with a trailing slash. */
export function figureHtml(d, base) {
  const dir = `${base}diagrams/`;
  const svg = `${dir}${d.name}.svg`;
  const size = d.width && d.height ? ` width="${d.width}" height="${d.height}"` : '';
  return [
    `<figure class="ws-diagram" id="figure-${d.name}">`,
    `<a class="ws-diagram-img" href="${svg}"><img src="${svg}" alt="${attr(d.alt)}"${size} loading="lazy" decoding="async" /></a>`,
    `<figcaption><strong>${attr(d.title)}.</strong> ${attr(d.caption)}`,
    `<span class="ws-diagram-links"><a href="${svg}">Open full size<span class="sr-only">: ${attr(d.title)}</span></a>`,
    `<a href="${dir}#${d.anchor}">Text version<span class="sr-only"> of the ${attr(d.title.toLowerCase())} diagram</span></a>`,
    `<a href="${dir}${d.name}.drawio" download>Editable draw.io source<span class="sr-only">: ${attr(d.title)}</span></a></span>`,
    `</figcaption>`,
    `</figure>`,
  ].join('');
}

const PLACEHOLDER = /<div\s+data-diagram="([a-z0-9-]+)"\s*>\s*<\/div>/g;

/** Replace every diagram placeholder in rendered HTML. An unknown name fails the build. */
export function expandDiagrams(html, diagrams, base) {
  const byName = new Map(diagrams.map((d) => [d.name, d]));
  return html.replace(PLACEHOLDER, (_, name) => {
    const d = byName.get(name);
    if (!d) throw new Error(`unknown diagram "${name}": expected one of ${[...byName.keys()].join(', ')}`);
    return figureHtml(d, base);
  });
}
