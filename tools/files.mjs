// The files a browser gets, for stamp.mjs and links.mjs.
import { execFileSync } from 'node:child_process';
import { existsSync } from 'node:fs';
import { dirname, join, posix } from 'node:path';
import { fileURLToPath } from 'node:url';

export const root = join(dirname(fileURLToPath(import.meta.url)), '..');

const git = (...args) => execFileSync('git', args, { cwd: root, encoding: 'utf8', maxBuffer: 1 << 26 }).split('\0').filter(Boolean);
export const files = new Set(git('ls-files', '-z', '--cached', '--others', '--exclude-standard').filter((f) => existsSync(join(root, f))));

const OURS = /^(tools|scripts|server|worker|\.)/;
export const texts = [...files].filter((f) => /\.(js|css|html|gltf|webmanifest)$/.test(f) && !OURS.test(f));

// a path as written in `from`: beside it, or from the root (the page's own scripts write them
// so). Compared with git's names, as a Mac would find a file whose case is wrong.
export function resolve(from, path) {
  const p = decodeURIComponent(path);
  if (p.startsWith('/')) return files.has(p.slice(1)) ? p.slice(1) : null;
  return [posix.join(posix.dirname(from), p), posix.normalize(p)].find((f) => files.has(f)) ?? null;
}
