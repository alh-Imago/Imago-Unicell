#!/usr/bin/env python3
"""wftwo_v1.py (ledger #2074): simulation group for TWO INDEPENDENT PROGRAMS in one file (one read at the first sink, one at the second sink through its fork output) on the registered build design (gen_grid_v24, #2070). Programs two_progs (3+2 ... cores x,p / w,q) and two_progs_fan (program 1 uses fan-out by copies, #2072). Seeds 1-12 (wfplace_v10), 3 input sets each. Right = BOTH sink words equal an independent Python calculation of each program on its own AND the cells that answered are the placed sink cells."""
import sys, os
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); sys.path.insert(0, os.path.dirname(HERE))
import wfgrid_sim_v22 as S, wfplace_v10 as P, wfprog_v12 as PR
W, H = 5, 4; kinds = 'IFFFFFFFFFFFFFFFFFFI'; fc = [7, 12, 6, 13, 8]; sl = list(range(20))
d = S.Design(W, H, kinds=kinds, watch=40, anysink=True, idcell=True, fork=fc, slicein=sl, sliceout=True, framed=True, flag2=True, ebufreg=True, ids2=True)
def two(v, m): return ((v['a'] + v['b']) + v['c']) & m, ((v['d'] ^ v['e']) & v['f']) & m
def twofan(v, m): return (((v['a'] + v['b']) & m) + ((v['a'] + v['c']) & m)) & m, ((v['d'] ^ v['e']) & v['f']) & m
bad = 0; n = 0
for f, fn in (('two_progs', two), ('two_progs_fan', twofan)):
    prog = PR.Program(open(os.path.join(HERE, '..', 'programs', f + '.wfp')).read()); inputs = P.sample_inputs(prog, 3); m = (1 << prog.data_width) - 1; good = 0; tot = 0
    for seed in range(1, 13):
        r = P.place(prog, W, H, kinds, seed, (), fc, sl)
        if r is None: continue
        pl, sc, s2 = r; pp = PR.PlacedProgram(prog, pl, sc, W, H, inputs, sink2_cell=s2); res = d.run(pp, [(i, 0) for i in range(len(inputs))]); tot += 1
        ok = all(q['status'] == 3 and q['word'] == fn(inputs[i], m)[0] and q['word2'] == fn(inputs[i], m)[1] and q['sink'] == sc and q['sink2'] == s2 for i, q in enumerate(res)); good += ok
        if not ok: print('   FAIL seed %d placement %s: %s expected %s' % (seed, pl, [(q['status'], hex(q['word']), hex(q['word2'] or 0), q['sink'], q['sink2']) for q in res], [tuple(hex(z) for z in fn(inputs[i], m)) for i in range(len(inputs))]))
    print('%s: %d of %d placements right (both programs, independent calculation)' % (f, good, tot), flush=True); bad += (good != tot or tot == 0); n += tot
print('RESULT:', 'PASS' if bad == 0 else 'FAIL', n, 'placements'); sys.exit(1 if bad else 0)
