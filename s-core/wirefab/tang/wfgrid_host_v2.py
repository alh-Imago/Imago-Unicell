#!/usr/bin/env python3
"""wfgrid_host_v2.py (ledger #1997): wfgrid_host_v1.py (left as proven) plus PLACEMENT options and the FAIL-OVER test on the card.
  python3 wfgrid_host_v2.py [PORT] [--n 8] [--count 300] [--scale 2] [--sym S] [--shift DQ DR]    as v1, with the multiplier placed as wfgrid_prog_v2.PlacedMult (--scale 2 = roles two cells apart, for a grid of wire cells)
  python3 wfgrid_host_v2.py [PORT] --failover [--scale 2] [--times 200 262] [--cells 10 19 29]      needs a --killable build: for each cell (default: every cell that has no role) and each time, K arms the kill (the cell stops
          answering `time` clocks after the next run starts), G runs (first run), G runs again with the cell dead (second run: the route is set up again round it), Z revives everything
  python3 wfgrid_host_v2.py --selftest                                                               no board
Results are appended to wfgrid_results.txt."""
import os, sys, random, datetime
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import wfgrid_host_v1 as v1
import wfgrid_prog_v2 as p2

class Card(v1.Card):
    def kill(self, cell, delay):
        r = self.ask(b"K" + (1 << cell).to_bytes(8, "big") + delay.to_bytes(2, "big"), 1, 1.5); assert r == b"K", r
    def revive(self):
        r = self.ask(b"Z", 1, 1.5); assert r == b"Z", r
    def killable(self):
        self.p.write(b"Z"); return self.p.read(1, 1.0) == b"Z"

def placed(v, n, opt):
    return p2.PlacedMult(n, v["W"], v["H"], opt.get("sym", 0), opt.get("dq", 0), opt.get("dr", 0), scale=opt.get("scale", 1))

