#!/usr/bin/env python3
"""plugboard_exp_v1.py (ledger #2002, MODEL ONLY): the plugboard switch idea (Alan, 14 Dec 2026): the edge cells of a grid are PINS, each connection is a source at one pin and a sink at another, set up one after another and then HELD (a standing route, like a patch lead on a plugboard).
For a W x H grid (the Python model wirefab_v8 with flow_exp_v1's loader pattern: one header at a time, locked paths held, one try per header) it asks: how many random pin-to-pin connections can be set up before one is refused, how long does each setup take, how long are the paths.
  python3 plugboard_exp_v1.py [--grid 8 12] [--layers 1 2] [--seeds 20] [--space 1]     --space 2 = pins on every second edge cell (the cells between stay free for through routes)
Output per grid and layers: the number of connections set up in a row before the first refusal (mean, min, max over seeds), the success rate of the k-th connection, mean setup clocks and path length. Nothing is compared with a switch chip or any other device."""
import argparse, random, statistics, time
from wirefab_v8 import Fabric, SourceNode, SinkNode

class LFab(Fabric):
    def __init__(self, W, H, seed, layers=1):
        super().__init__(W, H, seed=seed, detect='quiet', max_attempts=1, rollback_after=10**9, layers=layers)
        self.hold = True; self.active = []
    def _ready(self, r, t):
        if not self.hold: super()._ready(r, t)
    def step(self):
        t = self.t
        for r in self.active:
            s = r.state
            if s == 'wait':
                if t >= r.start and not r.clear: self._begin(r, t)
            elif s == 'scout': self._scout(r, t)
            elif s == 'back': self._back(r, t)
        for r in self.active:
            if r.clear: self._clear(r)
        self.active = [r for r in self.active if r.state in ('wait', 'scout', 'back') or r.clear]
        self.t += 1

def pins(W, H, space):
    P = [(q, 0) for q in range(W)] + [(W - 1, r) for r in range(1, H)] + [(q, H - 1) for q in range(W - 2, -1, -1)] + [(0, r) for r in range(H - 2, 0, -1)]
    return P[::space]

lost = [0]
def one(W, H, layers, seed, space, keep=None):
    rnd = random.Random(seed); fab = LFab(W, H, seed, layers); P = pins(W, H, space); rnd.shuffle(P)
    res = []; gone = set()   # gone = pins that an earlier path runs through
    res = []   # per connection: (ok, setup clocks, path length)
    for k in range(len(P) // 2):
        busy = lambda pin: fab.lock[fab.g.cell(*pin)] != -1 or fab.is_node[fab.g.cell(*pin)]
        free_pins = [x for x in P[2 * k:] if not busy(x)]      # a pin that an earlier path runs through is lost: it is skipped and counted
        gone.update(x for x in P[2 * k:] if x not in free_pins)
        if len(free_pins) < 2: break
        a, b = free_pins[0], free_pins[1]; P[2 * k:] = [x for x in P[2 * k:] if x not in (a, b)]; P[2 * k:2 * k] = [a, b]
        s = fab.add_node(SourceNode(fab.g.cell(*a), [0], 's%d' % k)); d = fab.add_node(SinkNode(fab.g.cell(*b), 'd%d' % k))
        t0 = fab.t; r = fab.add_edge(s, d, 'a', start=fab.t, group='c%d' % k); fab.active.append(r)
        while r.state not in ('ready', 'gaveup') or r.clear: fab.step()
        ok = (r.state == 'ready'); res.append((ok, fab.t - t0, len(r.path) if ok else 0))
        if keep is not None: keep.append((a, b, ok, [((c % (W * H)) % W, (c % (W * H)) // W) for c in r.path] if ok else []))
        if not ok:
            while fab.active: fab.step()
            res.append(None); break
    lost[0] += len(gone)
    return res

if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument('--grid', type=int, nargs='+', default=[8, 12]); ap.add_argument('--layers', type=int, nargs='+', default=[1, 2])
    ap.add_argument('--seeds', type=int, default=20); ap.add_argument('--space', type=int, default=1); a = ap.parse_args()
    for g in a.grid:
        for L in a.layers:
            lost[0] = 0; t0 = time.time(); npins = len(pins(g, g, a.space)); first = []; clk = []; ln = []; att = {}
            for s in range(a.seeds):
                R = one(g, g, L, 1000 + s, a.space); n_ok = 0
                for x in R:
                    if x is None: break
                    ok, c, p = x; k = n_ok + 1; att.setdefault(k, [0, 0]); att[k][1] += 1
                    if ok: att[k][0] += 1; n_ok += 1; clk.append(c); ln.append(p)
                first.append(n_ok)
            print("grid %d x %d, layers %d, %d pins (%d possible connections), %d seeds: set up before the first refusal: mean %.1f, min %d, max %d; setup clocks mean %.0f; path length mean %.1f; pins that a held path ran through (summed over seeds): %d; %.0f s" % (g, g, L, npins, npins // 2, a.seeds, statistics.mean(first), min(first), max(first), statistics.mean(clk) if clk else 0, statistics.mean(ln) if ln else 0, lost[0], time.time() - t0), flush=True)
            print("   success rate of the k-th connection (given the earlier ones held): " + " ".join("%d:%d%%" % (k, 100 * v[0] // v[1]) for k, v in sorted(att.items()) if v[1] >= 3), flush=True)
