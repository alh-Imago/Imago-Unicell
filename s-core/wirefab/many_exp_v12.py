#!/usr/bin/env python3
"""many_exp_v11.py - many_exp_v10 on wirefab_v11 plus the module switch NODEB (nodes on bank A only, ledger #1977; False = many_exp_v10 exactly). Was many_exp_v10.py - many_exp_v9 with TOUCHING allowed (ledger #1971, --touch 1, default): nodes may sit in touching cells and the edge between them is a zero-cell DIRECT hand-over (wirefab_v10, tested in RTL: rtl_results_v9.txt); the placer no longer keeps connected nodes apart, relay cells step 1 cell instead of 2, and attempt9 no longer rejects touching edges. --touch 0 gives many_exp_v9 behaviour (separation, no direct). Was many_exp_v9.py - many_exp_v8 plus a simple OPTIMISER (ledger #1970): per program NCAND (default 8) candidate placements are generated and the one with the smallest total edge length (sum of hex distances) is routed first; if it fails to route the next best is tried, and so on (v8 routed the first placement found). Placement/routing otherwise unchanged. Was many_exp_v8.py - many_exp_v7 with a BETTER PLACER (ledger #1969): the search radius widens (5, 9, 14 cells) when no free cell is found, and the relay cells of the chain are spaced at least 2 cells apart along the way to the sink (v7 steps were often under 1 cell, so the chain bunched up). Routing, costs and layouts unchanged. Was many_exp_v7.py - many_exp_v6 plus SEPARATION in placement (ledger #1968): a compute cell is never placed in a cell touching a node already placed for the same program (v6 did, and attempt9 then rejects every touching edge, so on an all-capable grid every attempt failed). Was many_exp_v6.py - many_exp_v5 with programs of VARIABLE I/O per compute cell (ledger #1965): --nsrc sources (an XOR tree of nsrc-1 compute cells) and --depth extra unary compute cells in a chain between the tree and the sink, so I/O = nsrc + 1 and compute = nsrc - 1 + depth. Was many_exp_v5.py - many_exp_v4 plus the PERIMETER-RING I/O layout of ledger #1965: sources and sinks only on the outer ring of the grid (width w cells), compute cells on the lattice (even q, even r) inside, everything else plain path cells; designs R1/w (one core) and R2/w (two cores), suffix a = pins anywhere on the ring (default: pins within an arc of the ring, +-20 cells, like a RAM bank). Was many_exp_v4.py - many_exp_v3 plus the VERTICAL link between the two layers in every cell (--via 1, ledger #1964; costs re-measured with wf_mut2_v4, rtl_results_v8.txt). Was many_exp_v3.py - many_exp_v2 plus the SPLIT layout of ledger #1963: compute cells (one or two cores, no I/O) on a lattice, every other cell a two-bank WIRE cell that can also hold the source or sink port role. Was many_exp_v2.py (ledger #1962).

Designs (cost per cell = Xilinx xc7 LUT from yosys, rtl_results_v6.txt; wire-only two-bank cell = 2 x 59, wire-only one-plane = 59):
  P1   one plane, every cell mutable (port form, 265)          B1  two banks, every cell one core (476)        B2  two banks, every cell two cores (697)
  P1/k one plane, mutable cells (265) on a lattice of density 1/k, wire-only (59) elsewhere
  B1/k two banks, one-core cells (476) on a lattice 1/k, wire-only two-bank (118) elsewhere      B2/k two banks, two-core cells (697) on a lattice 1/k
Sources, sinks and compute cores can sit only in the capable (mutable) cells (--io-any: sources and sinks anywhere, their cost not priced; compute only in capable cells). Sink takes any face (ledger #1960). Budget 238,880 LUT (80 % of 298,600, assumed).
Same programs as many_exp_v1: an XOR tree of 8 sources, 7 compute cells and a sink, pins inside a radius-12 window, whole-short loader with 100 dry runs per program.
Usage: python3 many_exp_v2.py --designs P1 B1 B2 B1/3 ... [--k 30] [--seeds 3] [--tag X]"""
import argparse, os, random, time
from wirefab_v11 import Fabric, SourceNode, SinkNode, FuncNode
from ratio_exp_v3 import bits, val, NB, xor_f
import sweep_exp_v1 as V
here = os.path.dirname(os.path.abspath(__file__)); S_ = 8; DEPTH = 0; RAD = 12; BUDGET = 238880
COST = {'P': (265, 59), 'B1': (485, 139), 'B2': (699, 139)}
HC = {'H1': 375, 'H2': 578}; WIO, WPLAIN = 314, 139
VIA = False
NCAND = 8
TOUCH = 1
SHAPE = "tree"             # ledger #1980: "tree" = XOR tree (as v11), "mult" = bit-serial multiplier chain (core 0: src0,src1; core k: core k-1, src k+1; sink = last core)
NODEB = False                # ledger #1977: nodes on bank A only (wf_mut2_v5 NB=1, wirefab_v11 nodebank0)
def set_via(v, cost=True):
    global VIA, COST, HC, WIO, WPLAIN
    VIA = v
    if v and cost: COST = {'P': (265, 59), 'B1': (500, 174), 'B2': (717, 174)}; HC = {'H1': 403, 'H2': 603}; WIO, WPLAIN = 335, 174       # measured with wf_mut2_v3 (rtl_results_v7.txt), Xilinx LUT

