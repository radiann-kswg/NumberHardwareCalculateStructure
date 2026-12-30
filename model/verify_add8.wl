Module[{i = Range[0, 65535], a, b, lo, hi, y, signed, sum, word, ov, carry, bad, wrong},
 a = Quotient[i, 256]; b = Mod[i, 256];
 lo = Mod[a, 16] + Mod[b, 16];
 hi = Quotient[a, 16] + Quotient[b, 16] + Quotient[lo, 16];
 y = Mod[lo, 16] + 16 Mod[hi, 16];
 signed[x_] := Mod[x + 128, 256] - 128;
 sum = signed[a] + signed[b];
 word = y + 65280 Quotient[y, 128];
 ov = (1 - Abs[Quotient[a, 128] - Quotient[b, 128]]) Abs[Quotient[a, 128] - Quotient[y, 128]];
 carry = Quotient[hi, 16];
 bad = Abs[word - Mod[signed[sum], 65536]] + Abs[ov - Abs[Quotient[sum + 128, 256]]] + Abs[carry - Quotient[a + b, 256]];
 wrong = Flatten[Position[Abs[carry - ov], 1]];
 {Length[i], Count[bad, Except[0]], Total[ov], Length[wrong], {a, b, carry, ov}[[All, First[wrong]]]}
]
