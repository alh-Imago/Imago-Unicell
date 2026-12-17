#!/usr/bin/env python3
"""wfebuf_check_v1.py (ledger #2063): the same placed programs run in the v21 design and in the v22 --ebuf design (corner-aware kinds, fork cells 7,12,6,13,8); every field of every result must be equal (the buffers are plain wires in the simulation)."""
import sys, os
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); sys.path.insert(0, os.path.dirname(HERE))
import wfgrid_sim_v20 as S, wfplace_v7 as P, wfprog_v10
W, H = 5, 4; kinds = 'IFFFFFFFFFFFFFFFFFFI'; fc = [7, 12, 6, 13, 8]; sl = list(range(20))
mk = lambda eb: S.Design(W, H, kinds=kinds, watch=40, anysink=True, idcell=True, fork=fc, slicein=sl, sliceout=True, framed=True, flag2=True, ebuf=eb)
d0, d1 = mk(False), mk(True); bad = 0; n = 0
for f in ('add3_flagged', 'add3_flagged_one'):
    prog = wfprog_v10.Program(open(os.path.join(HERE, '..', 'programs', f + '.wfp')).read()); inputs = P.sample_inputs(prog, 3)
    for seed in range(1, 9):
        r = P.place(prog, W, H, kinds, seed, (), fc, sl)
        if r is None: continue
        pl, sc, s2 = r; pp = wfprog_v10.PlacedProgram(prog, pl, sc, W, H, inputs, sink2_cell=s2)
        a = d0.run(pp, [(i, 0) for i in range(3)]); b = d1.run(pp, [(i, 0) for i in range(3)]); n += 1
        same = all(x == y for x, y in zip(a, b)); bad += (not same)
        print('%s seed %d: %s | v21 %s | v22 ebuf %s' % (f, seed, 'SAME' if same else 'DIFFERENT', [(q['status'], hex(q['word']), q['setup'], q['data']) for q in a[:1]], [(q['status'], hex(q['word']), q['setup'], q['data']) for q in b[:1]]), flush=True)
print('RESULT:', 'PASS' if bad == 0 else 'FAIL', n, 'placements compared')
