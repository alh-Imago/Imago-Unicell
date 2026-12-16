#!/usr/bin/env python3
"""wfshare_v1.py: does a source sharing a cell with its core skip the route? Program add2 (x = a + b, sink x) on the 5x4 fork grid, source a in the SAME cell as core x or in another cell; header clocks and data clocks compared. python3 wfshare_v1.py"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import wfgrid_sim_v11 as simm, wfprog_v5 as wp
W, H = 5, 4
P = wp.Program('program add2\nwidth 16\nsource a\nsource b\ncore x = add a b\nsink x\n')
I = [{'a': 1234, 'b': 4321}, {'a': 40000, 'b': 30000}]
d = simm.Design(W, H, watch=40, anysink=True, idcell=True, fork=[14])
for name, place, sc in (('a and x in the same cell 14', {'x': 14, 'a': 14, 'b': 9}, 13), ('a and x in the same cell, b too', {'x': 14, 'a': 14, 'b': 14}, 13), ('a next to x (cell 13)', {'x': 14, 'a': 13, 'b': 9}, 19), ('a far from x (cell 0)', {'x': 14, 'a': 0, 'b': 9}, 19)):
    try:
        pp = wp.PlacedProgram(P, place, sc, W, H, I); R = d.run(pp, [(0, 0), (1, 0)])
        print('%-34s status %d words %s expect %s header %d data %d' % (name, R[0]['status'], ['%04x' % r['word'] for r in R], ['%04x' % pp.expect(i, 0) for i in (0, 1)], R[0]['setup'], R[0]['data']))
    except Exception as e: print('%-34s refused/error: %s' % (name, str(e)[:120]))