class LFab9(Fabric):
    """Fabric that loads circuits and holds every locked path until released; only the headers being set up are stepped (as LFab)."""
    def __init__(self, W, H, seed, **kw):
        super().__init__(W, H, seed=seed, detect='quiet', max_attempts=1, rollback_after=10**9, direct=bool(TOUCH), nodebank0=NODEB, **kw)
        self.hold = True; self.active = []; self.cap = None; self.io_any = False; self.io_cap = None; self.ring = None; self.anyring = False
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

def cap_of(kind, k, c, W):
    if kind == 'all': return True
    q, r = c % W, c // W
    return (q - r) % 3 == 0 if k == 3 else (q + 3 * r) % 7 == 0 if k == 7 else (q % 2 == 0 and r % 2 == 0) if k == 4 else True

def free9(fab, c, as_func, taken):
    if getattr(fab, 'io_cap', None) is not None and not as_func:
        if not fab.io_cap[c]: return False
    elif fab.cap is not None and not fab.cap[c] and (as_func or not fab.io_any): return False
    if any(fab.lock[c + L * fab.N] != -1 or fab.mark_id[c + L * fab.N] != -1 for L in range(fab.layers)): return False
    nodes = fab.cell_nodes.get(c, []); t = taken.get(c, 0)
    if not nodes and not t: return True
    if fab.two_cores and as_func and (len(nodes) + (1 if t else 0)) == 1 and all(isinstance(x, FuncNode) for x in nodes) and t in (0, 'f'): return True
    return False

def near9(fab, target, taken, rad, as_func=True):
    best = None; tq, tr = int(round(target[0])), int(round(target[1]))
    for dq in range(-rad, rad + 1):
        for dr in range(-rad, rad + 1):
            q, r = tq + dq, tr + dr
            if not (0 <= q < fab.g.W and 0 <= r < fab.g.H): continue
            c = fab.g.cell(q, r)
            if not free9(fab, c, as_func, taken): continue
            if as_func and not TOUCH and any(n in taken for n in fab.g.nb[c]): continue
            d = fab.g.dist(c, fab.g.cell(max(0, min(fab.g.W - 1, tq)), max(0, min(fab.g.H - 1, tr))))
            if best is None or d < best[0]: best = (d, (q, r))
    return best[1] if best else None

