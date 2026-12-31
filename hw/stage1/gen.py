#!/usr/bin/env python3
"""段階 1 の 3 ユニット（CONST8・ADD8・DISPLAY16）の回路図を生成する。

    python hw/stage1/gen.py

結線の正本はこのファイル。*.kicad_sch は生成物なので手で直さない。値と型番はすべて候補。
記号は KiCad 標準ライブラリから埋め込む。検査は check.py。Python 標準ライブラリだけで動く。
"""
import os, re, uuid
from functools import lru_cache
from pathlib import Path

HERE = Path(__file__).resolve().parent
SYMBOLS = Path(os.environ.get("KICAD_SYMBOLS", r"C:\Program Files\KiCad\10.0\share\kicad\symbols"))
G = 2.54                       # 配置の単位（mm）
RAILS = ("+5V", "GND")
FONT = "(effects (font (size 1.27 1.27)){})"

# 26 極の並び（仮）。180 度逆と 1 列・1 行のずれで受信側の OK が H にならない。None は VALID の予約。
PORT = ["GND", "OV", "OK", "GND", "GND", *[f"D{i}" for i in range(16)], "GND", "GND", None, "P", "GND"]
LINES = [f"D{i}" for i in range(16)] + ["OV", "P", "OK"]
BUF = [(2, 18), (4, 16), (6, 14), (8, 12), (17, 3), (15, 5), (13, 7), (11, 9)]   # 74x244 の入力と出力
RX, TX = "HCT244 / AHCT244（候補）", "HC244（候補）"


@lru_cache(None)
def symbol(lib, name):
    """標準ライブラリの記号の本文と、ユニットごとの端子（番号 → x, y, 角度）。"""
    text = (SYMBOLS / f"{lib}.kicad_sym").read_text(encoding="utf-8")
    start = text.index(f'\n\t(symbol "{name}"\n') + 1
    body = text[start:text.index("\n\t)", start) + 3]
    assert "(extends " not in body, name
    units = {}
    for unit, style, part in re.findall(
            r'\n\t\t\(symbol "[^"]+_(\d+)_(\d+)"(.*?)(?=\n\t\t\(symbol "|\Z)', body, re.S):
        if style != "2":       # ド・モルガン表記は使わない
            for x, y, a, num in re.findall(
                    r'\(pin \w+ \w+\s*\(at ([-\d.]+) ([-\d.]+) (\d+)\).*?\(number "([^"]+)"', part, re.S):
                units.setdefault(int(unit), {})[num] = (float(x), float(y), int(a))
    return body.replace(f'(symbol "{name}"', f'(symbol "{lib}:{name}"', 1), units


