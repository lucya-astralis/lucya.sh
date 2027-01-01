// where I am: what Lucent says (content.json) against what the weather puller last wrote
import assert from 'node:assert/strict';
import { test } from 'node:test';
import { whereabouts } from '../js/weather.js';

const updated = '2027-01-01T10:00:00+00:00', at = Date.parse(updated) / 1000;
const here = { place: 'Kyoto', country: 'JP', tz: 'Asia/Tokyo', at: [135.75, 35.02] };
const tokyo = { place: 'Tokyo', tz: 'Asia/Tokyo', temp_c: 3, ts: at + 60 };

test('without a place from Lucent the weather file says where', () => {
  assert.equal(whereabouts(tokyo, { updated }), tokyo);
  assert.equal(whereabouts(tokyo, null), tokyo);
  assert.equal(whereabouts(null, null), null);
});
test('the weather of that place is taken as it is', () => {
  const wx = { ...tokyo, place: 'Kyoto' };
  assert.equal(whereabouts(wx, { here, updated }), wx);
});
test('the weather of another place is not shown as if it were there', () => {
  for (const wx of [tokyo, null, { ...tokyo, set: true, ts: at - 60 }]) {
    assert.deepEqual(whereabouts(wx, { here, updated }), { place: 'Kyoto', tz: 'Asia/Tokyo', at: here.at });
  }
});
test('a page left open follows a later change', () => {
  const wx = { ...tokyo, set: true };
  assert.equal(whereabouts(wx, { here, updated }), wx);
});
