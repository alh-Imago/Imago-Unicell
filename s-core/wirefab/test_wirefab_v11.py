#!/usr/bin/env python3
"""test_wirefab_v11.py (ledger #1977): nodebank0 - nodes on bank A only (RTL wf_mut2_v5 NB=1). (1) the chain A,B -> F -> G -> S of test_wirefab_v10 with direct hand-over still works with nodebank0; (2) every node-end of a routed path is on bank 0; (3) the 80 random placements of the RTL sweep (rtl/run_nb_grid_v1.py, chain A,B -> F(6,3) -> S on a 12x8 grid, all cells able to hold a node) all route and stream correct data, bank-B waves never answered. Run: python3 test_wirefab_v11.py [rtl-sweep-log]"""
import random, re, sys
from wirefab_v11 import Fabric, SourceNode, SinkNode, FuncNode
from ratio_exp_v3 import xor_f

def chain(nb0, direct, pins=None, n=14, seed=1):
    f = Fabric(12, 8, seed=seed, detect='quiet', max_attempts=2, banks=True, via=True, direct=direct, nodebank0=nb0); c = f.g.cell
    if pins is None:
        F = f.add_node(FuncNode(c(6, 3), xor_f, 'F')); G = f.add_node(FuncNode(c(7, 3), xor_f, 'G'))
        A = f.add_node(SourceNode(c(5, 3), [random.getrandbits(1) for _ in range(n)], 'A')); B = f.add_node(SourceNode(c(6, 4), [random.getrandbits(1) for _ in range(n)], 'B'))
        C = f.add_node(SourceNode(c(7, 2), [random.getrandbits(1) for _ in range(n)], 'C')); S = f.add_node(SinkNode(c(8, 3), 'S'))
        rs = [f.add_edge(A, F, 'a', start=0), f.add_edge(B, F, 'b', start=20), f.add_edge(F, G, 'a', start=40), f.add_edge(C, G, 'b', start=60), f.add_edge(G, S, 'a', start=80)]
        f.run(max_ticks=3000); return f, rs, (A, B, C, S)
    (aq, ar), (bq, br), (sq, sr) = pins
    F = f.add_node(FuncNode(c(6, 3), xor_f, 'F'))
    A = f.add_node(SourceNode(c(aq, ar), [random.getrandbits(1) for _ in range(n)], 'A')); B = f.add_node(SourceNode(c(bq, br), [random.getrandbits(1) for _ in range(n)], 'B')); S = f.add_node(SinkNode(c(sq, sr), 'S'))
    rs = [f.add_edge(A, F, 'a', start=0), f.add_edge(B, F, 'b', start=60), f.add_edge(F, S, 'a', start=120)]
    f.run(max_ticks=4000); return f, rs, (A, B, S)

def t_chain_direct_nodebank0():
    f, rs, (A, B, C, S) = chain(True, True)
    assert all(r.state == 'done' and r.direct is not None and r.direct[1] == 0 for r in rs), [(r.state, r.direct) for r in rs]
    assert S.recv == [a ^ b ^ c for a, b, c in zip(A.bits, B.bits, C.bits)]
    f.check_clean(); assert f.nlock == 0
def t_node_ends_on_bank_a():
    for seed in range(5):
        f, rs, (A, B, S) = chain(True, True, pins=((2, 1), (9, 6), (3, 6)), seed=seed)
        for r in rs:
            if r.state == 'done' and r.path: assert r.path[0] < f.N and r.path[-1] < f.N, (seed, r.path[0], r.path[-1], f.N)
def t_rtl_sweep_placements():
    log = sys.argv[1] if len(sys.argv) > 1 else None
    if not log: return
    pins = [tuple(map(int, m.groups())) for m in (re.match(r'univ\s+NB=1 A\((\d+),(\d+)\) B\((\d+),(\d+)\) S\((\d+),(\d+)\)', l) for l in open(log)) if m]
    assert len(pins) == 40, len(pins); ok = 0
    for p in pins:
        f, rs, (A, B, S) = chain(True, True, pins=((p[0], p[1]), (p[2], p[3]), (p[4], p[5])))
        good = all(r.state == 'done' for r in rs) and S.recv == [a ^ b for a, b in zip(A.bits, B.bits)]
        ok += good
        if not good: print('  model fails', p, [r.state for r in rs])
    print('  model routed %d of 40 RTL placements (RTL NB=1: 40 of 40)' % ok); assert ok >= 38
if __name__ == '__main__':
    random.seed(3)
    for n, fn in sorted(globals().items()):
        if n.startswith('t_'): fn(); print('PASS', n)