class Sheet:
    def __init__(self, name, title, paper):
        self.name, self.title, self.paper = name, title, paper
        self.libs, self.body, self.count, self.pools, self.ics = {}, [], {}, {}, []
        self.n = 0

    def uid(self):
        self.n += 1
        return f'(uuid "{uuid.uuid5(uuid.NAMESPACE_URL, f"stage1/{self.name}/{self.n}")}")'

    def ref(self, prefix):
        self.count[prefix] = self.count.get(prefix, 0) + 1
        return f"{prefix}{self.count[prefix]}"

    def text(self, x, y, s, size=1.6):
        s = s.replace("\n", "\\n")
        self.body.append(f'(text "{s}" (exclude_from_sim no) (at {x*G:g} {y*G:g} 0) '
                         f'(effects (font (size {size} {size})) (justify left top)) {self.uid()})')

    def frame(self, x, y, w, h, title):
        self.body.append(f'(rectangle (start {x*G:g} {y*G:g}) (end {(x+w)*G:g} {(y+h)*G:g}) '
                         f'(stroke (width 0.2) (type dash)) (fill (type none)) {self.uid()})')
        self.text(x + .8, y + .8, title, 2.2)

    def wire(self, x1, y1, x2, y2):
        self.body.append(f'(wire (pts (xy {x1:g} {y1:g}) (xy {x2:g} {y2:g})) '
                         f'(stroke (width 0) (type default)) {self.uid()})')

    def sym(self, lib, name, x, y, nets, ref=None, value="", unit=1, angle=0, at=None, show=True, side="left"):
        """nets は端子番号 → ネット名。None は未接続の印、"~" は呼ぶ側が線を引く端子。"""
        text, units = symbol(lib, name)
        self.libs[f"{lib}:{name}"] = text
        x, y, power = x * G, y * G, lib == "power"
        ref = ref or self.ref("#PWR" if power else "U")
        dx, dy = at or (1, -7.8)
        hide = lambda h: " (hide yes)" if h else ""                             # noqa: E731
        vy = 2.2 if name == "GND" else -2.2
        vx, vy = (x, y + (2 * vy if power else 0)) if power else (x + dx * G, y + dy * G + 1.9)
        just = "" if power else f" (justify {side})"
        self.body.append(
            f'(symbol (lib_id "{lib}:{name}") (at {x:g} {y:g} {angle}) (unit {unit}) (exclude_from_sim no) '
            f'(in_bom {"no" if power else "yes"}) (on_board yes) (dnp no) {self.uid()} '
            f'(property "Reference" "{ref}" (at {x+dx*G:g} {y+dy*G:g} {angle % 180}){hide(power)} {FONT.format(just)}) '
            f'(property "Value" "{value or name}" (at {vx:g} {vy:g} {angle % 180}){hide(not show)} {FONT.format(just)}) '
            f'(property "Footprint" "" (at {x:g} {y:g} 0) (hide yes) {FONT.format("")}) '
            f'(property "Datasheet" "" (at {x:g} {y:g} 0) (hide yes) {FONT.format("")}) '
            f'(instances (project "{self.name}" (path "/{self.root}" (reference "{ref}") (unit {unit})))))')
        pins = units.get(0, {}) | units.get(unit, {})
        assert set(nets) == {int(p) for p in pins}, (ref, name, unit, sorted(nets), sorted(pins))
        ends = []
        for num, (px, py, a) in pins.items():
            ox, oy = {0: (-1, 0), 180: (1, 0), 90: (0, -1), 270: (0, 1)}[a]
            for _ in range(angle // 90):
                px, py, ox, oy = -py, px, -oy, ox
            ends.append((round(x + px, 3), round(y - py, 3), ox, -oy, nets[int(num)]))
        named = {(sx, sy) for sx, sy, _, _, net in ends if net not in (*RAILS, None, "~")}
        for sx, sy, ox, oy, net in ends:
            if power or net == "~":
                continue
            if net is None:
                self.body.append(f"(no_connect (at {sx:g} {sy:g}) {self.uid()})")
            elif net in RAILS and oy:
                self.sym("power", net, sx / G, sy / G, {1: net})
            else:
                # 電源の札のすぐ下に信号名が来るときは、札を外へ逃がす
                run = 4 if net in RAILS and (sx, round(sy + G, 3)) in named else 1
                ex, ey = sx + run * ox * G, sy + run * oy * G
                self.wire(sx, sy, ex, ey)
                turn = {(1, 0): 0, (-1, 0): 180, (0, -1): 90, (0, 1): 270}[ox, oy]
                kind = "global_label" if net in RAILS else "label"
                shape = " (shape passive)" if net in RAILS else ""
                side = "left" if turn in (0, 90) else "right"
                self.body.append(f'({kind} "{net}"{shape} (at {ex:g} {ey:g} {turn}) '
                                 f'{FONT.format(f" (justify {side}" + ("" if shape else " bottom") + ")")} {self.uid()})')
        return ref

    @property
    def root(self):
        return uuid.uuid5(uuid.NAMESPACE_URL, f"stage1/{self.name}")

    # --- 部品 ---------------------------------------------------------
    def ic(self, name, value, x, y, nets, **kw):
        ref = self.ref("U")
        self.ics.append(ref)
        pwr = {20: "+5V", 10: "GND"} if name != "74LS283" else {16: "+5V", 8: "GND"}
        return self.sym("74xx", name, x, y, {**nets, **pwr}, ref, value, **kw)

    GATES = {"74LS86": ("HC86（候補）", [(1, 2, 3), (4, 5, 6), (9, 10, 8), (12, 13, 11)]),
             "74LS08": ("HC08（候補）", [(1, 2, 3), (4, 5, 6), (9, 10, 8), (12, 13, 11)]),
             "74LS27": ("HC27（候補）", [(1, 2, 13, 12), (3, 4, 5, 6), (9, 10, 11, 8)]),
             "74LS04": ("HC04（候補）", [(1, 2), (3, 4), (5, 6), (9, 8), (11, 10), (13, 12)])}

    def gate(self, name, x, y, *nets):
        """空いているゲートを順に使う。nets は入力…, 出力。"""
        value, units = self.GATES[name]
        pool = self.pools.setdefault(name, [])
        if not pool:
            ref = self.ref("U")
            self.ics.append(ref)
            self.pools.setdefault("power", []).append((name, ref, value, len(units) + 1))
            pool += [(ref, i + 1, p) for i, p in enumerate(units)]
        ref, unit, pins = pool.pop(0)
        self.sym("74xx", name, x, y, dict(zip(pins, nets, strict=True)), ref, value, unit, at=(-1.6, -2.4), show=False)

    def buf(self, value, x, y, pairs):
        """74x244 を 1 個。余った入力は GND、出力は未接続。"""
        nets = {1: "GND", 19: "GND"}
        for (i, o), pair in zip(BUF, pairs + [("GND", None)] * (8 - len(pairs))):
            nets[i], nets[o] = pair
        self.ic("74HC244", value, x, y, nets)

    def pack(self, x, y, value, pairs):
        """4 素子の抵抗。上から順に (左, 右)。"""
        nets = {}
        for (l, r), pair in zip([(5, 4), (6, 3), (7, 2), (8, 1)], pairs + [(None, None)] * (4 - len(pairs))):
            nets[l], nets[r] = pair
        self.sym("Device", "R_Pack04", x, y, nets, self.ref("RN"), value, angle=90, at=(-1.6, -3.3))

    def packs(self, x, y, value, pairs):
        for k in range(0, len(pairs), 4):
            self.pack(x, y + 1.5 * k, value, pairs[k:k + 4])

    def port(self, x, y, prefix, note):
        nets = {i: n if n in ("GND", None) else f"{prefix}_{n}" for i, n in enumerate(PORT, 1)}
        self.sym("Connector_Generic", "Conn_02x13_Odd_Even", x, y, nets, self.ref("J"),
                 f"{note} 26 極（型・並び未確定）", at=(-2, -9))

    def led(self, x, y, net, label):
        self.sym("Device", "R", x, y, {1: net, 2: "~"}, self.ref("R"), "1k（候補）", angle=90, at=(-1.4, -2))
        self.sym("Device", "LED", x + 4, y, {1: "GND", 2: "~"}, self.ref("D"), label,
                 angle=180, at=(5.4, -.6), side="right")
        self.wire((x + 1.5) * G, y * G, (x + 2.5) * G, y * G)

    def tree(self, spots, bits, out, tag):
        """XOR をまとめて 1 本にする。bits は 2 のべき乗でなくてもよい。"""
        level = 0
        while len(bits) > 1:
            level += 1
            nxt = []
            for k in range(0, len(bits) - 1, 2):
                last = len(bits) == 2
                net = out if last else f"{tag}{level}{k // 2}"
                self.gate("74LS86", *next(spots), bits[k], bits[k + 1], net)
                nxt.append(net)
            bits = nxt + bits[len(bits) // 2 * 2:]

    # --- まとまり -----------------------------------------------------
    def rx(self, x, y, p, invert):
        """受信口 1 つ。p_D0… が接点、p0…・pOV・pP・pOK が受けた後の信号。"""
        self.frame(x, y, 108, 52, f"受信口 {p}：引き抵抗 → バッファ → 符号・偶数・OK の検査")
        self.port(x + 12, y + 14, p, f"入力 {p}")
        self.packs(x + 29, y + 7, "47k（候補）", [(f"{p}_{n}", "+5V" if n in LINES[8:16] else "GND")
                                              for n in LINES])
        inner = {n: p + n.removeprefix("D") for n in LINES}
        for k in range(3):
            self.buf(RX, x + 45 + 21.5 * k, y + 15, [(f"{p}_{n}", inner[n]) for n in LINES[8 * k:8 * k + 8]])
        spots = ((x + 10 + 16 * i, y + 36.5 + 5.5 * j) for j in range(3) for i in range(3))
        self.tree(spots, [f"{p}{i}" for i in range(8)], f"{p}X", f"{p}X")
        self.gate("74LS86", *next(spots), f"{p}OV", f"{p}P", f"{p}Q")
        self.gate("74LS86", *next(spots), f"{p}X", f"{p}Q", f"BADP_{p}")
        self.compare(x + 76, y + 37, [f"{p}{i}" for i in range(8, 16)], f"{p}7", f"SGN_{p}_n")
        invert(x + 92, y + 43, f"{p}OK", f"OK_{p}_n")
        self.gate("74LS27", x + 92, y + 35, f"OK_{p}_n", f"BADP_{p}", f"SGN_{p}_n", f"GOOD_{p}")

    def compare(self, x, y, bits, other, out):
        """74x688。bits の 8 本がすべて other と同じなら out が L。"""
        nets = dict(zip((2, 4, 6, 8, 11, 13, 15, 17), bits)) | dict.fromkeys((3, 5, 7, 9, 12, 14, 16, 18), other)
        self.ic("74LS688", "HC688（候補）", x, y, nets | {1: "GND", 19: out}, at=(1, -11.8))

    def tx(self, x, y, data, ov, ok, leds, h=52):
        """送信口 1 つ。data は D0〜D7。D8〜D15 は D7 を 1 本ずつ別に駆動する。"""
        self.frame(x, y, 114, h, "送信口 Y：偶数検査 P → ポート専用のバッファ → 直列抵抗")
        src = data + [data[7]] * 8 + [ov, "PY", ok]
        for k in range(3):
            pairs = [(s, f"T_{n}") for s, n in list(zip(src, LINES))[8 * k:8 * k + 8]]
            if k == 2:
                pairs += [(s, f"L_{s}") for s, _ in leds]
            self.buf(TX, x + 12 + 22 * k, y + 15, pairs)
        self.packs(x + 78, y + 7, "680（候補）", [(f"T_{n}", f"Y_{n}") for n in LINES])
        self.port(x + 101, y + 14, "Y", "出力 Y")
        spots = ((x + 10 + 16 * i, y + 35 + 6 * j) for j in range(3) for i in range(4))
        self.tree(spots, data + ([] if ov == "GND" else [ov]), "PY", "PY")
        for k, (s, label) in enumerate(leds):
            self.led(x + 82, y + 36 + 3 * k, f"L_{s}", label)

    def spare(self, spots):
        for name, pool in list(self.pools.items()):
            while name != "power" and pool:
                n = len(pool[0][2]) - 1
                self.gate(name, *next(spots), *["GND"] * n, None)

    def supply(self, x, y, w, h, tps):
        self.frame(x, y, w, h, "電源：入口の保護・容量・ケーブルとコネクタの型は未確定（N1 仮枠）")
        self.sym("Connector_Generic", "Conn_01x02", x + 7, y + 8, {1: "+5V", 2: "GND"}, self.ref("J"),
                 "5 V（型未確定）", at=(-2, -4))
        for fx, gap, net in ((14, 4, "+5V"), (23, 0, "GND")):
            self.sym("power", "PWR_FLAG", x + fx, y + 8, {1: net}, self.ref("#FLG"))
            self.sym("power", net, x + fx + gap, y + 8, {1: net})
            if gap:
                self.wire((x + fx) * G, (y + 8) * G, (x + fx + gap) * G, (y + 8) * G)
        cx, cy = x + 28, y + 8
        cap = lambda v: self.sym("Device", "C", cx, cy, {1: "+5V", 2: "GND"}, self.ref("C"), v, at=(.4, 1))  # noqa: E731
        for value in ["10u（候補）"] + ["100n"] * len(self.ics):
            if cx > x + w - 4:
                cx, cy = x + 5, cy + 8
            cap(value)
            cx += 7 if value[0:3] == "10u" else 5
        cx, cy = x + 5, cy + 12
        for name, ref, value, unit in self.pools["power"]:
            if cx > x + w - 6:
                cx, cy = x + 5, cy + 14
            pins = symbol("74xx", name)[1][unit]
            self.sym("74xx", name, cx, cy, {int(p): "+5V" if p == "14" else "GND" for p in pins},
                     ref, value.replace("（候補）", ""), unit, at=(1.6, -4.4))
            cx += 9
        cy += 9
        self.text(x + 2, cy - 1.5, "試験点。100n は IC 1 個に 1 個（候補）。数値の線は受信側のコネクタの端子で見る。")
        row = min(7, int(w - 6) // 13)
        for k, net in enumerate(tps):
            self.sym("Connector", "TestPoint", x + 8 + 13 * (k % row), cy + 3 + 3 * (k // row), {1: net}, self.ref("TP"),
                     angle=90, at=(-3.2, .2), show=False)

    def save(self):
        libs = "\n".join(self.libs.values())
        body = "\n".join(self.body)
        (HERE / f"{self.name}.kicad_sch").write_text(
            f'(kicad_sch (version 20250114) (generator "gen_stage1") (generator_version "1")\n(uuid "{self.root}")\n'
            f'(paper "{self.paper}")\n(title_block (title "{self.title}") (rev "下書き") '
            f'(comment 1 "hw/stage1/gen.py の生成物。値・型番・端子の並びはすべて候補") '
            f'(comment 2 "採用・発注・通電は未承認"))\n(lib_symbols\n{libs}\n)\n{body}\n'
            f'(sheet_instances (path "/" (page "1")))\n)\n', encoding="utf-8", newline="\n")


def const8():
    s = Sheet("CONST8", "CONST8 定数源", "A3")
    s.frame(5, 6, 98, 41, "設定：スイッチ ON で 1、位置 1 が D7")
    nets = {i: "+5V" for i in range(1, 9)} | {17 - i: f"S{8 - i}" for i in range(1, 9)}
    s.sym("Switch", "SW_DIP_x08", 13, 18, nets, s.ref("SW"), "8 連", at=(-2, -7))
    s.packs(34, 14, "10k（候補）", [(f"S{i}", "GND") for i in range(7, -1, -1)])
    s.sym("Switch", "SW_SPST", 14, 34, {1: "+5V", 2: "READY"}, s.ref("SW"), "有効", at=(-2, -3))
    s.sym("Device", "R", 34, 34, {1: "READY", 2: "GND"}, s.ref("R"), "10k（候補）", angle=90, at=(-1.4, -3))
    s.text(7, 38, "「有効」を切ってから値を変え、変え終わってから入れる。\\n切っている間は OK=0 なので、受け手は ERR。OK=0 の点検にも使う。")
    s.tx(5, 51, [f"S{i}" for i in range(8)], "GND", "READY", [("READY", "OK")], 47)
    s.spare(iter([(60, 18), (60, 26)]))
    s.text(52, 10, "余りのゲートは入力を GND に固定")
    s.supply(105, 6, 55, 43, ["READY", "PY", "GND"])
    s.save()


def add8():
    s = Sheet("ADD8", "ADD8 加算器", "A2")
    inv = lambda x, y, a, b: s.gate("74LS04", x, y, a, b)                      # noqa: E731
    s.rx(5, 6, "A", inv)
    s.rx(5, 60, "B", inv)
    x, y = 115, 6
    s.frame(x, y, 114, 52, "加算と旗：下位 4 bit → C4 → 上位 4 bit")
    for k, (cin, cout) in enumerate([("GND", "C4"), ("C4", "C")]):
        nets = {p: f"{n}{i + 4 * k}" for n, ps in (("A", (5, 3, 14, 12)), ("B", (6, 2, 15, 11)), ("Y", (4, 1, 13, 10)))
                for i, p in enumerate(ps)}
        s.ic("74LS283", "HC283（候補）", x + 13 + 24 * k, y + 15, nets | {7: cin, 9: cout})
    s.compare(x + 62, y + 18, [f"Y{i}" for i in range(8)], "GND", "Z_n")
    a, b = x + 84, x + 102
    s.gate("74LS86", a, y + 8, "A7", "B7", "DIF")
    inv(b, y + 8, "DIF", "DIF_n")
    s.gate("74LS86", a, y + 15, "Y7", "A7", "CHG")
    s.gate("74LS08", b, y + 15, "DIF_n", "CHG", "SOV")
    s.gate("74LS27", a, y + 22, "AOV", "BOV", "SOV", "OV_n")
    inv(b, y + 22, "OV_n", "OV")
    s.gate("74LS08", a, y + 29, "GOOD_A", "GOOD_B", "OK")
    inv(b, y + 29, "Z_n", "Z")
    s.text(x + 3, y + 28, "段の OV = NOT(A7 XOR B7) AND (Y7 XOR A7)\\n経路の OV = A の OV OR B の OV OR 段の OV\\nOK = GOOD_A AND GOOD_B")
    s.text(x + 3, y + 37, "余りのゲートは入力を GND に固定")
    s.tx(115, 60, [f"Y{i}" for i in range(8)], "OV", "OK",
         [("C", "C 桁上がり"), ("Z", "Z 結果が 0"), ("Y7", "N 結果が負"), ("OV", "経路の OV"), ("OK", "OK")])
    s.spare(iter([(x + 10 + 18 * i, y + 46) for i in range(6)]))
    s.supply(5, 114, 180, 46, ["GOOD_A", "GOOD_B", "BADP_A", "BADP_B", "SGN_A_n", "SGN_B_n", "OK",
                               "C4", "C", "SOV", "OV", "PY", "GND", "+5V"])
    s.save()


def display16():
    s = Sheet("DISPLAY16", "DISPLAY16 表示器の受け口", "A3")
    inv = lambda x, y, a, b: s.gate("74LS86", x, y, a, "+5V", b)               # noqa: E731
    s.rx(5, 6, "A", inv)
    s.frame(5, 60, 108, 40, "表示許可：GOOD かつ読取り許可のときだけ SHOW = 1")
    inv(14, 70, "GOOD_A", "ERR")
    s.gate("74LS27", 32, 70, "ERR", "READ_n", "GND", "SHOW")
    s.sym("Switch", "SW_SPST", 14, 80, {1: "READ_n", 2: "GND"}, s.ref("SW"), "読取り許可", at=(-2, -3))
    s.sym("Device", "R", 34, 80, {1: "READ_n", 2: "+5V"}, s.ref("R"), "10k（候補）", angle=90, at=(-1.4, -3))
    s.text(7, 84, "読取り許可は手動。開いていれば消灯。\\n表示器の機種・電源・信号の電圧は未確定なので、J2 に 5 V は出さない。\\n5 V の信号を 3.3 V の入力へ直接つながない。")
    disp = [*[f"A{i}" for i in range(16)], "AOV", "SHOW", "ERR"] + ["GND"] * 5
    s.sym("Connector_Generic", "Conn_02x12_Odd_Even", 58, 74, dict(enumerate(disp, 1)), s.ref("J"),
          "表示器へ 24 極（型・並び未確定）", at=(-3, -8))
    s.buf(TX, 80, 78, [("ERR", "L_ERR"), ("SHOW", "L_SHOW")])
    s.led(96, 70, "L_ERR", "ERR")
    s.led(96, 74, "L_SHOW", "表示中")
    s.spare(iter([(14 + 18 * i, 94) for i in range(6)]))
    s.supply(114, 6, 46, 52, ["GOOD_A", "BADP_A", "SGN_A_n", "SHOW", "ERR", "GND"])
    s.save()


if __name__ == "__main__":
    const8(), add8(), display16()
