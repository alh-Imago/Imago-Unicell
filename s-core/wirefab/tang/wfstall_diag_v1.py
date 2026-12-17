#!/usr/bin/env python3
"""wfstall_diag_v1.py (ledger #2061 work): for each preload seed of a flagged program print the placement, the header list (cell to cell) and what the simulation says (headers locked, index of the failing header)."""
import sys, os
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); sys.path.insert(0, os.path.dirname(HERE))
import json, wfplace_v6 as P, wfgrid_sim_v19 as S
from wfprog_v10 import PlacedProgram
prog_file, build = sys.argv[1], sys.argv[2]; seeds = [int(x) for x in sys.argv[3].split(',')]
man = json.load(open(build + '/' + os.path.basename(build.rstrip('/')) + '.build.json'))
W, H = man['w'], man['h']; kinds = man['kinds']; fc = man['fork']
import wfprog_v10; prog = wfprog_v10.Program(open(prog_file).read())
d = S.Design(W, H, kinds=kinds, watch=40, anysink=True, idcell=True, fork=list(fc), slicein=man['slicein'], sliceout=True, framed=True, flag2=True)
inputs = P.sample_inputs(prog, 3)
for seed in seeds:
    pl, sc, s2 = P.place(prog, W, H, kinds, seed, (), fc, man.get('slicein', []))
    pp = PlacedProgram(prog, pl, sc, W, H, inputs, sink2_cell=s2)
    res = d.run(pp, [(i, 0) for i in range(len(inputs))])
    print('seed', seed, 'place', pl, 'sink', sc, 'sink2', s2)
    print('  headers (src,dst,port):', prog.headers())
    for q in res[:1]: print('  status', q['status'], 'stalled', q['stalled'], 'setup', q['setup'], 'headers locked', q['headers'], 'fail idx', q['fail'], 'sink cell', q['sink'])
