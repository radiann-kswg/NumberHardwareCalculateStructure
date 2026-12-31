#!/usr/bin/env python3
"""段階 1 の回路図を、KiCad が書き出したネットリストから検査する。

    python hw/stage1/check.py [記録を置く外部フォルダ]

1. ERC（保存済みの複製で実行。違反はすべて表示）
2. ネットリストのピン番号どおりに IC を動かし、CONST8 2 個 → ADD8 → DISPLAY16 を全 65,536 組で照合
3. 接続 3 本の線を 1 本ずつ切り、誤った値を有効として出さないことを確かめる
4. 26 極の挿し間違いで、受信側が必ず ERR になるかを確かめる
5. 使っている IC の端子を 1 本ずつ 0/1 に固定し、実物でもできる手順で気づけるかを数える（検査の感度）

端子の表はデータシートから写した。KiCad の記号には頼らない。静的な論理だけで、電圧・時間・電流は見ない。
"""
import json, os, re, shutil, subprocess, sys, tempfile
from collections import defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
CLI = os.environ.get("KICAD_CLI", r"C:\Program Files\KiCad\10.0\bin\kicad-cli.exe")
UNITS = ("CONST8", "ADD8", "DISPLAY16")
# 1 番端子から順。出典は README の表。/ は L で有効
PINS = {
    "74HC244": "/1G 1A1 2Y4 1A2 2Y3 1A3 2Y2 1A4 2Y1 GND 2A1 1Y4 2A2 1Y3 2A3 1Y2 2A4 1Y1 /2G VCC",
    "74LS283": "S1 B1 A1 S0 A0 B0 CIN GND COUT S3 B3 A3 S2 A2 B2 VCC",
    "74LS688": "/G P0 Q0 P1 Q1 P2 Q2 P3 Q3 GND P4 Q4 P5 Q5 P6 Q6 P7 Q7 /EQ VCC",
    "74LS86": "1A 1B 1Y 2A 2B 2Y GND 3Y 3A 3B 4Y 4A 4B VCC",
    "74LS08": "1A 1B 1Y 2A 2B 2Y GND 3Y 3A 3B 4Y 4A 4B VCC",
    "74LS27": "1A 1B 2A 2B 2C 2Y GND 3Y 3A 3B 3C 1Y 1C VCC",
    "74LS04": "1A 1Y 2A 2Y 3A 3Y GND 4Y 4A 5Y 5A 6Y 6A VCC",
}
PINS = {k: v.split() for k, v in PINS.items()}
N = 1 << 16
ALL = (1 << N) - 1                      # 65,536 組を 1 つの整数の各ビットに並べて同時に計算する


def column(bit):
    """組の番号の bit 桁目が 1 である組の集合。"""
    block = ((1 << (1 << bit)) - 1) << (1 << bit)
    width = 2 << bit
    while width < N:
        block |= block << width
        width *= 2
    return block


def kicad(*args):
    return subprocess.run([CLI, *map(str, args)], check=True, capture_output=True)


def netlist(path):
    """(部品 → 種類, ネット → [(部品, 端子)])"""
    text = path.read_text(encoding="utf-8")
    comps = {}
    for block in re.split(r'\(comp\s+\(ref ', text)[1:]:
        comps[re.match(r'"([^"]+)"', block)[1]] = re.search(r'\(part "([^"]+)"', block)[1]
    nets = {}
    for block in re.split(r'\(net\s+\(code ', text)[1:]:
        name = re.search(r'\(name "([^"]*)"', block)[1]
        nets[name] = re.findall(r'\(node\s+\(ref "([^"]+)"\)\s+\(pin "([^"]+)"', block)
    return comps, nets


