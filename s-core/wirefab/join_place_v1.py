#!/usr/bin/env python3
"""join_place_v1.py - placement by joins, no coordinates (model experiment, wirefab_v4 rules).

The program is the five joins of the chain (A op B) op C in a given order (header index 0..4). Parts are not given
positions. Line by line: a part that is not yet on the grid is put on the first free cell the join's wave reaches that is at
least `k` hex steps away from its partner (k = 1 means touching allowed; k > 1 leaves room for routes); a line whose two
parts are both new starts its first part on a random free cell. Cells already locked by earlier lines are not free. Then
the join is routed in the model (touching parts need no wire cells, as in the RTL). A trial succeeds if all five joins route.
Reports: success per (order, start) and the share of random starts for which SOME order works (what a pre-loader that
chooses the order would get), against the coordinate baseline (random coordinates, ledger #1947).
Usage: python3 join_place_v1.py [--starts 20] [--seed 1] [--grid 12x8]     writes join_place_results_v1.txt"""
import argparse, itertools, random
from wirefab_v4 import Fabric, SourceNode, SinkNode, FuncNode, opp
from compare_model_v2 import EDGES, add_f, xor_f
from place_search_v2 import score, valid, ORDERS
NODES = ['A', 'B', 'C', 'F1', 'F2', 'S']

def trial(order, rnd, k, W=12, H=8, sink_face=3):
    fab = Fabric(W, H, seed=0, detect='quiet', max_attempts=1, rollback_after=10**9); g = fab.g
    nodes, cell = {}, {}
    def free(c): return fab.lock[c] == -1 and not fab.is_node[c]
    def make(name, c):
        if name in 'ABC': n = SourceNode(c, [0], name)
        elif name == 'F1': n = FuncNode(c, add_f, name)
        elif name == 'F2': n = FuncNode(c, xor_f, name)
        else:
            n = SinkNode(c, name)
            if sink_face is not None: n.port_face = {'a': sink_face}
        fab.add_node(n); nodes[name] = n; cell[name] = c
    def ok_cell(name, c):
        if not free(c): return False
        if name == 'S':
            q, r = g.qr(c)
            if q < 1: return False
            w = g.cell(q - 1, r)
            return free(w)
        return True
    def near(c0, name):
        seen = {c0}; frontier = [c0]
        while frontier:
            new = []
            for c in frontier:
                for f in range(6):
                    n = g.nb[c][f]
                    if n < 0 or n in seen: continue
                    seen.add(n)
                    if fab.lock[n] != -1 or fab.is_node[n]: continue      # the wave only runs through free cells
                    if g.dist(c0, n) >= k and ok_cell(name, n): return n
                    new.append(n)
            frontier = new
        return None
    def random_free(name):
        cs = [c for c in range(g.n) if ok_cell(name, c)]; return rnd.choice(cs) if cs else None
    phantom = None
    for h in order:
        s, d, p = EDGES[int(h)]
        for a, b in ((s, d), (d, s)):                        # put the first unplaced end(s) on the grid
            pass
        if s not in cell and d not in cell:
            c = random_free(s)
            if c is None: return False
            make(s, c)
        if s in cell and d not in cell:
            c = near(cell[s], d)
            if c is None: return False
            make(d, c)
        elif d in cell and s not in cell:
            c = near(cell[d], s)
            if c is None: return False
            make(s, c)
        if d != 'S' and cell[d] in g.nb[cell[s]]: continue            # touching: nothing to route
        if phantom is None:                                          # keep the setup barrier closed until every join is in
            phantom = fab.add_edge(nodes[s], nodes[d], p, start=10**9, group='g')
        r = fab.add_edge(nodes[s], nodes[d], p, start=fab.t, group='g')
        for _ in range(900):
            fab.step()
            if r.state in ('ready', 'gaveup'): break
        if r.state != 'ready': return False
    return True

def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--starts", type=int, default=20); ap.add_argument("--seed", type=int, default=1); x = ap.parse_args()
    out = ["placement by joins (no coordinates), 12 x 8 grid, five-header chain, model with the RTL's rules; %d random starts per setting, all 120 orders each" % x.starts]
    for sink_face, label in ((3, "sink on face 3 (as the RTL)"), (None, "sink on any face (hypothetical mutable cell)")):
        out.append("-- " + label)
        for k in (1, 2, 3):
            rnd = random.Random(x.seed * 1000 + k); per = []; anyok = 0; best_orders = []
            for st in range(x.starts):
                res = []
                for o in ORDERS:
                    rr = random.Random(rnd.random()); res.append(trial(o, rr, k, sink_face=sink_face))
                per.append(sum(res)); anyok += any(res)
            out.append("  k=%d: a join order succeeds %.1f%% of the time (mean %.1f of 120 orders per start); some order works for %.0f%% of starts" % (k, 100.0 * sum(per) / (120 * x.starts), sum(per) / x.starts, 100.0 * anyok / x.starts))
    rnd = random.Random(5); n_any = n = 0; tot = 0
    while n < 400:
        cells = rnd.sample([(q, r) for q in range(12) for r in range(8)], 6); pos = dict(zip(NODES, cells))
        if not valid(pos): continue
        c, _, _ = score(pos); n += 1; tot += c; n_any += c > 0
    out.append("-- baseline, random coordinates (400 placements): a random order succeeds %.1f%% of the time; some order works for %.0f%% of placements" % (100.0 * tot / (120 * n), 100.0 * n_any / n))
    txt = "\n".join(out); print(txt); open("join_place_results_v1.txt", "w").write(txt + "\n")
if __name__ == "__main__": main()