def place9(fab, rnd, comps, pos, taken, S, root):
    for f, a, b in comps:
        pts = [pos[a], pos[b]] + ([S] if f == root else [])
        c = (sum(p[0] for p in pts) / len(pts) + rnd.randint(-2, 2), sum(p[1] for p in pts) / len(pts) + rnd.randint(-2, 2))
        if a == b and '_u' in f:                      # unary relay cell of the chain: a step (at least 2 cells) towards the sink
            j = int(f.rsplit('_u', 1)[1]); rem = DEPTH - j
            dx, dy = S[0] - pos[a][0], S[1] - pos[a][1]; dl = (dx * dx + dy * dy) ** 0.5
            stp = max(1.0 if TOUCH else 2.0, dl / (rem + 1.0))
            if dl <= stp: c = (pos[a][0] + rnd.randint(-4, 4), pos[a][1] + rnd.randint(-4, 4))
            else: c = (pos[a][0] + dx / dl * stp + rnd.randint(-1, 1), pos[a][1] + dy / dl * stp + rnd.randint(-1, 1))
        tk = {fab.g.cell(*k): v for k, v in taken.items()}; p = None
        for rad in (5, 9, 14):
            p = near9(fab, c, tk, rad)
            if p is not None: break
        if p is None: return False
        pos[f] = p; taken[p] = 'f' if p not in taken and not fab.cell_nodes.get(fab.g.cell(*p)) else 2
    return True

