import { decode } from './gates.mjs';

// Bit indexes in the simulator, not physical pin numbers.
export const lines = Object.freeze([...Array.from({ length: 16 }, (_, i) => 'D' + i), 'OV', 'P', 'OK']);
const OV = 1 << 16, P = 1 << 17, OK = 1 << 18;
export function checkBits(bits) {
  if (!Number.isInteger(bits) || bits < 0 || bits >= 2 * OK) throw new RangeError('19-bit pattern');
}

function parity(word, pathOV) {
  let x = word & 255;
  x ^= x >> 4;
  x ^= x >> 2;
  return (x ^ (x >> 1) ^ Number(pathOV)) & 1;
}

export function transmit({ word, pathOV, err }) {
  if (err === true) return 0; // OK low. The other lines are don't-care.
  decode(word);
  if (typeof pathOV !== 'boolean') throw new TypeError('expected pathOV');
  return OK | (parity(word, pathOV) ? P : 0) | (pathOV ? OV : 0) | word;
}

export function openLines(frame, mask) {
  checkBits(frame);
  checkBits(mask);
  return (frame & ~mask) | (0xff00 & mask);
}

export function receive(frame) {
  checkBits(frame);
  const word = frame & 65535, pathOV = Boolean(frame & OV);
  const signMatches = (word >> 8) === (word & 128 ? 255 : 0);
  if (!(frame & OK) || !signMatches || parity(word, pathOV) !== Number(Boolean(frame & P))) {
    return { err: true };
  }
  return { word, pathOV };
}
