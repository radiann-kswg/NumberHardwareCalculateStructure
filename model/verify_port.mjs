import assert from 'node:assert/strict';
import { decode, encode } from './gates.mjs';

// R6 candidate: an open D0..7 settles low and an open D8..15 settles high.
const open = (w, mask) => (w & ~mask) | (0xff00 & mask);
const patterns = [85, 102, 120, -128].map(encode);
assert.deepEqual(patterns, [0x0055, 0x0066, 0x0078, 0xff80]);
const counts = { same: 0, silent: 0, err: 0 };
for (let value = -128; value <= 127; value++) {
  const word = encode(value);
  assert.throws(() => decode(open(word, 0xffff)), RangeError);
  for (let pin = 0; pin < 16; pin++) {
    const read = open(word, 1 << pin);
    if (read === word) counts.same++;
    else if (pin < 7) {
      assert.notEqual(decode(read), value);
      counts.silent++;
    } else {
      assert.throws(() => decode(read), RangeError);
      counts.err++;
    }
  }
}
assert.deepEqual(counts, { same: 2048, silent: 896, err: 1152 });
let swaps = 0;
for (let pin = 0; pin < 16; pin++) {
  const bit = 1 << pin;
  for (const stuck of [0, bit]) {
    assert(patterns.some(word => (word & bit) !== stuck));
  }
  for (let other = pin + 1; other < 16; other++) {
    const detected = patterns.some(word => ((word >> pin) & 1) !== ((word >> other) & 1));
    assert.equal(detected, pin < 7);
    swaps += detected;
  }
}
assert.equal(swaps, 84);
console.log('INT8 port: 4096 single opens', counts, 'stuck: 32/32, swaps: 84/120');