class Rig:
    """3 種 4 ユニットを 26 極の直結で並べた全体。端子は "ユニット.部品.番号"。"""
    LINKS = (("K1", "J1", "ADD", "J1"), ("K2", "J1", "ADD", "J2"), ("ADD", "J3", "DSP", "J1"))

    def __init__(self, sheets):
        self.parts, self.pin_net, self.nets = {}, {}, defaultdict(list)
        for unit, sheet in (("K1", "CONST8"), ("K2", "CONST8"), ("ADD", "ADD8"), ("DSP", "DISPLAY16")):
            comps, nets = sheets[sheet]
            self.parts |= {f"{unit}.{r}": p for r, p in comps.items()}
            for name, nodes in nets.items():
                net = name if name in ("+5V", "GND") else f"{unit}:{name.lstrip('/')}"
                for ref, pin in nodes:
                    self.pin_net[f"{unit}.{ref}.{pin}"] = net
                    self.nets[net].append((f"{unit}.{ref}", pin))
        self.series, self.weak = defaultdict(set), {}
        for ref, part in self.parts.items():
            if part == "R_Pack04":
                pairs = [(str(i), str(9 - i)) for i in range(1, 5)]
            elif part == "R":
                pairs = [("1", "2")]
            else:
                continue
            for a, b in pairs:
                a, b = self.pin_net[f"{ref}.{a}"], self.pin_net[f"{ref}.{b}"]
                if a in ("+5V", "GND"):
                    a, b = b, a
                if b in ("+5V", "GND"):
                    assert a not in self.weak, f"{a} に引き抵抗が 2 本"
                    self.weak[a] = ALL if b == "+5V" else 0
                elif "unconnected" not in a:
                    self.series[a].add(b)
                    self.series[b].add(a)
        # IC の出力 → (関数, 入力のネット)
        self.logic = []
        for ref, part in self.parts.items():
            if part not in PINS:
                continue
            pin = {name: self.pin_net[f"{ref}.{i}"] for i, name in enumerate(PINS[part], 1)}
            assert pin["VCC"] == "+5V" and pin["GND"] == "GND", f"{ref} の電源"
            self.logic.append((ref, part, pin))

    def run(self, cut=frozenset(), stuck=None, extra=None):
        """cut は (接続の番号, 極)。stuck は (部品, 端子名, 値)。戻り値はネット → 65,536 組の値。"""
        group = {}                       # 直列抵抗とコネクタでつながるネットの集まり
        near = {n: set(s) for n, s in self.series.items()}
        for k, (u, j, v, i) in enumerate(self.LINKS):
            for p in range(1, 27):
                a, b = self.pin_net[f"{u}.{j}.{p}"], self.pin_net[f"{v}.{i}.{p}"]
                if (k, p) in cut or a == b or "unconnected" in a or "unconnected" in b:
                    continue
                assert "GND" not in (a, b), f"極 {p}: {a} と {b}"
                near.setdefault(a, set()).add(b)
                near.setdefault(b, set()).add(a)
        for n in self.nets:
            if n not in group:
                todo, seen = [n], {n}
                while todo:
                    for m in near.get(todo.pop(), ()):
                        if m not in seen:
                            seen.add(m)
                            todo.append(m)
                for m in seen:
                    group[m] = n
        val, weak = {group["+5V"]: ALL, group["GND"]: 0}, {}
        for n, v in self.weak.items():
            weak[group[n]] = v
        for n, v in (extra or {}).items():
            val[group[n]] = v            # スイッチ。引き抵抗より強い
        driven = set()
        for ref, part, pin in self.logic:
            for name, net in pin.items():
                if "Y" in name or name[0] == "S" or name in ("COUT", "/EQ"):
                    if "unconnected" not in net:
                        g = group[net]
                        assert g not in driven and g not in val, f"{net} に出力が 2 つ"
                        driven.add(g)
        for g, v in weak.items():
            if g not in driven:
                val.setdefault(g, v)
        todo = list(self.logic)

        def get(ref, pin, name):
            if stuck and stuck[:2] == (ref, name):
                return stuck[2]
            return val[group[pin[name]]]

        while todo:
            wait, before = [], len(val)
            for item in todo:
                ref, part, pin = item
                done = True
                for outs, ins, fn in FUNCS[part]:
                    if all(group[pin[o]] in val for o in outs):
                        continue
                    try:
                        res = fn(*[get(ref, pin, i) for i in ins])
                    except KeyError:
                        done = False
                        continue
                    for o, r in zip(outs, res):
                        val[group[pin[o]]] = stuck[2] if stuck and stuck[:2] == (ref, o) else r
                if not done:
                    wait.append(item)
            assert len(val) > before, f"値が決まらない: {[r for r, _, _ in wait][:5]}"
            todo = wait
        return lambda net: val[group[net]]


