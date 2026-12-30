// Physical port words are unsigned 16-bit patterns, even for negative INT8 values.
export function encode(value) {
  if (!Number.isInteger(value) || value < -128 || value > 127) throw new RangeError('INT8 range');
  return value & 0xffff;
}

export function decode(word) {
  if (!Number.isInteger(word) || word < 0 || word > 0xffff ||
      (word > 0x007f && word < 0xff80)) throw new RangeError('INT8 sign extension');
  return word >= 0xff80 ? word - 65536 : word;
}

// Two cascaded four-bit adders, initial carry low.
export function add8(a, b) {
  decode(a);
  decode(b);
  const lo = (a & 15) + (b & 15);
  const hi = ((a >> 4) & 15) + ((b >> 4) & 15) + (lo >> 4);
  const y = ((hi & 15) << 4) | (lo & 15);
  const n = Boolean(y & 128);
  return {
    word: n ? 0xff00 | y : y,
    ov: Boolean(~(a ^ b) & (a ^ y) & 128),
    c: hi >= 16, z: y === 0, n
  };
}

// Four unsigned 4x4 partial products. Sign corrections affect only the high byte.
export function mul8(a, b) {
  decode(a);
  decode(b);
  const al = a & 15, ah = (a >> 4) & 15;
  const bl = b & 15, bh = (b >> 4) & 15;
  const unsigned = al * bl + ((al * bh + ah * bl) << 4) + ((ah * bh) << 8);
  const correction = (a & 128 ? b & 255 : 0) + (b & 128 ? a & 255 : 0);
  const full = (unsigned - (correction << 8)) & 0xffff;
  const word = (full & 255) | (full & 128 ? 0xff00 : 0);
  return { word, full, ov: full !== word };
}
