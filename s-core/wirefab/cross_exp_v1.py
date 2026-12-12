#!/usr/bin/env python3
"""cross_exp_v1.py - does letting a cell carry two paths (a crossing, wirefab_v5 layers=2) relieve path contention?

Same experiments, one layer against two layers, same random placements and seeds:
 A  placement + header order (chain of five joins, 12 x 8): orders routed per random placement (RTL rules: sink face 3, touching = no wires)
 B  placement by joins, no coordinates (as join_place_v1): success per order, some-order-works
 C  several circuits at once (as ratio_exp_v3: random placement, one setup group per circuit), correct circuits out of 12 seeds
Model only; crossing is NOT in the RTL (ledger #1949). Writes cross_results_v1.txt. Usage: python3 cross_exp_v1.py [--quick]"""
import argparse, itertools, random, statistics, sys
import wirefab_v5 as M
from wirefab_v5 import Fabric, SourceNode, SinkNode, FuncNode
from compare_model_v2 import EDGES, add_f, xor_f
NODES = ['A', 'B', 'C', 'F1', 'F2', 'S']; W, H = 12, 8
ORDERS = ["".join(q) for q in itertools.permutations("01234")]

def route_all(pos, order, layers, gap=80):
    fab = Fabric(W, H, seed=0, detect='quiet', max_attempts=1, rollback_after=10**9, layers=layers)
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

def valid(pos):
    cells = list(pos.values())
    if len(set(cells)) < 6: return False
    q, r = pos['S']; return q >= 1 and (q - 1, r) not in cells

def exp_A(n, out):
    rnd = random.Random(1); pls = []
    while len(pls) < n:
        cells = rnd.sample([(q, r) for q in range(W) for r in range(H)], 6); pos = dict(zip(NODES, cells))
        if valid(pos): pls.append(pos)
    out.append("A. %d random placements x 120 header orders (12 x 8, chain of five joins)" % n)
    for layers in (1, 2):
        cnt = [sum(route_all(p, o, layers) for o in ORDERS) for p in pls]
        out.append("   layers=%d: a random order routes %.1f%% of the time; all 120 orders work for %d placements; no order works for %d; some order works for %.0f%%; median %d of 120" % (
            layers, 100.0 * sum(cnt) / (120 * n), sum(c == 120 for c in cnt), sum(c == 0 for c in cnt), 100.0 * sum(c > 0 for c in cnt) / n, statistics.median(cnt)))
    from place_search_v2 import LAYOUT
    for L in (0, 1):
        out.append("   layout %d (hardware layout): layers=1 routes %d orders, layers=2 routes %d" % (L, *[sum(route_all(LAYOUT[L], o, ly) for o in ORDERS) for ly in (1, 2)]))

def trial_join(order, rnd, k, layers):
    import join_place_v1 as J
    J.Fabric = lambda *a, **kw: Fabric(*a, layers=layers, **kw)          # same experiment, only the fabric changes
    J.SourceNode, J.SinkNode, J.FuncNode = SourceNode, SinkNode, FuncNode
    return J.trial(order, rnd, k)

def exp_B(starts, out):
    out.append("B. placement by joins (no coordinates), %d starts x 120 orders" % starts)
    for k in (1, 2, 3):
        row = []
        for layers in (1, 2):
            rnd = random.Random(500 + k); per = []; anyok = 0
            for st in range(starts):
                res = [trial_join(o, random.Random(rnd.random()), k, layers) for o in ORDERS]; per.append(sum(res)); anyok += any(res)
            row.append("layers=%d: %.1f%% (some order %.0f%%)" % (layers, 100.0 * sum(per) / (120 * starts), 100.0 * anyok / starts))
        out.append("   k=%d  %s   %s" % (k, row[0], row[1]))

def exp_C(seeds, out, quick):
    import ratio_exp_v3 as R
    R.Fabric, R.SourceNode, R.SinkNode, R.FuncNode = Fabric, SourceNode, SinkNode, FuncNode
    out.append("C. several circuits at once, random placement in a window of hex-radius L, one setup group per circuit, %d seeds each (circuits correct / all seeds)" % seeds)
    out.append("   %-6s %3s %4s | %-18s | %-18s" % ("grid", "k", "L", "layers=1 ok", "layers=2 ok"))
    for (Wg, Hg, ks) in (((12, 8, (1, 2, 3, 4)),) if quick else ((12, 8, (1, 2, 3, 4)), (24, 16, (2, 4, 8)))):
        for L in (4, 99):
            for k in ks:
                row = []
                for layers in (1, 2):
                    R.Fabric = lambda *a, _l=layers, **kw: Fabric(*a, layers=_l, **kw)
                    res = [R.one_run(Wg, Hg, k, L, s) for s in range(seeds)]; good = sum(1 for r in res if r and r['ok'])
                    row.append("%2d/%-2d" % (good, seeds) + ("  (noroom %d)" % sum(r is None for r in res) if any(r is None for r in res) else ""))
                out.append("   %-6s %3d %4s | %-18s | %-18s" % ("%dx%d" % (Wg, Hg), k, "all" if L == 99 else L, row[0], row[1]))

def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--quick", action="store_true"); x = ap.parse_args(); out = []
    exp_A(300 if not x.quick else 60, out); print("\n".join(out)); exp_B(10 if not x.quick else 3, out); print("\n".join(out[-4:])); exp_C(12 if not x.quick else 4, out, x.quick)
    txt = "\n".join(out); print(txt); open("cross_results_v1.txt", "w").write(txt + "\n")
if __name__ == "__main__": main()
