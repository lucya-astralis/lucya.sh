// The curl card, without Cloudflare: the site's data.json stands in for the fetch.
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { test } from 'node:test';
import worker from '../worker/src/index.js';

test('the curl card has its uptime, and not the date behind it', async (t) => {
  t.mock.method(globalThis, 'fetch', async () => new Response(readFileSync(new URL('../data.json', import.meta.url))));
  const r = await worker.fetch(new Request('https://lucya.sh/curl?plain', { headers: { 'user-agent': 'curl/8' } }));
  const card = await r.text();
  assert.match(card, /uptime\s+\d+y \d\dm/);
  assert.doesNotMatch(card, /2007/);
  assert.match(card, /webservices\s+\d+ self-hosted/);
});
