#!/usr/bin/env python3
"""flow_exp_v1.py - the pre-loader flow on a large grid with many circuits (model only; ledger #1954).

Circuits (A+B)^C arrive one after another on one big %d-layer grid (default 40 x 40) that already holds the earlier circuits' locked
paths. For each circuit the four I/O nodes A, B, C and S are PINNED to free cells (the outside world decides where memory sits); the
loader must choose the compute cells F1, F2 and the order of the five headers. RTL rules (one try per header, sink on face 3, touching
nodes need no wires). Four ways to choose:
  hand    : F1 at the free cell nearest the middle of A and B, F2 nearest the middle of F1, C and S; order 01234; one try (what I do by hand)
  random  : F1, F2 random free cells near the pins, random order; one try
  search  : the pre-loader tries up to T (F1, F2, order) candidates as dry runs in the model, keeps the first that routes
  library : the pre-loader asks the stored-solution library (Aether-style web_score over the pair features of the four pinned nodes), takes
            the nearest stored solutions, moves them so A coincides, tries their F1/F2 with their stored good orders as dry runs, then falls back
            to search. A dry run here is the model run itself; on the card the same state would be rebuilt by the real loader (model == RTL on 7 of 7 placements).
After every circuit is loaded the data is streamed and every sink checked. Usage: python3 flow_exp_v1.py [--grid 40] [--k 30 60 90] [--seeds 3]"""
import argparse, json, os, random, time
from wirefab_v8 import Fabric, SourceNode, SinkNode, FuncNode, opp
from compare_model_v2 import EDGES
from ratio_exp_v3 import add_f, xor_f, bits, val, NB
from solution_library_v1 import features, key, web_score, load
here = os.path.dirname(os.path.abspath(__file__))

class LFab(Fabric):
    """Fabric that loads circuits and holds every locked path until release(); only the headers being set up are stepped."""
    def __init__(self, W, H, seed, layers=1):
        super().__init__(W, H, seed=seed, detect='quiet', max_attempts=1, rollback_after=10**9, layers=layers)
        self.hold = True; self.active = []
    def _ready(self, r, t):
        if not self.hold: super()._ready(r, t)
    def step(self):
        if not self.hold: return super().step()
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

def free(fab, c): return fab.lock[c] == -1 and not fab.is_node[c] and all(fab.mark_id[c] == -1 for _ in (0,))

def try_circuit(fab, pos, order, tag):
    """Dry run: add the six nodes and set up the headers in `order` one at a time. Success keeps everything; failure undoes it. Returns (ok, circuit)."""
    c = lambda k: fab.g.cell(*pos[k]); nd = {}; made = []
    for k in 'ABC': nd[k] = fab.add_node(SourceNode(c(k), [0], k)); made.append(nd[k])
    nd['F1'] = fab.add_node(FuncNode(c('F1'), add_f, 'F1')); nd['F2'] = fab.add_node(FuncNode(c('F2'), xor_f, 'F2'))
    nd['S'] = fab.add_node(SinkNode(c('S'), 'S')); nd['S'].port_face = {'a': 3}; made += [nd['F1'], nd['F2'], nd['S']]
    reqs = []; ok = True
    for h in order:
        s, d, p = EDGES[int(h)]
        if d != 'S' and c(d) in fab.g.nb[c(s)]: continue
        r = fab.add_edge(nd[s], nd[d], p, start=fab.t, group='%s' % tag); reqs.append(r); fab.active.append(r)
        while r.state not in ('ready', 'gaveup') or r.clear: fab.step()
        if r.state == 'gaveup': ok = False; break
    if ok: return True, (nd, reqs)
    for r in reqs:
        if r.state == 'ready':
            for v in r.path: fab._release(v)
        r.state = 'gaveup'
    while any(r.clear for r in reqs) or fab.active: fab.step()
    for n in made:
        fab.is_node[n.cell] = False; fab.node_at.pop(n.cell, None); fab.nodes.remove(n)
    return False, None

