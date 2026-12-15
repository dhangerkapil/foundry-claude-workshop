import assert from 'node:assert/strict';
import { mkdirSync, mkdtempSync, rmSync, writeFileSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import test from 'node:test';
import { inlineLocalSvgImages } from '../../scripts/generate.mjs';

test('notebook SVG image survives generation without a broken lab-relative URL', (t) => {
  const root = mkdtempSync(join(tmpdir(), 'fsiws-lab-images-'));
  t.after(() => rmSync(root, { recursive: true, force: true }));
  mkdirSync(join(root, 'x'));
  const expected = Buffer.from('<svg xmlns="http://www.w3.org/2000/svg"><title>Evidence flow</title></svg>');
  writeFileSync(join(root, 'x', 'flow.svg'), expected);
  const input = '<img src="flow.svg" alt="Evidence flow" width="1600">';
  const output = inlineLocalSvgImages(input, 'x', root);
  const encoded = /src="data:image\/svg\+xml;base64,([^"]+)"/.exec(output)?.[1];
  assert.ok(encoded, 'generated image must embed the local asset');
  assert.deepEqual(Buffer.from(encoded, 'base64'), expected);
  assert.match(output, /alt="Evidence flow" width="1600"/);
});

test('image conversion fails when a referenced local SVG is missing', (t) => {
  const root = mkdtempSync(join(tmpdir(), 'fsiws-lab-images-'));
  t.after(() => rmSync(root, { recursive: true, force: true }));
  assert.throws(
    () => inlineLocalSvgImages('<img src="missing.svg" alt="Missing">', 'x', root),
    /Local SVG image not found: x\/missing\.svg/,
  );
});

test('image conversion leaves remote, non-SVG and out-of-repository paths untouched', () => {
  for (const src of ['https://example.invalid/diagram.svg', 'photo.png', '../../../outside.svg']) {
    const input = `<img src="${src}" alt="Example">`;
    assert.equal(inlineLocalSvgImages(input, '12-knowledge-and-iq'), input);
  }
});