def pins_ring(fab, rnd, W, s):
    free_r = [c for c in fab.ring if free9(fab, c, False, {})]
    if fab.anyring:
        if len(free_r) < s + 1: return None
        a = rnd.sample(free_r, s + 1)
    else:
        for _ in range(60):
            ctr = rnd.choice(fab.ring); cand = [c for c in free_r if fab.g.dist(c, ctr) <= 24]
            if len(cand) >= s + 1: a = rnd.sample(cand, s + 1); break
        else: return None
    return [(c % W, c // W) for c in a[:-1]], (a[-1] % W, a[-1] // W)

def pins_free(fab, rnd, W, s):
    if getattr(fab, 'ring', None) is not None: return pins_ring(fab, rnd, W, s)
    for _ in range(400):
        cq, cr = rnd.randrange(W), rnd.randrange(W)
        cand = [(q, r) for q in range(max(0, cq - RAD), min(W, cq + RAD + 1)) for r in range(max(0, cr - RAD), min(W, cr + RAD + 1))
                if fab.g.dist(fab.g.cell(q, r), fab.g.cell(cq, cr)) <= RAD and free9(fab, fab.g.cell(q, r), False, {})]
        if len(cand) < 3 * (s + 1): continue
        a = rnd.sample(cand, s + 1); return a[:-1], a[-1]
    return None

def attempt9(fab, nodes, newc, edges, order, tag):
    made = []
    for name, cell in newc:
        try: nodes[name] = fab.add_node(FuncNode(cell, xor_f, name, unary=('_u' in name)))
        except AssertionError:
            for m in made: fab.remove_node(nodes.pop(m))
            return False, 0, [], []
        made.append(name)
    reqs = []; ok = True; nh = 0
    for i in order:
        s, d, p = edges[i]
        if not TOUCH and nodes[d].cell in fab.g.nb[nodes[s].cell]: ok = False; break
        r = fab.add_edge(nodes[s], nodes[d], p, start=fab.t, group=tag); fab.active.append(r); reqs.append(r); nh += 1
        while r.state not in ('ready', 'gaveup') or r.clear: fab.step()
        if r.state == 'gaveup': ok = False; break
    if ok: return True, nh, reqs, made
    undo9(fab, nodes, reqs, made); return False, nh, [], []

def undo9(fab, nodes, reqs, made):
    for r in reqs:
        if r.state == 'ready':
            for v in r.path: fab._release(v)
        r.state = 'gaveup'
    while fab.active or any(r.clear for r in reqs): fab.step()
    for name in made: fab.remove_node(nodes.pop(name))

def load_program(fab, tag, W, rnd, B):
    got = pins_free(fab, rnd, W, S_)
    if got is None: return None, 0
    P, S = got; names = ['%s_s%d' % (tag, i) for i in range(S_)]; pos = {nm: P[i] for i, nm in enumerate(names)}; pos['S'] = S
    if SHAPE == "mult":
        comps = [('c0', names[0], names[1])] + [('c%d' % k, 'c%d' % (k - 1), names[k + 1]) for k in range(1, S_ - 1)]
        edges = [(names[0], 'c0', 'a'), (names[1], 'c0', 'b')] + sum([[('c%d' % (k - 1), 'c%d' % k, 'a'), (names[k + 1], 'c%d' % k, 'b')] for k in range(1, S_ - 1)], []) + [('c%d' % (S_ - 2), 'S', 'a')]
    else: comps, edges = V.program_near(names, pos)
    ren = lambda x: x if x in names or x == 'S' else '%s_%s' % (tag, x)
    comps = [(ren(f), ren(a), ren(b)) for f, a, b in comps]; edges = [(ren(a), ren(b), p) for a, b, p in edges]; root = comps[-1][0]
    if DEPTH > 0:
        last = edges.pop()[0]; prev = last; root = None
        for j in range(DEPTH):
            u = '%s_u%d' % (tag, j); comps.append((u, prev, prev)); edges.append((prev, u, 'a')); prev = u
        edges.append((prev, 'S', 'a'))
    nodes = {}
    for nm in names: nodes[nm] = fab.add_node(SourceNode(fab.g.cell(*pos[nm]), [0], nm))
    nodes['S'] = fab.add_node(SinkNode(fab.g.cell(*S), 'S'))
    dry = 0; ok = False; cands = []
    for t in range(B):
        p2 = dict(pos); taken = {p: 'io' for p in pos.values()}; dry += 1
        if not place9(fab, rnd, comps, p2, taken, S, root): continue
        cands.append((sum(fab.g.dist(fab.g.cell(*p2[a]), fab.g.cell(*p2[b])) for a, b, _ in edges), t, p2))
        if len(cands) >= NCAND: break
    cands.sort(key=lambda x: x[0])
    for tot, t, p2 in cands:
        order = sorted(range(len(edges)), key=lambda i: fab.g.dist(fab.g.cell(*p2[edges[i][0]]), fab.g.cell(*p2[edges[i][1]])))
        good, nh, rq, mk = attempt9(fab, nodes, [(f, fab.g.cell(*p2[f])) for f, _, _ in comps], edges, order, '%s_w%d' % (tag, t))
        if good: ok = True; break
    if not ok:
        for nm in list(nodes): fab.remove_node(nodes.pop(nm))
        return None, dry
    return (nodes, names), dry

def io_flags(W, k, half):
    n = 0
    for c in range(W * W):
        if cap_of('lat', k, c, W): continue
        q, r = c % W, c // W
        if half == '' or (half == 'h' and q % 2 == 0) or (half == 'q' and q % 2 == 0 and r % 2 == 0): n += 1
    return n

def ring_flags(W, w):
    return [c % W < w or c % W >= W - w or c // W < w or c // W >= W - w for c in range(W * W)]

def size_for(design):
    """grid side and per-cell costs: the largest square grid whose total LUT stays within the budget"""
    kind, _, k = design.partition('/')
    if kind in ('R1', 'R2'):
        anyring = k.endswith('a'); w = int(k.rstrip('a')) if k.rstrip('a') else 1; hc = HC['H1' if kind == 'R1' else 'H2']
        for W in range(80, 8, -1):
            rg = ring_flags(W, w); nr = sum(rg); nc = sum(1 for c in range(W * W) if not rg[c] and (c % W) % 2 == 0 and (c // W) % 2 == 0)
            tot = nr * WIO + nc * hc + (W * W - nr - nc) * WPLAIN
            if tot <= BUDGET: return W, tot / float(W * W), w, kind, 'a' if anyring else ''
    half = k[-1] if k and k[-1] in 'hq' else ''; k = int(k.rstrip('hq')) if k else 1
    if kind in HC:
        for W in range(80, 5, -1):
            nc = sum(cap_of('lat', k, c, W) for c in range(W * W)); nio = io_flags(W, k, half); tot = nc * HC[kind] + nio * WIO + (W * W - nc - nio) * WPLAIN
            if tot <= BUDGET: return W, tot / float(W * W), k, kind, half
    mut, wire = COST['P'] if kind == 'P1' else COST[kind]
    avg = mut if k == 1 else (mut + (k - 1) * wire) / k
    W = int((BUDGET / avg) ** 0.5)
    return W, avg, k, kind, False

def run(design, seed, K, B=100, io_any=False):
    W, avg, k, kind, half = size_for(design)
    rnd = random.Random(seed); fab = LFab9(W, W, seed, banks=kind != 'P1', two_cores=kind in ('B2', 'H2', 'R2'), via=VIA, **({'through': True} if kind == 'P1' else {}))
    if kind in ('R1', 'R2'):
        rg = ring_flags(W, k); fab.ring = [c for c in range(W * W) if rg[c]]
        fab.cap = [(not rg[c]) and (c % W) % 2 == 0 and (c // W) % 2 == 0 for c in range(W * W)]; fab.io_cap = rg; fab.anyring = half == 'a'
    else:
        fab.cap = None if k == 1 else [cap_of('lat', k, c, W) for c in range(W * W)]; fab.io_any = io_any
    if kind in HC:
        fab.io_cap = [(not fab.cap[c]) and (half == '' or (half == 'h' and (c % W) % 2 == 0) or (half == 'q' and (c % W) % 2 == 0 and (c // W) % 2 == 0)) for c in range(W * W)]
    progs = []; dry = 0; t0 = time.time()
    for i in range(K):
        p, d = load_program(fab, 'p%d' % i, W, rnd, B); dry += d
        if p: progs.append(p)
    locked = fab.nlock; vals = []
    for nodes, names in progs:
        v = [rnd.getrandbits(NB) for _ in names]; vals.append(v)
        for nm, x in zip(names, v): nodes[nm].bits = bits(x, NB + 1); nodes[nm].i = 0
    fab.hold = False; fab.run(max_ticks=fab.t + 40000); good = 0
    for (nodes, names), v in zip(progs, vals):
        x = 0
        for y in v: x ^= y
        good += val(nodes['S'].recv) == x
    ncap = W * W if fab.cap is None else sum(fab.cap)
    nio = sum(fab.io_cap) if fab.io_cap is not None else ncap
    return dict(W=W, cells=W * W, cap=ncap, nio=nio, avg=avg, lut=int(avg * W * W), loaded=len(progs), asked=K, correct=good, dry=dry, locked=locked, wall=time.time() - t0)

def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--designs", nargs="*", default=['P1', 'B1', 'B2']); ap.add_argument("--k", type=int, default=30)
    ap.add_argument("--seeds", type=int, default=3); ap.add_argument("--tag", default=""); ap.add_argument("--touch", type=int, default=1); ap.add_argument("--via", type=int, default=1); ap.add_argument("--nsrc", type=int, default=8); ap.add_argument("--depth", type=int, default=0); ap.add_argument("--viacost", type=int, default=1); ap.add_argument("--io-any", action="store_true"); x = ap.parse_args(); globals()['S_'] = x.nsrc; globals()['DEPTH'] = x.depth; globals()['TOUCH'] = x.touch; set_via(bool(x.via), bool(x.viacost))
    out = ["%d sources + %d unary relay cells (I/O %d, compute %d) per program, %d asked per run, %d seeds, 100 dry runs per program, budget %d Xilinx LUT; model only" % (x.nsrc, x.depth, x.nsrc + 1, x.nsrc - 1 + x.depth, x.k, x.seeds, BUDGET),
           "%-6s | grid  | cells | compute | I/O  | LUT used | programs loaded (of asked) | per run min-max | streamed correct | dry/prog | wall s/run" % "design"]
    for d in x.designs:
        rs = [run(d, s, x.k, io_any=x.io_any) for s in range(x.seeds)]; A = sum(r['asked'] for r in rs); L = sum(r['loaded'] for r in rs); r0 = rs[0]
        out.append("%-6s | %2dx%-2d | %5d | %5d   | %5d | %8d | %3d of %3d (%5.1f%%)        | %2d-%-2d | %3d              | %6.1f   | %6.0f" % (d, r0['W'], r0['W'], r0['cells'], r0['cap'], r0['nio'], r0['lut'], L, A, 100.0 * L / A, min(r['loaded'] for r in rs), max(r['loaded'] for r in rs),
               sum(r['correct'] for r in rs), sum(r['dry'] for r in rs) / float(A), sum(r['wall'] for r in rs) / len(rs)))
        print(out[-1], flush=True)
    open(os.path.join(here, "many_results_v6%s.txt" % x.tag), "w").write("\n".join(out) + "\n")
if __name__ == "__main__": main()
