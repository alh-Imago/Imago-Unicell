#!/usr/bin/env python3
"""ratio_exp_v5.py - several circuits on one grid, area-matched: Hex-N lattice against more single-layer cells (wirefab_v8, model only).

k copies of (A + B) xor C (3 sources, 2 compute cells, 1 sink) placed at random inside windows of hex-radius L on one grid, one setup
group per circuit, 12 seeds, 30,000-tick budget (as ratio_exp_v3). Per setting: how many of the 12 runs finished with every circuit correct.
Rows: 12x8 one layer; 12x8 lattice (compute on work cells = (q-r) mod 3 == 0, routing cells two layers, work cells one), with and without a
compute cell carrying a path through; 12x8 two layers everywhere; 17x12 one layer (about as many LUT4 as the lattice, see the sizes line).
Sink on any face (as ratio_exp_v3); not the RTL's face-3 sink. Writes ratio_results_v6.txt. Ledger #1951."""
import random, sys
from wirefab_v8 import Fabric, SourceNode, SinkNode, FuncNode
from ratio_exp_v3 import add_f, xor_f, bits, val, NB, NS, STAGGER

def layout(kind, W, H):
    return [1 if kind == 'one' else 2 if kind in ('two', 'hexn3') else (1 if (q - r) % 3 == 0 else 2) for r in range(H) for q in range(W)]

def one_run(W, H, k, L, seed, kind, through, drop=False):
    rng = random.Random(seed)
    fab = Fabric(W, H, seed=seed, detect='quiet', max_attempts=400, layers=2, cell_layers=layout(kind, W, H), through=through, drop=drop)
    g = fab.g; used = set(); circuits = []; lattice = kind in ('hexn', 'hexn3')
    isw = lambda c: (g.qr(c)[0] - g.qr(c)[1]) % 3 == 0
    for _ in range(k):
        for _try in range(200):
            centre = rng.randrange(g.n)
            cand = [c for c in range(g.n) if c not in used and g.dist(c, centre) <= L]
            if len(cand) >= 6 and (not lattice or sum(isw(c) for c in cand) >= 2): break
        else:
            return None
        if lattice:
            wk = rng.sample([c for c in cand if isw(c)], 2); rest = rng.sample([c for c in cand if c not in wk], 4)
            cells = rest[:3] + wk + rest[3:]
        else:
            cells = rng.sample(cand, 6)
        used.update(cells)
        A, B, C = (rng.getrandbits(NB) for _ in range(3))
        nA = SourceNode(cells[0], bits(A, NB + 1), 'A'); nB = SourceNode(cells[1], bits(B, NB + 1), 'B'); nC = SourceNode(cells[2], bits(C, NB + 1), 'C')
        nAdd = FuncNode(cells[3], add_f, 'ADD'); nX = FuncNode(cells[4], xor_f, 'XOR'); nO = SinkNode(cells[5], 'OUT')
        for n in (nA, nB, nC, nAdd, nX, nO): fab.add_node(n)
        circuits.append((nA, nB, nC, nAdd, nX, nO, ((A + B) ^ C)))
    i = 0
    for ci, (nA, nB, nC, nAdd, nX, nO, _) in enumerate(circuits):
        for s, d, p in ((nA, nAdd, 'a'), (nB, nAdd, 'b'), (nAdd, nX, 'a'), (nC, nX, 'b'), (nX, nO, 'a')):
            fab.add_edge(s, d, p, start=i * STAGGER, group='c%d' % ci); i += 1
    fab.run(max_ticks=30000)
    done = all(r.state == 'done' for r in fab.reqs)
    return dict(ok=done and all(val(c[5].recv) == c[6] & ((1 << (NB + 1)) - 1) for c in circuits))

ROWS = [("lattice, work cell 1 layer, through (#1951)", 12, 8, 'hexn', True, False), ("lattice, work cell 2 layers, through", 12, 8, 'hexn3', True, False),
        ("lattice, work cell 2 layers, through + DROP", 12, 8, 'hexn3', True, True), ("12x8 two layers, compute anywhere, through", 12, 8, 'two', True, False),
        ("12x8 two layers, compute anywhere, through + DROP", 12, 8, 'two', True, True)]
def main():
    out = ["several circuits (A+B)^C on one grid, circuits all correct out of %d seeds; sink on any face; model only" % NS,
           "%-44s | " % "row" + " | ".join("k=%d L=%-3s" % (k, "all" if L == 99 else L) for L in (4, 99) for k in (1, 2, 3, 4))]
    for label, W, H, kind, th, dr in ROWS:
        cells = []
        for L in (4, 99):
            for k in (1, 2, 3, 4):
                res = [one_run(W, H, k, L, s, kind, th, dr) for s in range(NS)]
                cells.append("%2d/%d%s" % (sum(1 for r in res if r and r['ok']), NS, "*" if any(r is None for r in res) else " "))
        out.append("%-44s | " % label + " | ".join("%-9s" % c for c in cells)); print(out[-1], flush=True)
    out.append("(* = at least one seed found no room for the placement)")
    txt = "\n".join(out); print(txt); open("ratio_results_v6.txt", "w").write(txt + "\n")
if __name__ == "__main__": main()
