#!/usr/bin/env python3
"""test_wirefab_v10.py - direct hand-over between touching nodes (ledger #1971): a chain A,B -> F -> G -> S in which every edge is between touching cells (the RTL test tb_mut_touch_v1.v), data arrives intact,
nothing leaks, every edge is a zero-cell path; with direct=False every edge needs a path of at least one cell; a busy face makes the direct edge fall back to a routed path round the cell."""
import random
from wirefab_v10 import Fabric, SourceNode, SinkNode, FuncNode
from ratio_exp_v3 import xor_f

def chain(direct, n=14):
    f = Fabric(12, 8, seed=1, detect='quiet', max_attempts=2, banks=True, via=True, direct=direct); c = f.g.cell
    F = f.add_node(FuncNode(c(6, 3), xor_f, 'F')); G = f.add_node(FuncNode(c(7, 3), xor_f, 'G'))
    A = f.add_node(SourceNode(c(5, 3), [random.getrandbits(1) for _ in range(n)], 'A')); B = f.add_node(SourceNode(c(6, 4), [random.getrandbits(1) for _ in range(n)], 'B'))
    C = f.add_node(SourceNode(c(7, 2), [random.getrandbits(1) for _ in range(n)], 'C')); S = f.add_node(SinkNode(c(8, 3), 'S'))
    rs = [f.add_edge(A, F, 'a', start=0), f.add_edge(B, F, 'b', start=20), f.add_edge(F, G, 'a', start=40), f.add_edge(C, G, 'b', start=60), f.add_edge(G, S, 'a', start=80)]
    f.run(max_ticks=3000); return f, rs, (A, B, C, S)

def t_chain_direct():
    f, rs, (A, B, C, S) = chain(True)
    assert all(r.state == 'done' for r in rs), [r.state for r in rs]
    assert all(r.direct is not None and r.path == [] for r in rs), [r.direct for r in rs]
    assert S.recv == [a ^ b ^ c for a, b, c in zip(A.bits, B.bits, C.bits)]
    f.check_clean(); assert f.nlock == 0
def t_chain_without_direct():
    f, rs, _ = chain(False)
    # without direct hand-over the scout routes each touching pair round through a common neighbour: a path of at least one cell
    assert all(r.state == 'done' and r.direct is None and len(r.path) >= 1 for r in rs), [(r.state, r.path) for r in rs]
def t_busy_face_falls_back():
    # both banks of F's face 3 are held by through paths: the direct edge from the neighbour on face 3 cannot be made and falls back to the scout, which has to go round and reach F by another face
    f = Fabric(12, 8, seed=1, detect='quiet', max_attempts=1, banks=True, via=True, direct=True); c = f.g.cell
    F = f.add_node(FuncNode(c(6, 3), xor_f, 'F')); A = f.add_node(SourceNode(c(5, 3), [1, 0, 1, 1], 'A'))
    for L in (0, 1): f.lock[c(6, 3) + L * f.N] = 99; f.in_face[c(6, 3) + L * f.N] = 3; f.out_face[c(6, 3) + L * f.N] = 0; f.nlock += 1
    r = f.add_edge(A, F, 'a', start=0); f.run(max_ticks=400)
    assert r.direct is None and r.state in ('stream', 'done') and len(r.path) >= 1, (r.direct, r.state, r.path)
if __name__ == '__main__':
    random.seed(3)
    for n, fn in sorted(globals().items()):
        if n.startswith('t_'): fn(); print('PASS', n)
