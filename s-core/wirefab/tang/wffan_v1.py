#!/usr/bin/env python3
"""wffan_v1.py (ledger #2072): simulation group for FAN-OUT BY COPIES (wfprog_v12). Corner-aware 5 x 4 registered build (gen_grid_v24 --ebufreg --ids2 design of ledger #2070: kinds IFFF...FI, fork cells 7,12,6,13,8, flag2). Programs: fan_source (a feeds two cores), fan_core3 (a core feeds three cores). Each placement (seeds 1-12, wfplace_v10) is run with 3 input sets; the sink word must equal an independent calculation (plain Python adders on the ORIGINAL program, not the expanded one), not the program evaluator. Also: the one-sink and two-sink programs of before are unchanged by the expansion (text equal)."""
import sys, os
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); sys.path.insert(0, os.path.dirname(HERE))
import wfgrid_sim_v22 as S, wfplace_v10 as P, wfprog_v12 as PR
W, H = 5, 4; kinds = 'IFFFFFFFFFFFFFFFFFFI'; fc = [7, 12, 6, 13, 8]; sl = list(range(20))
d = S.Design(W, H, kinds=kinds, watch=40, anysink=True, idcell=True, fork=fc, slicein=sl, sliceout=True, framed=True, flag2=True, ebufreg=True, ids2=True)
def fan_source(v, m): return (((v['a'] + v['b']) & m) + ((v['a'] + v['c']) & m)) & m, None
def fan_core3(v, m):
    x = (~v['a']) & m; y = (x + v['c']) & m; z = x ^ v['d']
    return (y + z) & m, x
INDEP = {'fan_source': fan_source, 'fan_core3': fan_core3}
bad = 0; n = 0
for f in ('fan_source', 'fan_core3'):
    prog = PR.Program(open(os.path.join(HERE, '..', 'programs', f + '.wfp')).read()); inputs = P.sample_inputs(prog, 3)
    m = (1 << prog.data_width) - 1; good = 0; tot = 0
    print('%s: copies %s; cells needed %d' % (f, prog.copyof, len(prog.nodes) - sum(1 for x in prog.nodes.values() if x.get('const'))), flush=True)
    for seed in range(1, 13):
        r = P.place(prog, W, H, kinds, seed, (), fc, sl)
        if r is None: continue
        pl, sc, s2 = r; pp = PR.PlacedProgram(prog, pl, sc, W, H, inputs, sink2_cell=s2); res = d.run(pp, [(i, 0) for i in range(len(inputs))])
        ok = all(q['ok'] and q['word'] == INDEP[f](inputs[i], m)[0] and (INDEP[f](inputs[i], m)[1] is None or q['word2'] == INDEP[f](inputs[i], m)[1]) for i, q in enumerate(res)); tot += 1; good += ok
        if not ok: print('   FAIL seed %d placement %s: %s expected %s' % (seed, pl, [(q['status'], hex(q['word']), hex(q.get('word2') or 0)) for q in res], [tuple(hex(z) if z is not None else None for z in INDEP[f](inputs[i], m)) for i in range(len(inputs))]))
    print('%s: %d of %d placements right (independent calculation)' % (f, good, tot), flush=True); bad += (good != tot or tot == 0); n += tot
for f in ('add3_flagged', 'add3_flagged_ids'):
    t = open(os.path.join(HERE, '..', 'programs', f + '.wfp')).read(); nt, co = PR.expand(t); same = (nt == t and not co); print('%s unchanged by the expansion: %s' % (f, same)); bad += (not same)
print('RESULT:', 'PASS' if bad == 0 else 'FAIL', n, 'placements')
sys.exit(1 if bad else 0)
