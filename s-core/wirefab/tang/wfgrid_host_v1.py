#!/usr/bin/env python3
"""wfgrid_host_v1.py (ledger #1994): PC side of the general grid (a gen_grid_v1.py build) on the Tang Nano 20K: reads the build id, loads an n-bit multiplier PROGRAM (wfgrid_prog_v1.py) into the card's RAM over serial, runs products.
  python3 wfgrid_host_v1.py [PORT] [--n 8] [--count 300] [--seed 1]    V and I, load the program, corner cases, `count` random products (every 3rd with a stalling sink, rate varied), then repeated runs of the same program
  python3 wfgrid_host_v1.py --id [PORT]                                  only the build id
  python3 wfgrid_host_v1.py --selftest                                   no board: checks framing and the program format against a small software model of the card
Serial protocol: see the header of gen_grid_v1.py. Per product the host writes the n - 1 core tables (from y) and n source words (from x), then 'G'. Results are appended to wfgrid_results.txt (keep a copy)."""
import os, sys, random, datetime
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
from wfmult_host_v2 import Port
import wfgrid_prog_v1 as wp

class Card:
    def __init__(self, p): self.p = p
    def ask(self, frame, n, timeout=5.0):
        self.p.write(frame); r = self.p.read(n, timeout)
        if len(r) != n: raise SystemExit("no (complete) answer to %r: got %r" % (frame[:1], r))
        return r
    def version(self):
        r = self.ask(b"V", 5); assert r[0:1] == b"V", r; return dict(W=r[1], H=r[2], cells=r[3], ram=r[4])
    def ident(self):
        r = self.ask(b"I", 25, 1.5)
        if r[0:1] != b"I": return None
        d = int.from_bytes(r[17:21], "big")
        return dict(name=r[1:17].rstrip(b"\0").decode("ascii", "replace"), date=("%04d-%02d-%02d" % (d // 10000, d // 100 % 100, d % 100)) if d else "none", type=r[21], W=r[22], cells=r[23], H=r[24])
    def w(self, a, d): assert self.ask(b"W" + bytes([a]) + d.to_bytes(4, "big"), 1) == b"W"
    def r(self, a): r = self.ask(b"R" + bytes([a]), 5); assert r[0:1] == b"R"; return int.from_bytes(r[1:], "big")
    def go(self, mode=0):
        r = self.ask(b"G" + bytes([mode]), 15, 10.0); assert r[0:1] == b"Q", r
        return dict(status=r[1] & 15, word=int.from_bytes(r[2:6], "big"), setup=int.from_bytes(r[6:8], "big"), data=int.from_bytes(r[8:10], "big"), headers=r[10], fail=r[11], sink=r[12], total=int.from_bytes(r[13:15], "big"))

def show_id(card):
    i = card.ident()
    if i is None: print("the card does not answer 'I' (not a grid build)"); return None
    print("build on the card: %s, built %s, %s, %d x %d = %d cells" % (i["name"], i["date"], {1: "pure multiplier", 2: "general grid"}.get(i["type"], "type %d" % i["type"]), i["W"], i["H"], i["cells"])); return i

def run(card, n, count, seed, out):
    def say(s): print(s); out.append(s)
    v = card.version(); say("V: grid %d x %d, %d cells, RAM %s" % (v["W"], v["H"], v["cells"], "block RAM" if v["ram"] else "LUT RAM"))
    prog = wp.MultProgram(n, v["W"], v["H"]); say("program: %d bit multiplier, cells used %s, sink cell %d, %d headers" % (n, prog.cells_used, prog.sink_cell, len(prog.script)))
    for a, d in prog.fixed(): card.w(a, d)
    rng = random.Random(seed); mx = (1 << n) - 1
    tests = [(0, 0), (1, 1), (mx, mx), (mx, 1), (1, mx), (1 << (n - 1), 2), (3, 5)] + [(rng.randrange(mx + 1), rng.randrange(mx + 1)) for _ in range(count)]
    bad = 0; clocks = []
    for i, (x, y) in enumerate(tests):
        for a, d in prog.per_run(x, y): card.w(a, d)
        mode = (1 | ((i // 3 % 4) << 1)) if i % 3 == 2 else 0
        q = card.go(mode); e = prog.expect(x, y); ok = (q["status"] == 3 and q["word"] == e)
        if not ok: bad += 1; say("  WRONG: %d * %d = %d expected %d, status %04b, headers %d, fail %d" % (x, y, q["word"], e, q["status"], q["headers"], q["fail"]))
        clocks.append((mode, q["setup"], q["data"]))
    say("%d products (7 corner cases + %d random; every third with a stalling sink): %s%s" % (len(tests), count, "PASS" if not bad else "FAIL", "" if not bad else ", %d wrong" % bad))
    nom = [c for c in clocks if c[0] == 0]; say("sink always ready: setup %s clocks, data %d to %d clocks" % (sorted(set(c[1] for c in nom)), min(c[2] for c in nom), max(c[2] for c in nom)))
    x, y = 0xA5 & mx, 0x6B & mx; prog_rep = []
    for a, d in prog.per_run(x, y): card.w(a, d)
    for k in range(50):
        q = card.go(0); prog_rep.append(q["word"] == prog.expect(x, y) and q["status"] == 3)
    say("same operands run 50 times in a row without reloading: %s" % ("PASS" if all(prog_rep) else "FAIL (%d wrong)" % prog_rep.count(False)))
    ok = not bad and all(prog_rep); say("RESULT: %s" % ("PASS" if ok else "FAIL")); return ok

class Model:
    """software card for --selftest: RAM as a list; G decodes x and y from the program words"""
    def __init__(self, W=5, H=3): self.W, self.H = W, H; self.m = [0] * 256; self.buf = b""; self.out = b""
    def write(self, b):
        self.buf += b; c = self.buf[:1]; need = {b"V": 1, b"I": 1, b"W": 6, b"R": 2, b"G": 2}.get(c, 1)
        if len(self.buf) < need: return
        f, self.buf = self.buf[:need], self.buf[need:]
        if c == b"V": self.out += b"V" + bytes([self.W, self.H, self.W * self.H, 1])
        elif c == b"I": self.out += b"I" + b"model".ljust(16, b"\0") + (20261214).to_bytes(4, "big") + bytes([2, self.W, self.W * self.H, self.H])
        elif c == b"W": self.m[f[1]] = int.from_bytes(f[2:6], "big"); self.out += b"W"
        elif c == b"R": self.out += b"R" + self.m[f[1]].to_bytes(4, "big")
        elif c == b"G":
            N = (self.m[0xC0] & 63) + 1; n = N // 2; script = []
            for i in range(64):
                script.append(self.m[i])
                if self.m[i] >> 31: break
            src = {}; core = {}
            for h, e in enumerate(script):
                role = (e >> 16) & 3
                if role == 0: src[(e >> 8) & 255] = h
            cells0 = [(e >> 8) & 255 for e in script if ((e >> 16) & 3) == 0]; cores = []
            for e in script:
                if ((e >> 18) & 7) == 3 and (e & 255) not in cores: cores.append(e & 255)
            xs = [self.m[0x80 + c] for c in dict.fromkeys(cells0)]; x = xs[0] if xs else 0
            ys = {}
            t0 = self.m[0x40 + cores[0]]; y = ((t0 >> 4) & 1) | (((t0 >> 2) & 1) << 1)
            for c, cell in enumerate(cores[1:], 1): y |= ((self.m[0x40 + cell] >> 2) & 1) << (c + 1)
            prod = (x * y) & ((1 << N) - 1)
            sink = [e & 255 for e in script if ((e >> 18) & 7) == 2][0]
            self.out += b"Q" + bytes([3]) + prod.to_bytes(4, "big") + (123).to_bytes(2, "big") + (46).to_bytes(2, "big") + bytes([len(script), 0, sink]) + (261).to_bytes(2, "big")
    def read(self, n, timeout): r, self.out = self.out[:n], self.out[n:]; return r

def main():
    a = sys.argv[1:]
    n = int(a[a.index("--n") + 1]) if "--n" in a else 8; count = int(a[a.index("--count") + 1]) if "--count" in a else 300; seed = int(a[a.index("--seed") + 1]) if "--seed" in a else 1
    pos = [x for i, x in enumerate(a) if not x.startswith("--") and (i == 0 or a[i - 1] not in ("--n", "--count", "--seed"))]
    if "--selftest" in a:
        out = []; c = Card(Model()); show_id(c); ok = run(c, n, 40, seed, out); print("selftest:", "PASS" if ok else "FAIL"); sys.exit(0 if ok else 1)
    port = Port(pos[0] if pos else "/dev/ttyUSB1"); card = Card(port)
    if "--id" in a: show_id(card); return
    out = ["# %s" % datetime.datetime.now().isoformat(timespec="seconds")]; show_id(card); ok = run(card, n, count, seed, out)
    with open(os.path.join(HERE, "wfgrid_results.txt"), "a") as f: f.write("\n".join(out) + "\n")
    sys.exit(0 if ok else 1)
if __name__ == "__main__": main()
