import assert from 'node:assert/strict';
import { encode, decode } from './gates.mjs';
import { transmit, receive, openLines } from './link.mjs';

const three = { word: 3, pathOV: false };
assert.equal(decode(3 & ~1), 2); // Sign check alone admits the wrong value.
assert.deepEqual(receive(openLines(transmit(three), 1)), { err: true });
assert.deepEqual(receive(openLines(transmit(three), 3)), { word: 0, pathOV: false });
assert.deepEqual(receive(transmit({ err: true })), { err: true });
// Hold every other line valid to isolate the OK input during a blanking test.
const inhibited = transmit({ word: 0, pathOV: false }) & ~(1 << 18);
assert.deepEqual(receive(inhibited), { err: true });
assert.deepEqual(receive(inhibited | (1 << 18)), { word: 0, pathOV: false });
assert.throws(() => transmit({ word: 128, pathOV: false }), RangeError);
assert.throws(() => transmit({ word: 0 }), TypeError);
for (const bad of [-1, 2 ** 19, null, 0.1, '0']) {
  assert.throws(() => receive(bad), RangeError);
  assert.throws(() => openLines(0, bad), RangeError);
}

const single = { unchanged: 0, blocked: 0, silent: 0 };
let doubleSilent = 0, lostOVOnly = 0;
for (let value = -128; value < 128; value++) {
  for (const pathOV of [false, true]) {
    const source = { word: encode(value), pathOV };
    const ones = (value & 255).toString(2).split('1').length - 1;
    const expected = source.word + 65536 * (Number(pathOV) +
      2 * ((ones + Number(pathOV)) % 2) + 4);
    assert.equal(transmit(source), expected);
    assert.deepEqual(receive(expected), source);
    assert.deepEqual(receive(openLines(expected, 0x7ffff)), { err: true });
    for (let i = 0; i < 19; i++) {
      const bit = 2 ** i;
      const pulled = i >= 8 && i < 16 ? expected | bit : expected & ~bit;
      assert.equal(openLines(expected, bit), pulled);
      const result = receive(pulled);
      if (pulled === expected) {
        assert.deepEqual(result, source);
        single.unchanged++;
      } else if (result.err) single.blocked++;
      else single.silent++;
      for (let j = i + 1; j < 19; j++) {
        const second = receive(openLines(expected, bit + 2 ** j));
        if (!second.err && (second.word !== source.word || second.pathOV !== pathOV)) {
          doubleSilent++;
          if (second.word === source.word) lostOVOnly++;
        }
      }
    }
  }
}
assert.deepEqual(single, { unchanged: 4608, blocked: 5120, silent: 0 });
assert.equal(doubleSilent, 36 * 128);
assert.equal(lostOVOnly, 128);
// Two static test vectors exercise every single open, including P and OV.
for (let pin = 0; pin < 19; pin++) {
  assert([{ word: 0, pathOV: false }, { word: 65535, pathOV: true }].some(
    vector => receive(openLines(transmit(vector), 2 ** pin)).err));
}
console.log('INT8 + OV: 9728 single opens', single, 'double silent:', doubleSilent);
