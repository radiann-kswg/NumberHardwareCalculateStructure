Module[{corners, rows, v, r, low, high, margins, crossing, tx, pull, hidden},
 corners = Tuples[{{4.75, 5.25}, 26100 {0.99, 1.01}, {9900, 10100},
   {-0.00001, 0.00001}, {-0.04, 0.04}, {-0.04, 0.04}}];
 rows = Function[{s, u, d, i, a, b},
    r = u d/(u + d);
    v = s d/(u + d) + i r;
    low = .21 s + a; high = .34 s + b;
    margins = {low - .8, v - low, high - v, 2 - high};
    crossing = 200*10^-6 r Log[{v/(v - low), (s - v)/(high - v)}];
    Join[margins, {v}, crossing]] @@@ corners;
 tx[n_, ov_] := With[{b = Reverse[IntegerDigits[Mod[n, 256], 2, 8]]},
   Join[b, ConstantArray[Last[b], 8], {ov, Mod[Total[b] + ov, 2], 1}]];
 pull = Join[ConstantArray[0, 8], ConstantArray[1, 8], {0, 0, 0}];
 hidden = Total[Flatten[Table[Count[tx[n, ov] - pull, 0], {n, -128, 127}, {ov, 0, 1}]]];
 {Length[rows], Min /@ Transpose[rows[[All, 1 ;; 4]]], MinMax[rows[[All, 5]]],
  Max /@ Transpose[rows[[All, 6 ;; 7]]], hidden,
  If[Min[rows[[All, 1 ;; 4]]] > 0, 256*2*Length[pull], "review"]}
]
