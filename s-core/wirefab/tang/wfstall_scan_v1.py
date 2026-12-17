#!/usr/bin/env python3
"""wfstall_scan_v1.py: run many placement seeds of a program on a build in simulation and print one line per seed: ok/fail, the failing header index, the cells used and how many neighbours each has (corner cells have 2 or 3)."""
import sys, os, json
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); sys.path.insert(0, os.path.dirname(HERE))
import wfplace_v7 as P, wfgrid_sim_v19 as S, wfprog_v10
prog_file, build, a, b = sys.argv[1], sys.argv[2], int(sys.argv[3]), int(sys.argv[4])
man = json.load(open(build + '/' + os.path.basename(build.rstrip('/')) + '.build.json')); W, H = man['w'], man['h']
def deg(c):
    q, r = c % W, c // W; return sum(1 for dq, dr in ((1,0),(-1,0),(0,1),(0,-1),(1,-1),(-1,1)) if 0 <= q+dq < W and 0 <= r+dr < H)
prog = wfprog_v10.Program(open(prog_file).read())
d = S.Design(W, H, kinds=man['kinds'], watch=40, anysink=True, idcell=True, fork=list(man['fork']), slicein=man['slicein'], sliceout=True, framed=True, flag2=True)
inputs = P.sample_inputs(prog, 2)
for seed in range(a, b):
    r = P.place(prog, W, H, man['kinds'], seed, (), man['fork'], man['slicein'])
    if r is None: continue
    pl, sc, s2 = r; pp = wfprog_v10.PlacedProgram(prog, pl, sc, W, H, inputs, sink2_cell=s2)
    res = d.run(pp, [(i, 0) for i in range(len(inputs))]); q = res[0]
    ok = all(x['ok'] and (s2 is None or x.get('word2') == pp.expect2(i, 0)) for i, x in enumerate(res))
    print('seed %2d %s status %d setup %3d failidx %d | %s sink %d s2 %s | deg %s' % (seed, 'OK  ' if ok else 'FAIL', q['status'], q['setup'], q['fail'], ' '.join('%s@%d' % kv for kv in pl.items()), sc, s2, ' '.join('%s%d' % (k, deg(c)) for k, c in list(pl.items()) + [('k', sc)])), flush=True)
