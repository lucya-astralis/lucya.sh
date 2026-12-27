// index.html carries the words about me itself; they must be the ones in content.example.json.
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { test } from 'node:test';
import { aboutHtml } from '../js/about.js';

const read = (f) => readFileSync(new URL(`../${f}`, import.meta.url), 'utf8');
// as a browser shows it: how a sign is written and the breaks between tags do not count
const plain = (html) => html.replace(/&#39;/g, "'").replace(/&quot;/g, '"').replace(/>\s+</g, '><').replace(/\s+/g, ' ').trim();

test('the page and content.example.json say the same about me', () => {
  const page = read('index.html');
  const { about } = JSON.parse(read('content.example.json'));
  for (const [id, html] of Object.entries(aboutHtml(about))) {
    const [, tag, rest] = page.match(new RegExp(`<(\\w+)[^>]* id="${id}">([\\s\\S]*)`)) ?? assert.fail(`no #${id}`);
    assert.equal(plain(rest.slice(0, rest.indexOf(`</${tag}>`))), plain(html), id);
  }
  assert.ok(page.includes(`id="aboutPicture" src="${about.picture}"`));
});
