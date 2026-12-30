import assert from 'node:assert/strict';
import { encode } from './gates.mjs';
import { transmit, receive, openLines, lines } from './link.mjs';
import { sense, receiveWindow, openVoltage } from './window.mjs';

// D2 already reads 0 in 3. The existing pull-down cannot distinguish the break.
const three = transmit({ word: 3, pathOV: false });
assert.equal(openLines(three, 4), three);
assert.deepEqual(receiveWindow(three, 4), { err: true });
assert.deepEqual(receiveWindow(transmit({ err: true })), { err: true });
assert.throws(() => receiveWindow(three, 1 << 19), RangeError);
assert.throws(() => receiveWindow(-1), RangeError);
for (const v of [1, 1.4, 1.8, NaN]) assert.equal(sense(v, 1, 1.8), undefined);

let single = 0, hidden = 0, double = 0;
for (let n = -128; n < 128; n++) for (const pathOV of [false, true]) {
  const input = { word: encode(n), pathOV };
  const frame = transmit(input);
  assert.deepEqual(receiveWindow(frame), input);
  assert.deepEqual(receiveWindow(frame, 0x7ffff), { err: true });
  assert.deepEqual(receiveWindow(frame ^ (1 << 17)), { err: true });
  assert.deepEqual(receiveWindow(frame ^ (1 << 15)), { err: true });
  for (let i = 0; i < lines.length; i++) {
    if (!receive(openLines(frame, 1 << i)).err) hidden++;
    assert.equal(receiveWindow(frame, 1 << i).err, true);
    single++;
    for (let j = 0; j < i; j++) {
      assert.equal(receiveWindow(frame, (1 << i) | (1 << j)).err, true);
      double++;
    }
  }
}
assert.deepEqual([single, hidden, double], [9728, 4608, 87552]);
console.log('Window blocked', { single, hidden, double });

// Alternative: swap the low comparator inputs and compare its output to H.
// Three active-low equality outputs, with unused pairs tied alike.
for (let l = 0; l < 2; l++) for (let h = 0; h < 2; h++) {
  assert.equal((1 - l) === h, Boolean(l ^ h));
}
for (let mismatch = 0; mismatch <= 0x7ffff; mismatch++) {
  const bad = [0xff, 0xff00, 0x70000].some(group => mismatch & group);
  assert.equal(!bad, mismatch === 0);
}

// Independent limits for both thresholds, including comparator and reference errors.
let corners = 0;
const minima = [Infinity, Infinity, Infinity, Infinity];
for (const supply of [4.75, 5.25])
for (const up of [26100 * .99, 26100 * 1.01])
for (const down of [9900, 10100])
for (const leakage of [-10e-6, 10e-6])
for (const lowError of [-.04, .04])
for (const highError of [-.04, .04]) {
  const low = .21 * supply + lowError, high = .34 * supply + highError;
  const v = openVoltage(supply, up, down, leakage);
  assert.equal(sense(.8, low, high), 0);
  assert.equal(sense(2, low, high), 1);
  assert.equal(sense(v, low, high), undefined);
  const margins = [low - .8, v - low, high - v, 2 - high];
  margins.forEach((m, i) => minima[i] = Math.min(minima[i], m));
  corners++;
}
assert.equal(corners, 64);
assert(minima.every(m => m > .14));
console.log('Window corners', corners, 'minimum margins (mV)', minima.map(m => m * 1000));
