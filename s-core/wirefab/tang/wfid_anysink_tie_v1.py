#!/usr/bin/env python3
"""wfid_anysink_tie_v1.py (ledger #2029): the TIE case of the any-sink route: a source with two sinks at the SAME distance (grid 5 x 3, sources at cells 0 and 2, sinks at 10 and 12; cell 2 is 2 steps from both). Prints what happens (status, sink taken, word, leftover state, clocks in which two sinks answered). Simulation only."""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import wfgrid_sim_v7 as simm, wfid_anysink_v1 as m
W, H = 5, 3; KINDS = 'SWSWW' + 'WWWWW' + 'KWKWW'
m.W, m.H, m.KINDS = W, H, KINDS; m.SRCS = [0, 2]; m.SNKS = [10, 12]
scen = [[2], [0], [2, 0], [0, 2]]; prog = m.AnyProg(scen); d = simm.Design(W, H, kinds=KINDS, watch=40, anysink=True); seen = []; orig = d._exec
def ex(*a, **k): o = orig(*a, **k); seen.append(o); return o
d._exec = ex
R = d.run(prog, [(i, 0) for i in range(len(scen))]); bad = 0
for i, (L, r) in enumerate(zip(scen, R)):
    right = bool(r['status'] == 3 and r['word'] == prog.expect(i, 0)); bad += not right
    print('route %-5s status %d sink %2d word %04x (expected %04x) header phase %d  %s' % ('+'.join(map(str, L)), r['status'], r['sink'], r['word'], prog.expect(i, 0), r['setup'], 'OK' if right else 'FAILED'))
dbl = sum(sum(1 for ln in o.splitlines() if ln.startswith('ANYSINK_HDR') and ln.split()[-1].count('1') > 1) for o in seen); print('ties seen (two sinks answering in the same clock, one granted): %d' % dbl)
print('TIE RESULT %s bad=%d ties=%d' % ('PASS' if not bad else 'FAIL', bad, dbl))