def add4(*v):
    a, b, c, out = v[:4], v[4:8], v[8], []
    for x, y in zip(a, b):
        out.append(x ^ y ^ c)
        c = x & y | c & (x ^ y)
    return out + [c]


def equal(*v):
    diff = 0
    for x, y in zip(v[:8], v[8:16]):
        diff |= x ^ y
    return [(diff | v[16])]             # 一致かつ /G=L のとき L


def bus(g):
    def fn(*v):
        assert v[-1] == 0, "244 の出力が止まっている"
        return v[:1]
    return [([f"{g}Y{i}"], [f"{g}A{i}", f"/{g}G"], fn) for i in range(1, 5)]


def gates(n, ins, fn):
    return [([f"{k}Y"], [f"{k}{i}" for i in ins], fn) for k in range(1, n + 1)]


FUNCS = {
    "74HC244": bus(1) + bus(2),
    # 桁上がりの順に 1 本ずつ決めなくても、入力がそろえば一度に決まる
    "74LS283": [([*"S0 S1 S2 S3".split(), "COUT"], [f"{x}{i}" for x in "AB" for i in range(4)] + ["CIN"], add4)],
    "74LS688": [(["/EQ"], [f"{x}{i}" for x in "PQ" for i in range(8)] + ["/G"], equal)],
    "74LS86": gates(4, "AB", lambda a, b: [a ^ b]),
    "74LS08": gates(4, "AB", lambda a, b: [a & b]),
    "74LS27": gates(3, "ABC", lambda a, b, c: [ALL & ~(a | b | c)]),
    "74LS04": gates(6, "A", lambda a: [ALL & ~a]),
}


def switches(ready=(ALL, ALL), read=0):
    """A は組の番号の下位 8 bit、B は上位 8 bit。"""
    extra = {"DSP:READ_n": read}
    for k in (0, 1):
        extra |= {f"K{k + 1}:S{i}": column(i + 8 * k) for i in range(8)} | {f"K{k + 1}:READY": ready[k]}
    return extra