def ok_nodes(fab, cells):
    return len(set(cells)) == len(cells) and all(0 <= q < fab.g.W and 0 <= r < fab.g.H and free(fab, fab.g.cell(q, r)) for q, r in cells)

def near_free(fab, target, taken, rad=6):
    best = None
    for dq in range(-rad, rad + 1):
        for dr in range(-rad, rad + 1):
            q, r = int(round(target[0])) + dq, int(round(target[1])) + dr
            if (q, r) in taken or not (0 <= q < fab.g.W and 0 <= r < fab.g.H) or not free(fab, fab.g.cell(q, r)): continue
            d = fab.g.dist(fab.g.cell(q, r), fab.g.cell(max(0, min(fab.g.W - 1, int(round(target[0])))), max(0, min(fab.g.H - 1, int(round(target[1]))))))
            if best is None or d < best[0]: best = (d, (q, r))
    return best[1] if best else None

def sink_ok(fab, S):
    return S[0] >= 1 and free(fab, fab.g.cell(S[0] - 1, S[1]))

RAD = 8
def pins_for(fab, rnd, W, H):
    for _ in range(500):
        cq, cr = rnd.randrange(W), rnd.randrange(H); cand = [(q, r) for q in range(max(0, cq - RAD), min(W, cq + RAD + 1)) for r in range(max(0, cr - RAD), min(H, cr + RAD + 1))
                                                       if fab.g.dist(fab.g.cell(q, r), fab.g.cell(cq, cr)) <= RAD and free(fab, fab.g.cell(q, r))]
        if len(cand) < 12: continue
        a = rnd.sample(cand, 4)
        if sink_ok(fab, a[3]) and (a[3][0] - 1, a[3][1]) not in a: return dict(zip('ABCS', a))
    return None

ORD = ["".join(p) for p in __import__('itertools').permutations("01234")]
LIB = load()["entries"]
def lib_candidates(pins, K=10):
    """Aether-style: rank stored solutions by log-likelihood of the pair features among the four pinned nodes; move each so that A coincides."""
    q = [key(f) for f in features({**pins, 'F1': pins['A'], 'F2': pins['A']}) if all(n in 'ABCS' for n in f[0].split('>'))]
    # features() needs six nodes; the pairs that involve F1/F2 are dropped above
    res = []
    for e in LIB:
        web = {k: [1, 0] for k in e["feats"]}; res.append((web_score(web, q, 24), e))
    res.sort(key=lambda x: -x[0]); out = []
    for _, e in res[:K]:
        dq, dr = pins['A'][0] - e['pos']['A'][0], pins['A'][1] - e['pos']['A'][1]
        f = {k: (e['pos'][k][0] + dq, e['pos'][k][1] + dr) for k in ('F1', 'F2')}
        orders = [e['best_order']] + [o for o in e['good'] if o != e['best_order']][:5]
        out.append((f, orders))
    return out

def load_circuit(fab, pins, method, rnd, T, tag):
    """Returns (circuit or None, number of dry runs)."""
    trials = 0
    def attempt(F1, F2, order):
        nonlocal trials
        cells = [pins[k] for k in 'ABCS'] + [F1, F2]
        if F1 is None or F2 is None or not ok_nodes(fab, cells): return None
        P = {**pins, 'F1': F1, 'F2': F2}      # the model has no direct hand-over between touching nodes (the RTL has), so such candidates are skipped for every method
        if any(fab.g.cell(*P[b]) in fab.g.nb[fab.g.cell(*P[a])] for a, b, _ in ((EDGES[i][0], EDGES[i][1], 0) for i in range(5))): return None
        trials += 1
        ok, circ = try_circuit(fab, {**pins, 'F1': F1, 'F2': F2}, order, '%s_%d' % (tag, trials))
        return circ if ok else None
    mid = lambda *p: (sum(x[0] for x in p) / len(p), sum(x[1] for x in p) / len(p))
    taken = set(pins.values())
    def random_F():
        c = mid(*[pins[k] for k in 'ABCS']); F1 = near_free(fab, (c[0] + rnd.randint(-3, 3), c[1] + rnd.randint(-3, 3)), taken, 4)
        F2 = near_free(fab, (c[0] + rnd.randint(-3, 3), c[1] + rnd.randint(-3, 3)), taken | ({F1} if F1 else set()), 4); return F1, F2
    if method == 'hand':
        F1 = near_free(fab, mid(pins['A'], pins['B']), taken); F2 = near_free(fab, mid(F1 or pins['A'], pins['C'], pins['S']), taken | {F1})
        return attempt(F1, F2, '01234'), trials
    if method == 'random':
        F1, F2 = random_F(); return attempt(F1, F2, rnd.choice(ORD)), trials
    if method == 'library':
        for f, orders in lib_candidates(pins):
            for o in orders:
                c = attempt(f['F1'], f['F2'], o)
                if c: return c, trials
                if trials >= T // 2: break
            if trials >= T // 2: break
    while trials < T:                                        # search (and the library's fall-back)
        F1, F2 = random_F(); c = attempt(F1, F2, rnd.choice(ORD))
        if c: return c, trials
        if F1 is None or F2 is None: trials += 1
    return None, trials

