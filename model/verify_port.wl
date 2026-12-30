Module[{words, valid, classify, counts, tests, signatures},
 words = Mod[Range[-128, 127], 65536];
 valid[w_] := Quotient[w, 256] == 255 Mod[Quotient[w, 128], 2];
 classify[w_, pin_] := With[{r = BitSet[w, pin]},
   With[{x = If[pin < 8, BitClear[w, pin], r]},
    Which[x == w, 0, valid[x], 1, True, 2]]];
 counts = Counts[Flatten[Table[classify[w, j], {w, words}, {j, 0, 15}]]];
 tests = {85, 102, 120, 65408};
 signatures = Table[Sum[BitGet[tests[[k]], j] 2^(k-1), {k, 1, 4}], {j, 0, 15}];
 {counts, valid[65280], signatures, Count[Subsets[signatures, {2}], {x_, y_} /; x != y]}
]
