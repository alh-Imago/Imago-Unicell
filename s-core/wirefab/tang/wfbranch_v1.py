#!/usr/bin/env python3
"""wfbranch_v1.py (ledger #2046): BRANCH in simulation: x = a + b splits; branch 1: y = x + c -> sink; branch 2: z = not x -> second sink (through z's own fork output). Two fork cells (x and z). Hand placement (no placer yet). python3 wfbranch_v1.py"""
import os, sys, random
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import wfgrid_sim_v13 as simm, wfprog_v6 as wp
W, H = 5, 4
P = wp.Program('program br\nwidth 16\nsource a\nsource b\nsource c\ncore x = add a b\ncore y = add x c\ncore z = not x\nsink y\nsink2 z\n')
r = random.Random(5); I = [{'a': r.randrange(1 << 14), 'b': r.randrange(1 << 14), 'c': r.randrange(1 << 14)} for _ in range(4)]
d = simm.Design(W, H, watch=40, anysink=True, idcell=True, fork=[14, 9])
for k, (place, sc, s2) in enumerate((
    ({'a': 18, 'b': 13, 'c': 8, 'x': 14, 'y': 13, 'z': 9, '_z_z': 4}, 19, 3),
    ({'a': 18, 'b': 13, 'c': 8, 'x': 14, 'y': 13, 'z': 9, '_z_z': 14}, 19, 3),
    ({'a': 15, 'b': 16, 'c': 17, 'x': 14, 'y': 18, 'z': 9, '_z_z': 5}, 19, 3))):
    try:
        pp = wp.PlacedProgram(P, place, sc, W, H, I, sink2_cell=s2); R = d.run(pp, [(i, 0) for i in range(len(I))])
        print('placement %d: status %s sink %s (want %s) sink2 %s (want %s) fork %s header %d data %d' % (k + 1, [x['status'] for x in R], ['%04x' % x['word'] for x in R], ['%04x' % pp.expect(i, 0) for i in range(4)], ['%04x' % x['word2'] for x in R], ['%04x' % pp.expect2(i, 0) for i in range(4)], R[0]['fork'], R[0]['setup'], R[0]['data']))
    except Exception as e: print('placement %d error: %s' % (k + 1, str(e)[:150]))
