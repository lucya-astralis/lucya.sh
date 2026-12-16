// Shoots the page at the viewports and pixel ratios of real devices, in WebKit
// (iOS Safari's engine), and lists what pokes out past the screen's edges.
//
//   node tools/devices.mjs [base url] [device name filter]
//
// Needs the dev tooling: npm ci && npx playwright install webkit.
// Shots go to tools/devices/<device>/<section>.png (not committed).
//
// Viewports are CSS pixels of Safari's layout viewport. iPad mini (A17 Pro):
// 744 x 1133 at 2x. iPhone Duo: Apple publishes only panel pixels (outer 1398 x 2034,
// inner 1878 x 2670); Safari reports about 382 wide folded, 669 x 951 open, at 3x.
// The heights leave room for Safari's bars.
import { webkit } from 'playwright';
import { mkdir, readFile } from 'node:fs/promises';
import { fileURLToPath } from 'node:url';

const IOS_PHONE = 'Mozilla/5.0 (iPhone; CPU iPhone OS 26_2 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/26.2 Mobile/15E148 Safari/604.1';
const IOS_PAD = 'Mozilla/5.0 (iPad; CPU OS 26_2 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/26.2 Mobile/15E148 Safari/604.1';

export const DEVICES = [
  { name: 'ipad-mini-portrait', width: 744, height: 1060, dpr: 2, ua: IOS_PAD },
  { name: 'ipad-mini-landscape', width: 1133, height: 672, dpr: 2, ua: IOS_PAD },
  { name: 'ipad-mini-splitview', width: 320, height: 1060, dpr: 2, ua: IOS_PAD },
  { name: 'iphone-duo-folded', width: 382, height: 600, dpr: 3, ua: IOS_PHONE },
  { name: 'iphone-duo-folded-wide', width: 466, height: 600, dpr: 3, ua: IOS_PHONE },
  { name: 'iphone-duo-folded-landscape', width: 594, height: 340, dpr: 3, ua: IOS_PHONE },
  { name: 'iphone-duo-open', width: 669, height: 870, dpr: 3, ua: IOS_PHONE },
  { name: 'iphone-duo-open-landscape', width: 951, height: 590, dpr: 3, ua: IOS_PHONE },
];


const base = process.argv[2] || 'http://127.0.0.1:8069/';
const only = process.argv[3] || '';
// css: 1 image pixel per CSS pixel, for an overview; device: the device's own pixels
const shots = process.env.SHOTS || 'css';
const sheets = [];
const out = fileURLToPath(new URL('./devices/', import.meta.url));

const browser = await webkit.launch();
for (const d of DEVICES.filter((d) => d.name.includes(only))) {
  const ctx = await browser.newContext({
    viewport: { width: d.width, height: d.height },
    deviceScaleFactor: d.dpr,
    isMobile: true,
    hasTouch: true,
    userAgent: d.ua,
  });
  const page = await ctx.newPage();
  await page.goto(new URL('?intro=off', base).href, { waitUntil: 'load' });
  await page.waitForTimeout(2500);
  await mkdir(out + d.name, { recursive: true });

  // scroll through once so everything loaded lazily is there
  const total = await page.evaluate(() => document.documentElement.scrollHeight);
  for (let y = 0; y < total; y += d.height) {
    await page.evaluate((y) => scrollTo(0, y), y);
    await page.waitForTimeout(250);
  }
  await page.waitForTimeout(1500);

  const report = await page.evaluate(() => {
    const vw = document.documentElement.clientWidth;
    const bad = [];
    for (const el of document.querySelectorAll('body *')) {
      const cs = getComputedStyle(el);
      if (cs.display === 'none' || cs.visibility === 'hidden' || cs.position === 'fixed') continue;
      const r = el.getBoundingClientRect();
      if (!r.width || !r.height) continue;
      // skip what a clipping ancestor already hides
      let clipped = false;
      for (let p = el.parentElement; p && p !== document.body; p = p.parentElement) {
        const o = getComputedStyle(p);
        if (/(hidden|clip|auto|scroll)/.test(o.overflowX)) {
          const pr = p.getBoundingClientRect();
          if (pr.right <= vw + 1 && pr.left >= -1) { clipped = true; break; }
        }
      }
      if (clipped) continue;
      if (r.right > vw + 1 || r.left < -1) {
        const id = el.id ? '#' + el.id : '';
        const cls = typeof el.className === 'string' && el.className ? '.' + el.className.trim().split(/\s+/).join('.') : '';
        bad.push(`${el.tagName.toLowerCase()}${id}${cls} [${Math.round(r.left)}..${Math.round(r.right)}]`);
      }
    }
    return {
      vw, iw: innerWidth, scrollWidth: document.documentElement.scrollWidth,
      dpr: devicePixelRatio, overflow: bad.slice(0, 25),
    };
  });
  console.log(`\n== ${d.name} ${d.width}x${d.height}@${d.dpr} (dpr seen ${report.dpr}, scrollWidth ${report.scrollWidth}/${report.vw})`);
  for (const line of report.overflow) console.log('  out:', line);

  // then the whole page a screen at a time, once every reveal has run
  const steps = [];
  const height = await page.evaluate(() => document.documentElement.scrollHeight);
  for (let y = 0, i = 0; y < height; y += Math.round(d.height * 0.92), i++) {
    await page.evaluate((y) => scrollTo({ top: y, behavior: 'instant' }), y);
    await page.waitForTimeout(700);
    const file = `${out}${d.name}/${String(i).padStart(2, '0')}.png`;
    await page.screenshot({ path: file, scale: shots === 'device' ? 'device' : 'css' });
    steps.push(file);
  }
  sheets.push({ name: d.name, steps, width: d.width, height: d.height });
  await ctx.close();
}
// one contact sheet per device, the screens side by side in rows of six
const sheetCtx = await browser.newContext({ viewport: { width: 1600, height: 900 } });
for (const s of sheets) {
  const page = await sheetCtx.newPage();
  const cols = 6, w = Math.floor((1600 - 7 * 8) / cols);
  await page.setContent(`<body style="margin:0;background:#888;display:grid;grid-template-columns:repeat(${cols},${w}px);gap:8px;padding:8px">${
    (await Promise.all(s.steps.map(async (f, i) => `<figure style="margin:0;font:12px sans-serif"><img style="width:100%;display:block" src="data:image/png;base64,${(await readFile(f)).toString('base64')}"><figcaption>${i}</figcaption></figure>`))).join('')}</body>`);
  await page.waitForLoadState('load');
  await page.screenshot({ path: `${out}${s.name}.png`, fullPage: true });
  await page.close();
}
await browser.close();
