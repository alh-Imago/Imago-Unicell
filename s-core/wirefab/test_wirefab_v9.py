#!/usr/bin/env python3
"""test_wirefab_v9.py - unit tests of the two-bank / two-core model (ledger #1962): crossing on the same faces, a compute cell with a through path on the same face
numbers, two cores in one cell, one node cannot use one face number twice, bits arrive intact, nothing leaks."""
import random
from wirefab_v9 import Fabric, SourceNode, SinkNode, FuncNode
from ratio_exp_v3 import xor_f, bits, val

def mk(W=9, H=9, **kw):
    f = Fabric(W, H, seed=1, detect='quiet', max_attempts=3, banks=True, **kw); return f
def run(f, pairs, n=12):
    srcs = []
    for (a, b) in pairs:
        s = f.add_node(SourceNode(f.g.cell(*a), [random.getrandbits(1) for _ in range(n)], 's%s' % (a,), persistent=False))
        d = f.add_node(SinkNode(f.g.cell(*b), 'k%s' % (b,), persistent=False)); r = f.add_edge(s, d, 'a'); r.sink, r.bits = d, s.bits; srcs.append(r)
    f.run(max_ticks=4000); return srcs

def t_cross_same_faces():
    # a plus shape: two long straight paths cross at the middle; with banks a single cell can carry both on the SAME faces
    f = mk(); rs = run(f, [((0, 4), (8, 4)), ((4, 0), (4, 8))])
    assert all(r.state == 'done' for r in rs), [r.state for r in rs]; f.check_clean()
def t_through_same_numbers():
    # through path (0,4) -> (8,4) is set up FIRST and runs along row 4 through the compute cell (4,4) (faces 3 and 0 on bank 0 or 1);
    # then the operands of F come in along the same row from (2,4)... wait for the through path to be locked: staggered starts, F's operands use the same face numbers on the other bank
    f = mk(); fn = f.add_node(FuncNode(f.g.cell(4, 4), xor_f, 'F'))
    X = f.add_node(SourceNode(f.g.cell(0, 4), [1, 0, 1, 1, 0, 0, 1, 0], 'X')); Y = f.add_node(SinkNode(f.g.cell(8, 4), 'Y'))
    a = f.add_node(SourceNode(f.g.cell(2, 4), [1, 1, 0, 1, 0, 0, 1, 0], 'a')); b = f.add_node(SourceNode(f.g.cell(6, 4), [0, 0, 1, 0, 1, 0, 1, 1], 'b'))
    k = f.add_node(SinkNode(f.g.cell(4, 7), 'k'))
    rt = f.add_edge(X, Y, 'a', start=0); ra = f.add_edge(a, fn, 'a', start=60); rb = f.add_edge(b, fn, 'b', start=120); rk = f.add_edge(fn, k, 'a', start=180)
    f.run(max_ticks=6000)
    assert all(r.state == 'done' for r in (rt, ra, rb, rk)), [r.state for r in (rt, ra, rb, rk)]
    assert Y.recv == X.bits and k.recv == [x ^ y for x, y in zip(a.bits, b.bits)]
    f.check_clean()
def t_one_face_number_once():
    # a core whose both operands could only come through the same neighbour must fail (needs the other face number)
    f = mk(5, 5); fn = f.add_node(FuncNode(f.g.cell(0, 0), xor_f, 'F'))      # corner cell: three neighbours
    f = mk(); fn = f.add_node(FuncNode(f.g.cell(4, 4), xor_f, 'F'))
    a = f.add_node(SourceNode(f.g.cell(2, 4), [1, 0, 1, 1], 'a')); b = f.add_node(SourceNode(f.g.cell(2, 5), [0, 1, 1, 0], 'b'))
    # fence the cell: lock every neighbour of F except face 3's (3,4) in BOTH banks, so both operands can only arrive by face 3
    for fc, n in enumerate(f.g.nb[fn.cell]):
        if fc != 3 and n >= 0:
            for L in (0, 1): f.lock[n + L * f.N] = 99; f.nlock += 1
    ra = f.add_edge(a, fn, 'a', start=0); rb = f.add_edge(b, fn, 'b', start=80)
    f.run(max_ticks=800)
    assert ra.state == 'done' or ra.state == 'stream' or ra.state == 'ready'
    assert rb.state == 'gaveup', rb.state         # the second operand cannot take face 3 again, although bank 1 is free
def t_two_cores():
    f = mk(two_cores=True); c = f.g.cell(4, 4)
    f1 = f.add_node(FuncNode(c, xor_f, 'F1')); f2 = f.add_node(FuncNode(c, xor_f, 'F2'))
    assert f.cell_nodes[c] == [f1, f2]
    try: f.add_node(FuncNode(c, xor_f, 'F3')); assert False
    except AssertionError as e: assert 'busy' in str(e)
    f.remove_node(f2); assert f.cell_nodes[c] == [f1]; f.remove_node(f1); assert c not in f.cell_nodes and not f.is_node[c]
def t_via_hop():
    # a corridor one cell wide in each plane is blocked in plane 0 at one cell and in plane 1 two cells on: only with the vertical link can a path get through
    def corridor(via):
        f = Fabric(9, 1, seed=1, detect='quiet', max_attempts=2, banks=True, via=via)       # one row: every cell has only faces 0 and 3 as neighbours
        f.lock[4] = 99; f.nlock += 1; f.lock[6 + f.N] = 99; f.nlock += 1                     # block plane 0 at cell 4 and plane 1 at cell 6
        a = f.add_node(SourceNode(f.g.cell(0, 0), [1, 0, 1, 1, 0], 'a')); k = f.add_node(SinkNode(f.g.cell(8, 0), 'k'))
        r = f.add_edge(a, k, 'a'); f.run(max_ticks=600); return r, k
    r, k = corridor(False); assert r.state == 'gaveup', r.state
    r, k = corridor(True); assert r.state == 'done' and k.recv == [1, 0, 1, 1, 0], (r.state, k.recv)
if __name__ == '__main__':
    for nme, fn in list(globals().items()):
        if nme.startswith('t_'): fn(); print('ok', nme)
