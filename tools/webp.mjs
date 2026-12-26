// The page's own WebP copies of artwork that is kept as PNG:
//
//   npm run images
//
//   tools/laptop/stickers/*.png   -> concept/stickers/*.webp, at the size the lid shows them
//   tools/substrat/substrat.png   -> concept/rack/substrat.webp, chimera's console
//   concept/rack/*.png (forma's)  -> *.webp beside them, and stack.gltf pointed at those
//
// forma's `npm run vendor` puts its PNGs and its own stack.gltf back into concept/rack, so
// run this after it. The PNGs there are removed once their WebP is written: forma has them.
// Chromium (playwright, a dev dependency) does the encoding, so nothing else is needed.
import { createHash } from 'node:crypto';
import { existsSync, mkdirSync, readFileSync, readdirSync, unlinkSync, writeFileSync } from 'node:fs';
import { dirname, join } from 'node:path';
import { fileURLToPath } from 'node:url';
import { chromium } from 'playwright';

const root = join(dirname(fileURLToPath(import.meta.url)), '..');
const STICKERS = join(root, 'tools/laptop/stickers');
const RACK = join(root, 'concept/rack');
const LID_MAX = 480;   // the widest sticker is some 190 px on the page, so this is sharp at 2x

const browser = await chromium.launch();
const page = await browser.newPage();
async function convert(from, to, { max = Infinity, quality = 0.88 } = {}) {
  const src = `data:image/png;base64,${readFileSync(from).toString('base64')}`;
  const out = await page.evaluate(async ({ src, max, quality }) => {
    const img = new Image();
    img.src = src;
    await img.decode();
    const k = Math.min(1, max / Math.max(img.naturalWidth, img.naturalHeight));
    const c = document.createElement('canvas');
    c.width = Math.round(img.naturalWidth * k);
    c.height = Math.round(img.naturalHeight * k);
    const g = c.getContext('2d');
    g.imageSmoothingQuality = 'high';
    g.drawImage(img, 0, 0, c.width, c.height);
    return c.toDataURL('image/webp', quality);
  }, { src, max, quality });
  if (!out.startsWith('data:image/webp')) throw new Error(`no WebP for ${from}`);
  writeFileSync(to, Buffer.from(out.split(',')[1], 'base64'));
}

try {
  mkdirSync(join(root, 'concept/stickers'), { recursive: true });
  for (const f of readdirSync(STICKERS).filter((f) => f.endsWith('.png'))) {
    await convert(join(STICKERS, f), join(root, 'concept/stickers', f.replace('.png', '.webp')), { max: LID_MAX });
  }

  await convert(join(root, 'tools/substrat/substrat.png'), join(RACK, 'substrat.webp'), { quality: 0.92 });

  // catglow.png is a gradient of 8 px by 256: under 1 KB, and lossy would band it
  const pngs = readdirSync(RACK).filter((f) => f.endsWith('.png') && f !== 'catglow.png');
  for (const f of pngs) await convert(join(RACK, f), join(RACK, f.replace('.png', '.webp')), { quality: 0.92 });
  const path = join(RACK, 'stack.gltf');
  const text = readFileSync(path, 'utf8');
  const gltf = JSON.parse(text);
  let moved = 0;
  for (const image of gltf.images ?? []) {
    const name = image.uri.split('?')[0].replace('.png', '.webp');
    if (name === image.uri.split('?')[0] || !existsSync(join(RACK, name))) continue;
    image.uri = `${name}?v=${createHash('sha1').update(readFileSync(join(RACK, name))).digest('hex').slice(0, 10)}`;
    image.mimeType = 'image/webp';
    moved += 1;
  }
  if (moved) writeFileSync(path, JSON.stringify(gltf));
  for (const f of pngs) unlinkSync(join(RACK, f));
  console.log(`${pngs.length} rack images, ${moved} of them in stack.gltf; now run: npm run stamp`);
} finally {
  await browser.close();
}
