// Finds links to files and sections of this site that are not there.
//
//   node tools/links.mjs
import { readFileSync } from 'node:fs';
import { join } from 'node:path';
import { files, resolve, root, texts } from './files.mjs';

const LIVE = /^\/?(status|weather|nowplaying|content)\.json$/;    // written on the server
const EXT = 'js|css|html|xml|json|webmanifest|png|jpe?g|webp|gif|svg|ico|cur|woff2|gltf|bin';
const read = (f) => readFileSync(join(root, f), 'utf8');
const bad = [];
let n = 0;

const want = (from, path) => {
  n += 1;
  if (LIVE.test(path) || resolve(from, path)) return;
  bad.push(`${from}: ${path}`);
};
// comments name files too, and may name ones of other projects
const bare = (s) => s.replace(/<!--[\s\S]*?-->|\/\*[\s\S]*?\*\/|(?<=^|\s)\/\/.*$/gm, '');

for (const f of texts) {
  if (/(^|\/)vendor\/|\.min\.js$/.test(f)) continue;
  const s = bare(read(f));
  const found = f.endsWith('.css')
    ? s.matchAll(/url\((["']?)([^"')]+?\.\w+)(?:\?[^"')]*)?\1\)/g)
    : s.matchAll(new RegExp(`(["'\`])((?!https?:|//|data:)[^"'\`<>?#\\n$]+?\\.(?:${EXT}))(?:\\?[^"'\`]*)?\\1`, 'g'));
  for (const [, , path] of found) if (/^[\w./]/.test(path) && !path.startsWith('data:')) want(f, path);
}
for (const [, path] of read('content.example.json').matchAll(/"(images\/[^"]+)"/g)) want('content.example.json', path);

// anchors on the page
const page = read('index.html');
const ids = new Set([...page.matchAll(/\sid="([^"]+)"/g)].map((m) => m[1]));
const anchors = [
  ...[...page.matchAll(/href="#([^"]+)"/g)].map((m) => ['index.html', m[1]]),
];
for (const [f, id] of anchors) { n += 1; if (!ids.has(id)) bad.push(`${f}: #${id}`); }

for (const b of bad) console.error(`not there: ${b}`);
console.log(`${n} links, ${bad.length} broken`);
process.exitCode = bad.length ? 1 : 0;
