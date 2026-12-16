#!/usr/bin/env python3
"""wfslice_v2.py (ledger #2051): wfslice_v1.py (left as is) with the slice operation in the HEADER (gen_grid_v17 --slicein 4 --sliceout, wf_hdr_eng_v2, wfprog_v8, wfgrid_sim_v15; fork on cell 14), hand placed: x = a + b (a in cell 4, b in cell 8, x on fork cell 14), first sink cell 13, second sink cell 14 (both the result x). The operation is written into bits 24:22 of the header word (the source route for the in-slice, the sink route for each out-slice).\n  G  the sinks on other cells (2 and 19): the out-slice is not tied to a sink cell
  A  for each operation 1..6: the in-slice on source a: sink words = a' + b (a' = op(a)), both sinks
  B  for each operation: the out-slice on the first sink only: sink 1 = op(a + b), sink 2 = a + b
  C  the out-slice on the second sink only
  D  all three at once (different operations)
  E  op 0 and op 7 (off): plain sums;  F  with the sinks stalling (modes 1, 3, 5, 7) and op 3 on all three
  python3 wfslice_v1.py"""
import os, sys, random
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import wfgrid_sim_v15 as simm, wfprog_v8 as wp
W, H, N = 5, 4, 16; M = (1 << N) - 1
def sl(op, v):
    """Python model: op over the bits of v, least significant first, N bits"""
    if op in (0, 7): return v
    out = 0; st = 0
    for t in range(N):
        a = (v >> t) & 1
        if op == 1: o, ns = 1 - a, 0
        elif op == 2: o, ns = st, a
        elif op == 3: o, ns = a ^ st, st | a
        elif op == 4: o, ns = a ^ st, a ^ st
        elif op == 5: o, ns = a | st, a | st
        elif op == 6: o, ns = 1 - (a ^ st), (1 - a) | st
        out |= o << t; st = ns
    return out
NAMES = {1: 'not', 2: 'delay', 3: 'negate', 4: 'xor', 5: 'or', 6: 'inc'}
r = random.Random(9); I = [{'a': r.randrange(1 << 16), 'b': r.randrange(1 << 16)} for _ in range(5)] + [{'a': 0, 'b': 0}, {'a': 0xffff, 'b': 1}, {'a': 1, 'b': 0}]
assert all(sl(op, v) == wp.slice_word(op, v, N) for op in range(8) for v in (0, 1, 0x1234, 0xffff, 0x8001))      # the model here and the one in wfprog_v7 agree
def run(d, ops, mode=0, cells=(13, 14)):
    f = lambda op: (' slice ' + NAMES[op]) if op in NAMES else ''
    P = wp.Program('program add2tap\nwidth 16\nsource a%s\nsource b\ncore x = add a b\nsink x%s\nsink2 x%s\n' % (f(ops[0]), f(ops[1]), f(ops[2])))
    pp = wp.PlacedProgram(P, {'a': 4, 'b': 8, 'x': 14}, cells[0], W, H, I, sink2_cell=cells[1]); R = d.run(pp, [(i, 0) for i in range(len(I))], mode=mode); good = True
    for i, q in enumerate(R):
        s = (sl(ops[0], I[i]['a']) + I[i]['b']) & M
        good &= q['status'] == 3 and q['word'] == sl(ops[1], s) and q['word2'] == sl(ops[2], s) and q['fork'] and q['word'] == pp.expect(i, 0) and q['word2'] == pp.expect2(i, 0)
    return good, R
def main():
    d = simm.Design(W, H, watch=40, anysink=True, idcell=True, fork=[14], slicein=[4], sliceout=True); bad = 0
    def say(name, good, R): nonlocal bad; bad += not good; print('%-52s %s (data phase %d clocks)' % (name, 'OK' if good else 'FAILED', R[0]['data']))
    for op in range(1, 7): g, R = run(d, (op, 0, 0)); say('A in-slice op %d on source a' % op, g, R)
    for op in range(1, 7): g, R = run(d, (0, op, 0)); say('B out-slice op %d on the first sink' % op, g, R)
    for op in range(1, 7): g, R = run(d, (0, 0, op)); say('C out-slice op %d on the second sink' % op, g, R)
    for ops in ((1, 3, 6), (2, 4, 5), (6, 2, 3)): g, R = run(d, ops); say('D all three: ops %s' % (ops,), g, R)
    for ops in ((0, 0, 0),): g, R = run(d, ops); say('E off: ops %s' % (ops,), g, R)
    for ops in ((1, 3, 6), (6, 2, 4)): g, R = run(d, ops, cells=(2, 19)); say('G sinks on cells 2 and 19: ops %s' % (ops,), g, R)
    for mode in (1, 3, 5, 7): g, R = run(d, (3, 3, 3), mode=mode); say('F op 3 on all three, stall mode %d' % mode, g, R)
    print('SLICE RESULT %s bad=%d' % ('PASS' if not bad else 'FAIL', bad))
if __name__ == '__main__': main()
