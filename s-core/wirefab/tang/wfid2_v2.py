#!/usr/bin/env python3
"""wfid2_v2.py (ledger #2070): simulation group for the SECOND SINK BY ID (gen_grid_v23 --ids2, wfprog_v11). Corner-aware 5 x 4 build kinds, fork cells 7,12,6,13,8, flag2, ebufreg (registered group copies, gen_grid_v24).
 V1 both sinks by ID, V2 one sink by ID, V3 sink by cell + second sink by ID, V4 sink by ID + second sink by cell: placements seeds 1-6 (wfplace_v8), 3 input sets each; right = words equal AND the cell that answered equals the placed sink cell (first and second).
 N1 an ID that no sink holds (the fork header changed to 77): the header must be refused.
 R  programs without IDs on the ids2 design give the same results (every field) as on the v20 design (no ids2)."""
import sys, os
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); sys.path.insert(0, os.path.dirname(HERE))
import wfgrid_sim_v22 as S, wfplace_v8 as P, wfprog_v11 as PR
W, H = 5, 4; kinds = 'IFFFFFFFFFFFFFFFFFFI'; fc = [7, 12, 6, 13, 8]; sl = list(range(20))
d = S.Design(W, H, kinds=kinds, watch=40, anysink=True, idcell=True, fork=fc, slicein=sl, sliceout=True, framed=True, flag2=True, ebufreg=True, ids2=True)
BASE = 'program t\nflagged\nwidth 20\nsource a slice inc\nsource b\nsource c\ncore x = add a b\ncore y = add x c\n'
TEXTS = {'V1 both by ID': open(os.path.join(HERE, '..', 'programs', 'add3_flagged_ids.wfp')).read(),
         'V2 one sink by ID': open(os.path.join(HERE, '..', 'programs', 'add3_flagged_id1.wfp')).read(),
         'V3 sink by cell, second by ID': BASE + 'sink y slice not\nsink2 x id 33 slice negate\n',
         'V4 sink by ID, second by cell': BASE + 'sink y id 5 slice not\nsink2 x slice negate\n'}
bad = 0; n = 0
def runp(prog, seed, inputs):
    r = P.place(prog, W, H, kinds, seed, (), fc, sl)
    if r is None: return None
    pl, sc, s2 = r; pp = PR.PlacedProgram(prog, pl, sc, W, H, inputs, sink2_cell=s2)
    return pp, sc, s2, d.run(pp, [(i, 0) for i in range(len(inputs))])
for name, text in TEXTS.items():
    prog = PR.Program(text); inputs = P.sample_inputs(prog, 3); good = 0; tot = 0
    for seed in range(1, 7):
        o = runp(prog, seed, inputs)
        if o is None: continue
        pp, sc, s2, res = o; tot += 1
        ok = all(q['ok'] and q['sink'] == sc and (prog.sink2 is None or (q['sink2'] == s2 and q['word2'] == pp.expect2(i, 0))) for i, q in enumerate(res))
        good += ok
        if not ok: print('   FAIL seed %d placement %s sink %s s2 %s: %s' % (seed, pp.place, sc, s2, [(q['status'], hex(q['word']), q['sink'], q['sink2']) for q in res]))
    print('%s: %d of %d placements right' % (name, good, tot), flush=True); bad += (good != tot); n += tot
# N1: an ID nobody holds
prog = PR.Program(TEXTS['V1 both by ID']); inputs = P.sample_inputs(prog, 2); r = P.place(prog, W, H, kinds, 1, (), fc, sl); pl, sc, s2 = r
pp = PR.PlacedProgram(prog, pl, sc, W, H, inputs, sink2_cell=s2)
for i, w_ in enumerate(pp.script):
    if ((w_ >> 16) & 3) == 3: pp.script[i] = (w_ & ~255) | 77
res = d.run(pp, [(0, 0)])[0]
refused = (not res['status'] & 1) and res['fail'] < len(pp.script) and ((pp.script[res['fail']] >> 16) & 3) == 3
print('N1 unknown second-sink ID 77: status %d, failing header %d -> %s' % (res['status'], res['fail'], 'refused (as it must)' if refused else 'NOT refused'), flush=True); bad += (not refused)
# R: no-ID programs, ids2 design against the earlier design
d0 = S.Design(W, H, kinds=kinds, watch=40, anysink=True, idcell=True, fork=fc, slicein=sl, sliceout=True, framed=True, flag2=True, ebuf=True)
same = 0; tot = 0
for f in ('add3_flagged', 'add3_flagged_one'):
    prog = PR.Program(open(os.path.join(HERE, '..', 'programs', f + '.wfp')).read()); inputs = P.sample_inputs(prog, 3)
    for seed in range(1, 5):
        r = P.place(prog, W, H, kinds, seed, (), fc, sl)
        if r is None: continue
        pl, sc, s2 = r; pp = PR.PlacedProgram(prog, pl, sc, W, H, inputs, sink2_cell=s2); a = d0.run(pp, [(i, 0) for i in range(3)]); b = d.run(pp, [(i, 0) for i in range(3)]); tot += 1; same += all({k: v for k, v in x.items() if k not in ('setup', 'total')} == {k: v for k, v in y.items() if k not in ('setup', 'total')} for x, y in zip(a, b))
print('R no-ID programs, ids2 design against the earlier design: %d of %d placements equal in every field but the header clocks (setup, total)' % (same, tot)); bad += (same != tot)
print('RESULT:', 'PASS' if bad == 0 else 'FAIL')
sys.exit(1 if bad else 0)
