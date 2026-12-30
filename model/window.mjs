import { checkBits, lines, receive } from './link.mjs';

// Volts, ohms and amperes. Positive leakage flows into the receiver node.
export function openVoltage(supply, up, down, leakage) {
  return (supply / up + leakage) / (1 / up + 1 / down);
}

export function sense(v, low, high) {
  const l = v < low, h = v > high;
  return l !== h ? Number(h) : undefined;
}

// Settled DC model. Only the fixture knows which wires are disconnected.
export function receiveWindow(frame, mask = 0) {
  checkBits(frame);
  checkBits(mask);
  const floating = openVoltage(5, 26100, 10000, 0);
  let bits = 0;
  for (let i = 0; i < lines.length; i++) {
    const bit = 1 << i;
    const voltage = mask & bit ? floating : (frame & bit ? 2 : .8);
    const value = sense(voltage, .21 * 5, .34 * 5);
    if (value === undefined) return { err: true };
    bits |= value << i;
  }
  return receive(bits);
}
