#!/usr/bin/env python3
"""wfgrid_preload_v2.py (ledger #2008): wfgrid_preload_v1.py (left as is) whose kill matrix runs on multi-lock cells (--locks A,B --cellv 9, wfgrid_sim_v3). Was wfgrid_preload_v1.py (ledger #1999): the PRELOADER for the general grid: places a multiplier program on the grid, runs it, and when the run stalls or cannot lock it sets it up again, then moves it, until a placement works.
It needs a design with the data watch (gen_grid_v3.py --watch N) so that a stall is flagged within N clocks instead of after the 4000 clock timeout.

What the hardware already does by itself: the scout wave cannot enter a cell that does not answer, so a dead cell that is not one of the program's roles is routed round when the run is simply started again. What it cannot do: replace a dead ROLE cell (a core, a source or the sink), or a core that is left with fewer than three live neighbours. For those the preloader moves the program.

Loop (one `go`):
  1. take the best candidate placement (all_placements of wfgrid_prog_v2, cheapest first: sum of hex distances over the script's source->destination pairs; cells suspected from earlier failures last)
  2. run it. ok -> done.
  3. not ok -> run the SAME placement once more (the wave now finds its way round a dead cell that is not a role)  ok -> done ('re-run')
  4. still not ok -> the placement is bad: its role cells become suspects (the pair of the header that failed to lock counts three times; a stall or a wrong word counts every role once), a cell that took part in a run that worked is cleared again; go to 1 with the next candidate.
The preloader does not know which cell died: it only has what the grid reports (status, which header failed to lock, stall flag) and learns by elimination. A per-cell activity flag that would name the dead cell is not built (open item).
Backends: SimBackend (below; the card's own simulation with dead cells and a kill during a run) and, later, the serial card. Both give run(prog, x, y, mode) -> result dict (status, stalled, word, setup, data, headers, fail, sink, total)."""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import wfgrid_prog_v2 as p2

def hexdist(a, b):
    dq, dr = a[0] - b[0], a[1] - b[1]; return (abs(dq) + abs(dr) + abs(dq + dr)) // 2

