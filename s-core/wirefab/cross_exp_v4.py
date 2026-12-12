#!/usr/bin/env python3
"""cross_exp_v3.py - the Hex-N lattice with a through-path (wirefab_v8): a compute cell may also carry one path through its cell. Was cross_exp_v2.py - the Hex-N lattice: work cells (compute) one in three, two-layer routing cells between them (wirefab_v6).

Hex-N's hex-grid scoping 3-colours the grid by (q - r) mod 3: colour 0 = work cell, its six neighbours are all routing cells,
and a routing cell touches three work and three routing cells. Here a routing cell has two path layers (path/path, so two
paths may cross in it); a work cell has one path layer and is where the compute cells go. Sources and the sink go anywhere
('any cell, any layer') or only on the outer ring of the grid ('memory at the edge').
Rows are paired: the rows of one group use the same random placements and the same 120 header orders (chain of five joins, 12 x 8,
the RTL's rules: sink on face 3, touching nodes need no wires).
Model only; nothing here is in the RTL (ledger #1950). Writes cross_results_v2.txt. Usage: python3 cross_exp_v2.py [--n 200]"""
import argparse, itertools, random, statistics
from wirefab_v8 import Fabric, SourceNode, SinkNode, FuncNode
from compare_model_v2 import EDGES, add_f, xor_f
NODES = ['A', 'B', 'C', 'F1', 'F2', 'S']; W, H = 12, 8
ORDERS = ["".join(q) for q in itertools.permutations("01234")]
cells = [(q, r) for r in range(H) for q in range(W)]
work = [(q, r) for (q, r) in cells if (q - r) % 3 == 0]
edge = [(q, r) for (q, r) in cells if q in (0, W - 1) or r in (0, H - 1)]

def layout(kind):
    """v8: also 'hexn3' = every cell two layers (work cells compute + two path layers, the 3-in-1 work cell). cell_layers list for the grid: 'one', 'two', or 'hexn' (work cells 1 path layer, routing cells 2)."""
    return [1 if kind == 'one' else 2 if kind in ('two', 'hexn3') else (1 if (q - r) % 3 == 0 else 2) for (q, r) in cells]

def route_all(pos, order, cl, gap=80, through=False, drop=False):
    fab = Fabric(W, H, seed=0, detect='quiet', max_attempts=1, rollback_after=10**9, layers=2, cell_layers=cl, through=through, drop=drop)
    c = lambda k: fab.g.cell(*pos[k]); nd = {}
    for k in 'ABC': nd[k] = fab.add_node(SourceNode(c(k), [0], k))
    nd['F1'] = fab.add_node(FuncNode(c('F1'), add_f, 'F1')); nd['F2'] = fab.add_node(FuncNode(c('F2'), xor_f, 'F2'))
    nd['S'] = fab.add_node(SinkNode(c('S'), 'S')); nd['S'].port_face = {'a': 3}
    ne = 0
    for h in order:
        s, d, p = EDGES[int(h)]
        if d != 'S' and c(d) in fab.g.nb[c(s)]: continue
        fab.add_edge(nd[s], nd[d], p, start=ne * gap, group='g'); ne += 1
    if ne == 0: return True
    while fab.t < (ne + 1) * gap + 400:
        fab.step()
        if any(r.state == 'gaveup' for r in fab.reqs): return False
        if all(r.state in ('ready', 'stream', 'done') for r in fab.reqs): return True
    return False

def placements(n, compute_on_work, io_on_edge, seed):
    rnd = random.Random(seed); out = []
    while len(out) < n:
        f = rnd.sample(work if compute_on_work else cells, 2)
        io = [c for c in (edge if io_on_edge else cells) if c not in f]
        a = rnd.sample(io, 4); pos = dict(zip(['A', 'B', 'C', 'S', 'F1', 'F2'], a + f))
        if len(set(pos.values())) < 6: continue
        q, r = pos['S']
        if q < 1 or (q - 1, r) in pos.values(): continue
        out.append(pos)
    return out

def run_row(label, pls, kind, out, through=False, drop=False):
    cl = layout(kind); cnt = [sum(route_all(p, o, cl, through=through, drop=drop) for o in ORDERS) for p in pls]; n = len(pls)
    out.append("   %-58s random order routes %5.1f%% | all 120 work for %3d of %d | none works for %2d | some order works %3.0f%% | median %3d/120" % (
        label, 100.0 * sum(cnt) / (120 * n), sum(c == 120 for c in cnt), n, sum(c == 0 for c in cnt), 100.0 * sum(c > 0 for c in cnt) / n, statistics.median(cnt)))

def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--n", type=int, default=200); x = ap.parse_args(); out = []
    out.append("Hex-N lattice with a through-path in compute cells (wirefab_v8): 12 x 8, %d random placements x 120 header orders per row; same placements as cross_results_v2.txt (groups 2 and 3)" % x.n)
    for gi, (title, io_edge, seed) in enumerate((("compute on work cells only, sources and sink anywhere", False, 12), ("compute on work cells only, sources and sink on the outer ring only", True, 13)), 2):
        out.append("group %d: %s" % (gi, title)); pls = placements(x.n, True, io_edge, seed)
        run_row("Hex-N lattice, compute cells block their cell (as #1950)", pls, 'hexn', out)
        run_row("Hex-N lattice, work cell one path layer, through (as #1951)", pls, 'hexn', out, through=True)
        run_row("lattice, work cell 2 layers, through, no drop (v7 rules)", pls, 'hexn3', out, through=True)
        run_row("lattice, work cell 2 layers, through + DROP (your idea)", pls, 'hexn3', out, through=True, drop=True)
        run_row("two layers everywhere, through + DROP", pls, 'two', out, through=True, drop=True)
    txt = "\n".join(out); print(txt); open("cross_results_v4.txt", "w").write(txt + "\n")
if __name__ == "__main__": main()