def run_products(card, n, count, seed, opt, out):
    def say(s): print(s); out.append(s)
    v = card.version(); prog = placed(v, n, opt); say("V: grid %d x %d, %d cells, RAM %s" % (v["W"], v["H"], v["cells"], "block RAM" if v["ram"] else "LUT RAM")); say("program: %d bit multiplier, %s" % (n, prog.describe()))
    for a, d in prog.fixed(): card.w(a, d)
    rng = random.Random(seed); mx = (1 << n) - 1
    tests = [(0, 0), (1, 1), (mx, mx), (mx, 1), (1, mx), (1 << (n - 1), 2), (3, 5)] + [(rng.randrange(mx + 1), rng.randrange(mx + 1)) for _ in range(count)]
    bad = 0; clocks = []
    for i, (x, y) in enumerate(tests):
        for a, d in prog.per_run(x, y): card.w(a, d)
        mode = (1 | ((i // 3 % 4) << 1)) if i % 3 == 2 else 0
        q = card.go(mode); e = prog.expect(x, y)
        if not (q["status"] == 3 and q["word"] == e): bad += 1; say("  WRONG: %d * %d = %d expected %d, status %04b, headers %d, fail %d" % (x, y, q["word"], e, q["status"], q["headers"], q["fail"]))
        clocks.append((mode, q["setup"], q["data"]))
    say("%d products: %s%s" % (len(tests), "PASS" if not bad else "FAIL", "" if not bad else ", %d wrong" % bad))
    nom = [c for c in clocks if c[0] == 0]; say("sink always ready: setup %s clocks, data %d to %d clocks" % (sorted(set(c[1] for c in nom)), min(c[2] for c in nom), max(c[2] for c in nom)))
    say("RESULT: %s" % ("PASS" if not bad else "FAIL")); return not bad

def run_failover(card, n, opt, times, cells, out):
    def say(s): print(s); out.append(s)
    v = card.version(); prog = placed(v, n, opt)
    if not card.killable(): raise SystemExit("this build has no kill command: build the grid with gen_grid_v2.py --killable")
    say("fail-over test: grid %d x %d, %s" % (v["W"], v["H"], prog.describe()))
    mx = (1 << n) - 1; x, y = 0xA5 & mx, 0x6B & mx; used = set(prog.cells_used); cells = cells or [c for c in range(v["cells"]) if c not in used]
    for a, d in prog.fixed(): card.w(a, d)
    for a, d in prog.per_run(x, y): card.w(a, d)
    e = prog.expect(x, y); hit = saved = lost = 0
    q0 = card.go(0); assert q0["status"] == 3 and q0["word"] == e, "the program does not run without a kill: %r" % q0
    say("reference run (nothing killed): setup %d data %d clocks" % (q0["setup"], q0["data"]))
    for c in cells:
        for t in times:
            card.revive(); card.kill(c, t); a = card.go(0); b = card.go(0); card.revive()
            ok_a = a["status"] == 3 and a["word"] == e; ok_b = b["status"] == 3 and b["word"] == e
            if not ok_a: hit += 1; saved += ok_b; lost += (not ok_b)
            say("kill cell %2d at %3d: first run %-22s second run %s" % (c, t, "ok (not in use)" if ok_a else "DAMAGED status %d" % a["status"], ("ok, setup %d data %d" % (b["setup"], b["data"])) if ok_b else "FAILED status %d fail %d" % (b["status"], b["fail"])))
    c3 = card.go(0); alive = c3["status"] == 3 and c3["word"] == e
    say("kills that damaged the first run: %d; re-established correctly on the second run: %d; not recoverable: %d; all cells revived and the program runs again: %s" % (hit, saved, lost, "yes" if alive else "NO"))
    say("RESULT: %s" % ("PASS (measurement complete)" if alive else "FAIL")); return alive

class Model(v1.Model):
    """selftest model: understands K and Z (never kills anything)"""
    def write(self, b):
        if b[:1] == b"Z": self.out += b"Z"; return
        if b[:1] == b"K": self.out += b"K"; return
        super().write(b)

def main():
    a = sys.argv[1:]
    def opt_int(name, d): return int(a[a.index(name) + 1]) if name in a else d
    n = opt_int("--n", 8); count = opt_int("--count", 300); seed = opt_int("--seed", 1)
    opt = dict(scale=opt_int("--scale", 1), sym=opt_int("--sym", 0), dq=int(a[a.index("--shift") + 1]) if "--shift" in a else 0, dr=int(a[a.index("--shift") + 2]) if "--shift" in a else 0)
    def list_after(name):
        if name not in a: return []
        L = []
        for x in a[a.index(name) + 1:]:
            if x.startswith("--"): break
            L.append(int(x))
        return L
    times = list_after("--times") or [200, 262]; cells = list_after("--cells")
    opt_names = ("--n", "--count", "--seed", "--scale", "--sym", "--shift", "--times", "--cells")
    pos = [x for i, x in enumerate(a) if not x.startswith("--") and not any(a[j] in opt_names for j in range(max(0, i - 2), i) if a[j].startswith("--") and a[j] in opt_names)]
    if "--selftest" in a:
        out = []; c = Card(Model(5, 3)); ok = run_products(c, n, 20, seed, dict(opt, scale=1), out); print("selftest:", "PASS" if ok else "FAIL"); sys.exit(0 if ok else 1)
    card = Card(v1.Port(pos[0] if pos else "/dev/ttyUSB1")); out = ["# %s" % datetime.datetime.now().isoformat(timespec="seconds")]; v1.show_id(card)
    ok = run_failover(card, n, opt, times, cells, out) if "--failover" in a else run_products(card, n, count, seed, opt, out)
    with open(os.path.join(HERE, "wfgrid_results.txt"), "a") as f: f.write("\n".join(out) + "\n")
    sys.exit(0 if ok else 1)
if __name__ == "__main__": main()
