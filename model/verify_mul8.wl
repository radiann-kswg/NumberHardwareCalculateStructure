Module[{i = Range[0, 65535], a, b, al, bl, ah, bh, p, full, ref, signed, ov, y},
 a = Quotient[i, 256]; b = Mod[i, 256];
 al = Mod[a, 16]; bl = Mod[b, 16]; ah = Quotient[a, 16]; bh = Quotient[b, 16];
 p = al bl + 16 (ah bl + al bh) + 256 ah bh;
 full = Mod[p - 256 (Quotient[a, 128] b + Quotient[b, 128] a), 65536];
 signed[x_] := Mod[x + 128, 256] - 128;
 ref = signed[a] signed[b];
 y = Mod[p, 256] + 65280 Mod[Quotient[p, 128], 2];
 ov = Unitize[full - y];
 {Length[i], Count[full - Mod[ref, 65536], Except[0]], Count[y - Mod[signed[ref], 65536], Except[0]],
 Count[ov - Unitize[ref - signed[ref]], Except[0]], Total[ov], Count[Mod[p, 65536] - full, Except[0]]}
]