def expected():
    """期待する値。整数の和と範囲だけから作り、回路の式は使わない。"""
    want = defaultdict(int)
    chunks = defaultdict(lambda: bytearray(N // 8))
    signed = lambda v: v - 256 if v > 127 else v                                # noqa: E731
    for n in range(N):
        a, b = signed(n & 255), signed(n >> 8)
        y, bit = (a + b) & 255, 1 << (n & 7)
        word = signed(y) & 0xffff
        flags = {f"D{i}": word >> i & 1 for i in range(16)}
        flags |= {"OV": not -128 <= a + b <= 127, "Z": y == 0, "N": y > 127, "C": (a & 255) + (b & 255) > 255}
        for name, v in flags.items():
            if v:
                chunks[name][n >> 3] |= bit
    for name, data in chunks.items():
        want[name] = int.from_bytes(data, "little")
    return want


def main():
    out = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(tempfile.mkdtemp(prefix="stage1-"))
    out.mkdir(parents=True, exist_ok=True)
    print("KiCad", kicad("version").stdout.decode().strip(), " 記録:", out)
    sheets, bad = {}, 0
    for u in UNITS:
        copy = out / f"{u}.kicad_sch"
        shutil.copy2(HERE / copy.name, copy)
        kicad("sch", "erc", "--severity-all", "--format", "json", "--output", out / f"{u}-erc.json", copy)
        kicad("sch", "export", "netlist", "--output", out / f"{u}.net", copy)
        items = [v for s in json.loads((out / f"{u}-erc.json").read_text(encoding="utf-8"))["sheets"] for v in s["violations"]]
        kinds = defaultdict(int)
        for v in items:
            kinds[v["severity"], v["type"]] += 1
        bad += len(items)
        sheets[u] = netlist(out / f"{u}.net")
        ics = sum(p in PINS for p in sheets[u][0].values())
        print(f"{u}: ERC {len(items)} 件 {dict(kinds)}、IC {ics} 個、部品 {len(sheets[u][0])} 個、ネット {len(sheets[u][1])} 本")
        for v in items[:6]:
            print("   ", v["severity"], v["type"], [i["description"] for i in v["items"]])
    rig, want = Rig(sheets), expected()
    see = {f"D{i}": f"DSP:A{i}" for i in range(16)} | {"OV": "DSP:AOV"}
    lamp = {"C": "ADD:C", "Z": "ADD:Z", "N": "ADD:Y7", "OV": "ADD:OV"}

    def wrong(v):
        """SHOW=1 なのに値か経路 OV が違う組の数。"""
        diff = 0
        for name, net in see.items():
            diff |= v(net) ^ want[name]
        return (diff & v("DSP:SHOW")).bit_count()

    def miss(v):
        """正常な結線としての不一致。旗と許可も見る。"""
        diff = ALL & ~v("DSP:SHOW") | v("DSP:ERR")
        for name, net in (see | lamp).items():
            diff |= v(net) ^ want[name]
        return diff.bit_count()

    v = rig.run(extra=switches())
    print(f"全 {N:,} 組: 不一致 {miss(v)} 組")
    bad += miss(v)
    for a, b in ((3, 5), (100, 50), (-1, 1)):
        n = (b & 255) << 8 | a & 255
        g = lambda net: v(net) >> n & 1                                         # noqa: E731
        print(f"   {a}+{b} = 0x{sum(g(see[f'D{i}']) << i for i in range(16)):04X} C={g('ADD:C')} OV={g('DSP:AOV')} "
              f"SHOW={g('DSP:SHOW')} ERR={g('DSP:ERR')}")
    for title, kw, err in (("A の「有効」を切る", dict(ready=(0, ALL)), ALL), ("B の「有効」を切る", dict(ready=(ALL, 0)), ALL),
                           ("読取り許可を開く", dict(read=ALL), 0)):
        v = rig.run(extra=switches(**kw))
        ok = v("DSP:SHOW") == 0 and v("DSP:ERR") == err
        bad += not ok
        print(f"{title}: 数値は全組で消灯、ERR={int(err > 0)} … {'合格' if ok else '不合格'}")
    PORT = [rig.pin_net[f"DSP.J1.{p}"].split(":")[-1] for p in range(1, 27)]
    lines = [p for p in range(1, 27) if PORT[p - 1].startswith("A_")]
    assert len(lines) == 19
    for k, title in enumerate(("A の接続", "B の接続", "Y の接続")):
        for cut, label in [({(k, p)}, PORT[p - 1]) for p in lines] + [({(k, p) for p in range(1, 27)}, "全部")]:
            v = rig.run(cut=cut, extra=switches())
            w, blank = wrong(v), (ALL & ~v("DSP:SHOW")).bit_count()
            if w or label == "全部" and blank != N:
                bad += 1
                print(f"  不合格 {title} {label}: 誤り {w} 組、消灯 {blank} 組")
    print("断線: 3 接続 × 19 本の 1 本ずつと、接続ごとの全断を試験")
    bad += misplug(PORT)
    # 検査の感度。実物でもできる手順だけを並べ、正常な個体との違いが目に見えるかで判定する
    port = {n: p for p, n in enumerate(PORT, 1)}
    steps = {"全組の計算": {}, "A の「有効」を切る": dict(ready=(0, ALL)), "B の「有効」を切る": dict(ready=(ALL, 0)),
             "読取り許可を開く": dict(read=ALL)}
    steps |= {f"接続 {'ABY'[k]} の {n} を抜く": dict(cut={(k, port[f"A_{n}"])}) for n in ("P", "D8") for k in range(3)}
    seen = [*see.values(), "DSP:SHOW", "DSP:ERR", "K1:L_READY", "ADD:L_C", "ADD:L_Z", "ADD:L_Y7", "ADD:L_OV", "ADD:L_OK",
            "DSP:L_ERR", "DSP:L_SHOW"]

    def look(kw, stuck=None):
        kw = dict(kw)
        v = rig.run(cut=kw.pop("cut", ()), stuck=stuck, extra=switches(**kw))
        return [v(n) for n in seen]

    good, count, blind, total = {s: look(kw) for s, kw in steps.items()}, dict.fromkeys(steps, 0), [], 0
    for ref, part, pin in rig.logic:
        if ref.startswith("K2"):
            continue                     # K1 と同じ図
        used = {n for outs, ins, _ in FUNCS[part] if any("unconnected" not in pin[o] for o in outs) for n in outs + ins}
        for name in PINS[part]:
            for value, rail in ((0, "GND"), (ALL, "+5V")):
                if name not in used or "unconnected" in pin[name] or pin[name] == rail:
                    continue             # 使わない端子と、もともとその値に固定した端子
                total += 1
                for s, kw in steps.items():
                    try:
                        if look(kw, (ref, name, value)) != good[s]:
                            break
                    except AssertionError:
                        break            # 出力禁止
                else:
                    blind.append(f"{ref}.{name}={int(value > 0)}")
                    continue
                count[s] += 1
    print(f"感度: 使っている IC の端子を 0/1 に固定した {total} 通り。先に気づく手順ごとの数")
    for s, c in count.items():
        print(f"    {s}: {c}")
    print(f"    どの手順でも気づけない: {len(blind)}", " ".join(blind))
    print("合計の問題:", bad)
    return 1 if bad else 0


def misplug(port):
    """送信側と受信側の極の対応をずらし、受信側の OK が H になりうるか。直結の短絡も数える。"""
    name = lambda p: port[p - 1] if 1 <= p <= 26 else None                      # noqa: E731
    grid = lambda p: ((p - 1) // 2, (p - 1) % 2)                                # noqa: E731
    cases = {"180 度逆": lambda c, r: (12 - c, 1 - r)}
    for d in range(-12, 13):
        for turn in (0, 1):
            for row in (-1, 0, 1):
                if (d, turn, row) not in ((0, 0, 0), (0, 1, 0)):
                    cases[f"{'逆＋' if turn else ''}列 {d:+d}・行 {row:+d}"] = (
                        lambda c, r, d=d, t=turn, w=row: ((12 - c if t else c) + d, (1 - r if t else r) + w))
    alive, worst, bad = [], 0, 0
    for title, f in cases.items():
        ok, short = "開放", 0
        for p in range(1, 27):
            c, r = f(*grid(p))
            q = c * 2 + r + 1 if 0 <= c <= 12 and 0 <= r <= 1 else 0
            rx, tx = name(p), name(q) if q else None
            if rx == "A_OK":
                ok = tx or "開放"
            short += rx == "GND" and bool(tx) and tx.startswith("A_")
        worst = max(worst, short)
        if ok.startswith("A_"):
            alive.append(f"{title}（{ok[2:]} が来る。GND へ落ちる線 {short} 本）")
        near = title == "180 度逆" or not title.startswith("逆") and title in (
            "列 +1・行 +0", "列 -1・行 +0", "列 +0・行 +1", "列 +0・行 -1")
        bad += near and ok.startswith("A_")
    print(f"誤挿入: {len(cases)} 通りのうち、受信側の OK に信号線が当たるもの {len(alive)} 通り。GND へ落ちる線は最大 {worst} 本")
    for a in alive:
        print("   ", a)
    print(f"   180 度逆と、1 列・1 行のずれ: {'必ず ERR' if not bad else '不合格'}")
    return bad


if __name__ == "__main__":
    raise SystemExit(main())
