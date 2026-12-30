import assert from 'node:assert/strict';
import './verify_port.mjs';
import './verify_link.mjs';
import './verify_window.mjs';
import { encode, decode, add8, mul8 } from './gates.mjs';

assert.equal(encode(-3), 0xfffd);
assert.equal(decode(0xff80), -128);
assert.deepEqual(add8(0x0064, 0x0032), { word: 0xff96, ov: true, c: false, z: false, n: true });

for (const value of [-129, 128, 0.5, NaN, '5', null]) assert.throws(() => encode(value), RangeError);
for (const word of [-1, 65536, 0.5, NaN, '0']) assert.throws(() => decode(word), RangeError);
assert.throws(() => add8(0x80, 1), RangeError);
assert.throws(() => add8(1, 0x3c00), RangeError);

let valid = 0;
for (let word = 0; word <= 65535; word++) {
  const expected = ((word % 256 + 128) % 256) - 128;
  if ((expected + 65536) % 65536 !== word) {
    assert.throws(() => decode(word), RangeError);
  } else {
    assert.equal(decode(word), expected);
    assert.equal(encode(expected), word);
    valid++;
  }
}
assert.equal(valid, 256);

let overflows = 0, confused = 0;
for (let a = -128; a <= 127; a++) {
  for (let b = -128; b <= 127; b++) {
    const sum = a + b;
    const signed = ((sum + 384) % 256) - 128;
    const flags = add8(encode(a), encode(b));
    assert.deepEqual(flags, {
      word: (signed + 65536) % 65536, ov: sum < -128 || sum > 127,
      c: (a + 256) % 256 + (b + 256) % 256 >= 256, z: signed === 0, n: signed < 0
    }, 'A=' + a + ', B=' + b);
    overflows += flags.ov;
    confused += flags.ov !== flags.c;
  }
}
assert.equal(overflows, 16384);
assert.equal(confused, 32512);
console.log({ valid, pairs: 65536, overflows, confused });

let wideOnly = 0;
for (let a = -128; a <= 127; a++) {
  for (let b = -128; b <= 127; b++) {
    const p = a * b;
    const wrapped = ((p + 16512) % 256) - 128;
    const actual = mul8(encode(a), encode(b));
    assert.deepEqual(actual, { word: (wrapped + 65536) % 65536,
      full: (p + 65536) % 65536, ov: p < -128 || p > 127 }, 'product ' + a + ', ' + b);
    wideOnly += actual.ov;
  }
}
assert.equal(wideOnly, 62463);
console.log({ products: 65536, wideOnly });
