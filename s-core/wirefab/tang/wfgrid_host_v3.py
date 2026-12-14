#!/usr/bin/env python3
"""wfgrid_host_v3.py (ledger #1999): wfgrid_host_v2.py (left as proven) plus the PRELOADER on the card, for a gen_grid_v3.py --watch N --killable build (e.g. wfgrid_6x4_watch).
  python3 wfgrid_host_v3.py [PORT] [--n 8] [--count 300]                    the products test as v2 (every third product with a stalling sink: the data watch must not flag them)
  python3 wfgrid_host_v3.py [PORT] --preload [--times 170 245] [--cells ...]  for every cell (default all) and kill time: K arms the kill, the preloader runs the program (first run damaged if the cell is in use), runs it again, then moves it to the next placement until a run is correct; Z revives. Same lines as the simulation (wfgrid_preload_results_v1.txt): runs, class(setup/data clocks) per run
  python3 wfgrid_host_v3.py --selftest                                       no board
Results are appended to wfgrid_results.txt."""
import os, sys, datetime
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import wfgrid_host_v1 as v1, wfgrid_host_v2 as v2, wfgrid_preload_v1 as pre

class Card(v2.Card):
    def go(self, mode=0):
        r = self.ask(b"G" + bytes([mode]), 15, 10.0); assert r[0:1] == b"Q", r
        return dict(status=r[1] & 15, stalled=bool(r[1] & 16), word=int.from_bytes(r[2:6], "big"), setup=int.from_bytes(r[6:8], "big"), data=int.from_bytes(r[8:10], "big"), headers=r[10], fail=r[11], sink=r[12], total=int.from_bytes(r[13:15], "big"))

class CardBackend:
    """same interface as preload.SimBackend; kill=(cell, clocks after the run starts) is armed with K for the next run, the cell stays dead until revive()"""
    def __init__(self, card, kill=None): self.c, self.kill, self.runs, self.fixed_for = card, kill, 0, None
    def run(self, prog, x, y, mode=0):
        self.runs += 1
        for a, d in prog.fixed(): self.c.w(a, d)       # the placement may have changed: script, config and tables are written again every time (they are few words)
        for a, d in prog.per_run(x, y): self.c.w(a, d)
        if self.kill: c, at = self.kill; self.kill = None; self.c.kill(c, at)
        q = self.c.go(mode); q["ok"] = (q["status"] == 3 and not q["stalled"] and q["word"] == prog.expect(x, y)); return q

def run_preload(card, n, times, cells, out):
    def say(s): print(s, flush=True); out.append(s)
    v = card.version(); W, H = v["W"], v["H"]
    if not card.killable(): raise SystemExit("this build has no kill command: build with gen_grid_v3.py --killable --watch N")
    x, y = 0xA5, 0x6B; cells = cells or list(range(v["cells"])); tally = {}
    first = pre.Preloader(n, W, H, CardBackend(card)).pick()
    say("preloader on the card: grid %d x %d, first choice %s, kill times %s" % (W, H, first.describe(), times))
    card.revive(); q = CardBackend(card).run(first, x, y); assert q["ok"], "the program does not run without a kill: %r" % q
    say("reference run (nothing killed): setup %d data %d clocks" % (q["setup"], q["data"])); lost_all = 0
    for c in cells:
        for t in times:
            card.revive(); b = CardBackend(card, kill=(c, t)); pl = pre.Preloader(n, W, H, b); ok, steps, word = pl.go(x, y)
            how = "unharmed" if steps[0][1] == "ok" else ("LOST" if not ok else ("re-run" if len(steps) == 2 else "moved")); tally[how] = tally.get(how, 0) + 1
            say("kill cell %2d at %3d: %-8s runs %d  %s" % (c, t, how, b.runs, " ".join("%s(%d/%d)" % (s[1], s[2], s[3]) for s in steps)))
    card.revive(); q = CardBackend(card).run(first, x, y); alive = q["ok"]
    say("summary: %s; all cells revived and the first placement runs again: %s" % (", ".join("%s %d" % kv for kv in sorted(tally.items())), "yes" if alive else "NO"))
    ok = alive and "LOST" not in tally; say("RESULT: %s" % ("PASS" if ok else "FAIL")); return ok

class Model(v2.Model):
    """selftest: a software card that never kills and never stalls"""
    pass

def main():
    a = sys.argv[1:]
    def opt_int(name, d): return int(a[a.index(name) + 1]) if name in a else d
    def list_after(name):
        L = []
        if name in a:
            for x in a[a.index(name) + 1:]:
                if x.startswith("--"): break
                L.append(int(x))
        return L
    n = opt_int("--n", 8); count = opt_int("--count", 300); seed = opt_int("--seed", 1)
    opt_names = ("--n", "--count", "--seed", "--times", "--cells"); pos = []
    skip = 0
    for i, x in enumerate(a):
        if x.startswith("--") or x.lstrip("-").isdigit(): continue
        pos.append(x)
    if "--selftest" in a:
        out = []; c = Card(Model(5, 3)); ok = v2.run_products(c, n, 20, seed, dict(scale=1, sym=0, dq=0, dr=0), out)
        b = CardBackend(c); pl = pre.Preloader(n, 5, 3, b); ok2, steps, word = pl.go(0xA5, 0x6B); print("selftest preloader (nothing killed):", steps)
        ok = ok and ok2 and len(steps) == 1; print("selftest:", "PASS" if ok else "FAIL"); sys.exit(0 if ok else 1)
    card = Card(v1.Port(pos[0] if pos else "/dev/ttyUSB1")); out = ["# %s" % datetime.datetime.now().isoformat(timespec="seconds")]; v1.show_id(card)
    ok = run_preload(card, n, list_after("--times") or [170, 245], list_after("--cells"), out) if "--preload" in a else v2.run_products(card, n, count, seed, dict(scale=1, sym=0, dq=0, dr=0), out)
    with open(os.path.join(HERE, "wfgrid_results.txt"), "a") as f: f.write("\n".join(out) + "\n")
    sys.exit(0 if ok else 1)
if __name__ == "__main__": main()