def cost(prog):
    """sum of the hex distances over the script's source->destination pairs (a cheap guess for how long the paths are)"""
    c = 0; W = prog.W
    for e in prog.script:
        dst, src = e & 255, (e >> 8) & 255
        c += hexdist((src % W, src // W), (dst % W, dst // W))
    return c

def classify(q):
    if q['ok']: return 'ok'
    if not (q['status'] & 1): return 'nolock'     # a header did not lock (q['fail'] = which); checked first: the engine goes on to the data phase after a failed header and the data watch then trips as well
    if q['stalled']: return 'stall'
    if q['status'] & 8: return 'timeout'
    return 'wrong'

class SimBackend:
    """runs on a simulated design (wfgrid_sim_v2.Design). dead = cells that never answer; kill = (cell, clocks after the run starts): that cell dies during the next run and stays dead after it."""
    def __init__(self, design, dead=0, kill=None):
        self.d, self.dead, self.kill, self.runs = design, dead, kill, 0
    def run(self, prog, x, y, mode=0):
        self.runs += 1
        if self.kill:
            c, at = self.kill; self.kill = None
            q = self.d.run_kill(prog, x, y, c, at, dead=self.dead, mode=mode); self.dead |= 1 << c
        else: q = self.d.run(prog, [(x, y)], dead=self.dead, mode=mode)[0]
        return q

class Preloader:
    def __init__(self, n, W, H, backend, kinds=None, blocked=(), max_runs=40):
        self.n, self.W, self.H, self.b, self.kinds, self.max_runs = n, W, H, backend, kinds, max_runs
        self.cands = [p for s, dq, dr, p in p2.all_placements(n, W, H, kinds, blocked)]
        self.cands.sort(key=cost); self.sus = {}; self.cleared = set(); self.bad = set()
    def roles(self, p): return set(p.cells_used)
    def score(self, p): return sum(self.sus.get(c, 0) for c in self.roles(p) if c not in self.cleared)
    def pick(self):
        left = [p for i, p in enumerate(self.cands) if i not in self.bad]
        return min(left, key=lambda p: (self.score(p), cost(p))) if left else None
    def blame(self, p, q, kind):
        for c in self.roles(p):
            if c not in self.cleared: self.sus[c] = self.sus.get(c, 0) + 1
        if kind == 'nolock' and 0 <= q['fail'] < len(p.script):
            e = p.script[q['fail']]
            for c in (e & 255, (e >> 8) & 255):
                if c not in self.cleared: self.sus[c] = self.sus.get(c, 0) + 2
    def go(self, x, y, mode=0):
        """returns (ok, steps, product word): steps = [(placement text, class of the run, setup, data, total clocks)]"""
        steps = []
        while self.b.runs < self.max_runs:
            p = self.pick()
            if p is None: return False, steps, None
            for attempt in (0, 1):
                q = self.b.run(p, x, y, mode); k = classify(q)
                steps.append((p.describe() + ("" if attempt == 0 else " (again)"), k, q['setup'], q['data'], q['total']))
                if k == 'ok':
                    self.cleared |= self.roles(p); return True, steps, q['word']
                if attempt == 0: self.blame_first = (q, k)
            self.blame(p, q, k); self.bad.add(self.cands.index(p))
        return False, steps, None

if __name__ == "__main__":
    import argparse, time, random
    import wfgrid_sim_v3 as sim
    ap = argparse.ArgumentParser(description="fail-over of the multiplier on a simulated grid: for every cell and kill time, run (first run damaged), then let the preloader recover")
    ap.add_argument('--w', type=int, default=6); ap.add_argument('--h', type=int, default=4); ap.add_argument('--n', type=int, default=8)
    ap.add_argument('--watch', type=int, default=40); ap.add_argument('--times', type=int, nargs='+', default=[60, 100, 140, 160])
    ap.add_argument('--locks', default='1,1'); ap.add_argument('--cellv', type=int, default=9); ap.add_argument('--kinds', default=None, help='cell kinds of the design, one of F W I C per cell (default all F)'); ap.add_argument('--cells', type=int, nargs='*'); ap.add_argument('--dead', type=lambda s: int(s, 16), default=0, help='cells dead from the start (hex mask)')
    a = ap.parse_args()
    W, H, n = a.w, a.h, a.n; d = sim.Design(W, H, kinds=a.kinds, watch=a.watch, locks=tuple(int(v) for v in a.locks.split(',')), cellv=a.cellv); x, y = 0xA5, 0x6B
    cells = a.cells if a.cells else list(range(W * H)); t0 = time.time(); tally = {}
    P0 = Preloader(n, W, H, SimBackend(d)); first = P0.pick()
    print("grid %d x %d, %d placements allowed, first choice %s; watch %d; kill times %s" % (W, H, len(P0.cands), first.describe(), a.watch, a.times), flush=True)
    for c in cells:
        for t in a.times:
            b = SimBackend(d, dead=a.dead, kill=(c, t)); pl = Preloader(n, W, H, b)
            ok, steps, word = pl.go(x, y)
            first_k = steps[0][1]
            if first_k == 'ok': how = 'unharmed'
            elif not ok: how = 'LOST'
            elif len(steps) == 2: how = 're-run'
            else: how = 'moved'
            tally[how] = tally.get(how, 0) + 1
            print("kill cell %2d at %3d: %-8s runs %d  %s%s" % (c, t, how, b.runs, " ".join("%s(%d/%d)" % (s[1], s[2], s[3]) for s in steps), "" if ok and word == first.expect(x, y) else "   <<< WRONG PRODUCT" if ok else ""), flush=True)
    print("summary:", ", ".join("%s %d" % kv for kv in sorted(tally.items())), "; %.0f s" % (time.time() - t0))
