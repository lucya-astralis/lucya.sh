// Sets every ?v= to the start of its file's SHA-1, so a file may be cached for good and a
// changed one is fetched at once. A file's hash changes with the ones in it, so this goes
// round until nothing moves.
//
//   npm run stamp              writes them
//   node tools/stamp.mjs --check   only tells, and fails if one is out of date (CI)
//
// It looks at `path?v=…`; an import of one of our own modules must have one.
import { createHash } from 'node:crypto';
import { readFileSync, writeFileSync } from 'node:fs';
import { join } from 'node:path';
import { files, resolve, root, texts } from './files.mjs';

const check = process.argv.includes('--check');
const body = new Map(texts.map((f) => [f, readFileSync(join(root, f), 'utf8')]));
const before = new Map(body);
const hashes = new Map();
const hash = (f) => {
  if (!body.has(f) && hashes.has(f)) return hashes.get(f);
  const h = createHash('sha1').update(body.get(f) ?? readFileSync(join(root, f))).digest('hex').slice(0, 10);
  hashes.set(f, h);
  return h;
};

// forma and publish_lid.py stamp with other hashes; one of those is as good while it fits
const fits = (f, v) => /^[\da-f]{8,}$/.test(v) && !body.has(f)
  && ['md5', 'sha256'].some((a) => createHash(a).update(readFileSync(join(root, f))).digest('hex').startsWith(v));

const bad = new Set();
const STAMPED = /([\w@./%-]+\.[a-z\d]+)\?v=([\w-]+)/gi;
const IMPORT = /(\bfrom\s*|\bimport\s*\(?\s*)(['"])(\.{1,2}\/[^'"?]+\.js)\2/g;

for (let round = 0; ; round += 1) {
  if (round > 30) throw new Error('the versions never settle: do two files import each other?');
  let moved = false;
  for (const f of texts) {
    const now = body.get(f);
    let next = now.replace(STAMPED, (all, path, v) => {
      const to = resolve(f, path);
      if (!to) { bad.add(`${f}: ${all} is not there`); return all; }
      return fits(to, v) ? all : `${path}?v=${hash(to)}`;
    });
    if (f.endsWith('.js') && !f.endsWith('.min.js')) {
      next = next.replace(IMPORT, (all, how, q, path) => {
        const to = resolve(f, path);
        if (!to) { bad.add(`${f}: ${path} is not there`); return all; }
        return `${how}${q}${path}?v=${hash(to)}${q}`;
      });
    }
    if (next !== now) { body.set(f, next); moved = true; }
  }
  if (!moved) break;
}

const stale = texts.filter((f) => body.get(f) !== before.get(f));
if (!check) for (const f of stale) writeFileSync(join(root, f), body.get(f));
for (const f of stale) console.log(`${check ? 'out of date in' : 'stamped'} ${f}`);
for (const b of bad) console.error(b);
if (check && stale.length) console.error('run: npm run stamp');
if (!stale.length && !bad.size) console.log(`every version is right (${files.size} files)`);
if (bad.size || (check && stale.length)) process.exitCode = 1;