def run(W, K, method, seed, T=40, layers=1):
    rnd = random.Random(seed); fab = LFab(W, W, seed, layers); circuits = []; trials = []; t0 = time.time(); nopin = 0; vals = []
    for i in range(K):
        pins = pins_for(fab, rnd, W, W)
        if pins is None: nopin += 1; continue
        c, n = load_circuit(fab, pins, method, rnd, T, 'c%d' % i); trials.append(n)
        if c: circuits.append((c, [rnd.getrandbits(NB) for _ in range(3)]))
    wall = time.time() - t0
    # stream every loaded circuit and check it
    for ((nd, reqs), v) in circuits:
        for k, x in zip('ABC', v): nd[k].bits = bits(x, NB + 1); nd[k].i = 0
    locked = fab.nlock
    fab.hold = False; fab.run(max_ticks=fab.t + 20000)
    good = sum(1 for ((nd, reqs), v) in circuits if val(nd['S'].recv) == ((v[0] + v[1]) ^ v[2]) & ((1 << (NB + 1)) - 1))
    return dict(loaded=len(circuits), correct=good, asked=K - nopin, dry_runs=sum(trials), wall=wall, cells_locked=locked)

def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--grid", type=int, default=40); ap.add_argument("--k", type=int, nargs="*", default=[30, 60, 90])
    ap.add_argument("--seeds", type=int, default=3); ap.add_argument("--T", type=int, default=40); ap.add_argument("--tag", default=""); ap.add_argument("--rad", type=int, default=8); ap.add_argument("--layers", type=int, default=1); ap.add_argument("--methods", nargs="*", default=['hand', 'random', 'search', 'library']); x = ap.parse_args(); global RAD; RAD = x.rad
    out = ["pre-loader flow, %d x %d %d-layer grid, circuits (A+B)^C arrive one by one, I/O pinned within radius %d, %d seeds, up to %d dry runs per circuit; model only" % (x.grid, x.grid, x.layers, x.rad, x.seeds, x.T),
           "%-8s %-4s | circuits loaded (of asked) | streamed correct | dry runs per circuit | wall s per circuit | cells locked" % ("method", "K")]
    for K in x.k:
        for m in x.methods:
            rs = [run(x.grid, K, m, s, x.T, x.layers) for s in range(x.seeds)]; L = sum(r['loaded'] for r in rs); A = sum(r['asked'] for r in rs)
            out.append("%-8s %-4d | %4d of %4d (%5.1f%%)       | %4d              | %5.1f                | %5.2f               | %d" % (
                m, K, L, A, 100.0 * L / A, sum(r['correct'] for r in rs), sum(r['dry_runs'] for r in rs) / max(1, A), sum(r['wall'] for r in rs) / max(1, A), sum(r['cells_locked'] for r in rs) // len(rs)))
            print(out[-1], flush=True)
    open(os.path.join(here, "flow_results_v1_%d%s.txt" % (x.grid, x.tag)), "w").write("\n".join(out) + "\n")
if __name__ == "__main__": main()
