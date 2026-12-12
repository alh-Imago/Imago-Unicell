#!/usr/bin/env python3
"""place_search_v1.py - pre-loader step 3: search node placements for the five-header chain (A op B) op C on the 12 x 8 grid.

Score of a placement = how many of the 120 header orders the model (wirefab_v4, the RTL's rules: one try, no rollback,
lowest-face tie-break, sink on face 3) routes; ties broken by fewer wire cells locked in the fastest-to-lock good order.
Random sampling, then hill climbing (move one node to a neighbouring cell). Writes place_results_v1.txt.
Usage: python3 place_search_v1.py [--samples 150] [--climb 60] [--seed 1] [--check]
--check re-scores layouts 0 and 1 with the fast routine and compares with the validated 120/74 (must match)."""
import argparse, itertools, random, sys
from wirefab_v4 import Fabric, SourceNode, SinkNode, FuncNode
from compare_model_v2 import LAYOUT, EDGES, add_f, xor_f
W, H = 12, 8
ORDERS = ["".join(q) for q in itertools.permutations("01234")]

def route_all(pos, order, gap=80):
    """True and the number of wire cells locked, if all five headers route in this order (setup only, no data)."""
    fab = Fabric(W, H, seed=0, detect='quiet', max_attempts=1, rollback_after=10**9)
    c = lambda k: fab.g.cell(*pos[k]); nd = {}
    for k in 'ABC': nd[k] = fab.add_node(SourceNode(c(k), [0], k))
    nd['F1'] = fab.add_node(FuncNode(c('F1'), add_f, 'F1')); nd['F2'] = fab.add_node(FuncNode(c('F2'), xor_f, 'F2'))
    nd['S'] = fab.add_node(SinkNode(c('S'), 'S')); nd['S'].port_face = {'a': 3}
    for i, h in enumerate(order):
        s, d, p = EDGES[int(h)]; fab.add_edge(nd[s], nd[d], p, start=i * gap, group='g')
    limit = len(order) * gap + 400
    while fab.t < limit:
        fab.step()
        if any(r.state == 'gaveup' for r in fab.reqs): return False, 0
        if all(r.state in ('ready', 'stream', 'done') for r in fab.reqs): return True, sum(len(r.path) for r in fab.reqs)
    return False, 0

def score(pos):
    good = []; 
    for o in ORDERS:
        ok, w = route_all(pos, o)
        if ok: good.append((o, w))
    return len(good), (min(w for _, w in good) if good else 0), good

def valid(pos):
    cells = list(pos.values())
    if len(set(cells)) < 6: return False
    for q, r in cells:
        if not (0 <= q < W and 0 <= r < H): return False
    q, r = pos['S']; return q >= 1 and (q - 1, r) not in cells     # the cell west of the sink must be free (the sink takes face 3 only)

def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--samples", type=int, default=150); ap.add_argument("--climb", type=int, default=60)
    ap.add_argument("--seed", type=int, default=1); ap.add_argument("--check", action="store_true"); x = ap.parse_args()
    if x.check:
        for L, want in ((0, 120), (1, 74)):
            n, w, _ = score(LAYOUT[L]); print("layout %d: fast routine routes %d orders (validated value %d) %s" % (L, n, want, "OK" if n == want else "MISMATCH")); 
        return
    rnd = random.Random(x.seed); out = []; pool = []
    for _ in range(x.samples):
        while True:
            cells = rnd.sample([(q, r) for q in range(W) for r in range(H)], 6); pos = dict(zip(['A', 'B', 'C', 'F1', 'F2', 'S'], cells))
            if valid(pos): break
        n, w, _ = score(pos); pool.append((n, -w, pos))
    pool.sort(key=lambda t: (t[0], t[1]), reverse=True)
    out.append("random placements: %d scored; orders routed per placement (of 120): best %d, median %d, worst %d; placements with all 120: %d; with none: %d" % (
        len(pool), pool[0][0], pool[len(pool) // 2][0], pool[-1][0], sum(p[0] == 120 for p in pool), sum(p[0] == 0 for p in pool)))
    best = pool[0]
    for step in range(x.climb):
        pos = dict(best[2]); k = rnd.choice(list(pos)); q, r = pos[k]; dq, dr = rnd.choice([(1,0),(1,-1),(0,-1),(-1,0),(-1,1),(0,1)]); pos[k] = (q + dq, r + dr)
        if not valid(pos): continue
        n, w, _ = score(pos)
        if (n, -w) >= (best[0], best[1]): best = (n, -w, pos)
    out.append("after %d hill-climb moves from the best random: %d of 120 orders, fewest wire cells in a good order %d" % (x.climb, best[0], -best[1]))
    out.append("best placement: " + " ".join("%s=%d,%d" % (k, *v) for k, v in best[2].items()))
    for i, (n, w, pos) in enumerate(pool[:5]): out.append("top random %d: %3d orders, wires %2d  %s" % (i + 1, n, -w, " ".join("%s=%d,%d" % (k, *v) for k, v in pos.items())))
    n0, w0, _ = score(LAYOUT[0]); n1, w1, _ = score(LAYOUT[1]); out.append("for reference: layout 0 routes %d orders (fewest wires %d); layout 1 routes %d (fewest wires %d)" % (n0, w0, n1, w1))
    txt = "\n".join(out); print(txt); open("place_results_v1.txt", "w").write(txt + "\n")
if __name__ == "__main__": main()
