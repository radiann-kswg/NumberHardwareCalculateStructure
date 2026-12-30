Module[{tx, rx, pull, cases, inspect, probe},
 tx[n_, ov_] := With[{b = Reverse[IntegerDigits[Mod[n, 256], 2, 8]]},
   Join[b, ConstantArray[Last[b], 8], {ov, Mod[Total[b] + ov, 2], 1}]];
 rx[v_] := If[Last[v] == 1 && SameQ @@ v[[8 ;; 16]] &&
   EvenQ[Total[v[[1 ;; 8]]] + v[[17]] + v[[18]]],
   {FromDigits[Reverse[v[[1 ;; 8]]], 2], v[[17]]}, "ERR"];
 pull = Join[ConstantArray[0, 8], ConstantArray[1, 8], {0, 0, 0}];
 inspect[n_, ov_, j_] := With[{w = tx[n, ov]},
   With[{out = rx[ReplacePart[w, j -> pull[[j]]]]},
    Which[out === "ERR", "blocked", out === {Mod[n, 256], ov}, "same", True, "silent"]]];
 cases = Counts[Flatten[Table[inspect[n, ov, j], {n, -128, 127}, {ov, 0, 1}, {j, 19}]]];
 probe = Count[Table[inspect[0, 0, j] == "blocked" || inspect[-1, 1, j] == "blocked", {j, 19}], True];
 {cases, probe, rx[ReplacePart[tx[3, 0], {1 -> 0, 2 -> 0}]]}
]
