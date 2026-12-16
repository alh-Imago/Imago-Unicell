#!/usr/bin/env python3
"""wfmon_v1.py (ledger #2044): the MONITOR second output in the RTL simulation (gen_grid_v14 --anysink --idcell --fork 14 [--monitor], cell wf_mut2_v15, core wf_func_v7, wfgrid_sim_v12). Same 5 x 4 grid and add3 placement as wffork_v1 (y@14, first sink 14), second sink 19.
  M1  monitor, both sinks always ready (mode 0): both words right, no overrun, status 3
  M2  monitor, the SECOND sink ready one clock in four (mode 8): the first sink's word right and its data phase the same as in M1 (the main line is not disturbed), overrun flag set, the second word is incomplete
  M3  the same slow second sink on the multicast build (no --monitor): both words right, but the data phase is longer (the slow sink holds the main line back): the contrast
  M4  monitor, both sinks stalling together (mode 1, 3, 5): both words right, no overrun (the sinks stall at the same clocks)
  M5  monitor build, program without a second sink: as before, no fork header, no overrun
  python3 wfmon_v1.py"""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import wfgrid_sim_v12 as simm, wfprog_v4 as wp
import wffork_v1 as base
W, H = base.W, base.H
def run(d, sink2, ins, mode=0):
    P = wp.Program(base.TEXT + ('sink2 y\n' if sink2 is not None else '')); pp = wp.PlacedProgram(P, base.PLACE, base.SINK1, W, H, ins, sink2_cell=sink2)
    return pp, d.run(pp, [(i, 0) for i in range(len(ins))], mode=mode)
def main():
    mon = simm.Design(W, H, watch=40, anysink=True, idcell=True, fork=[14], monitor=True); mc = simm.Design(W, H, watch=40, anysink=True, idcell=True, fork=[14]); bad = 0; ins = base.inputs(4, 1); S2 = 19
    def chk(name, cond, extra=''):
        nonlocal bad; bad += not cond; print('%s: %s %s' % (name, 'OK' if cond else 'FAILED', extra))
    pp, R = run(mon, S2, ins, 0); m1 = R
    chk('M1 monitor, both ready', all(r['status'] == 3 and r['word'] == pp.expect(i, 0) and r['word2'] == pp.expect2(i, 0) and r['fork'] and not r['ovr'] for i, r in enumerate(R)), '(data phase %d, status %s)' % (R[0]['data'], sorted(set(r['status'] for r in R))))
    pp, R = run(mon, S2, ins, 8)
    ok1 = all((r['status'] & 3) == 3 and r['word'] == pp.expect(i, 0) for i, r in enumerate(R)); same = all(r['data'] == m1[i]['data'] for i, r in enumerate(R)); ov = all(r['ovr'] for r in R); incomplete = all(r['word2'] != pp.expect2(i, 0) for i, r in enumerate(R))
    chk('M2 monitor, slow second sink', ok1 and same and ov and incomplete, '(first word right in all: %s; data phase same as M1: %s [%s]; overrun flag: %s; second word wrong: %s; status %s; second words %s)' % (ok1, same, ' '.join(str(r['data']) for r in R), ov, incomplete, sorted(set(r['status'] for r in R)), ' '.join('%04x' % (r['word2'] or 0) for r in R)))
    pp, R3 = run(mc, S2, ins, 8)
    ok3 = all(r['status'] == 3 and r['word'] == pp.expect(i, 0) and r['word2'] == pp.expect2(i, 0) for i, r in enumerate(R3)); longer = all(r['data'] > m1[i]['data'] for i, r in enumerate(R3))
    chk('M3 multicast, slow second sink', ok3 and longer, '(both words right: %s; data phase longer than M1: %s [%s clocks against %s])' % (ok3, longer, ' '.join(str(r['data']) for r in R3), ' '.join(str(r['data']) for r in m1)))
    for md in (1, 3, 5):
        pp, R = run(mon, S2, ins, md); chk('M4 monitor, both stalling, mode %d' % md, all(r['status'] == 3 and r['word'] == pp.expect(i, 0) and r['word2'] == pp.expect2(i, 0) and not r['ovr'] for i, r in enumerate(R)), '(data phase %d)' % R[0]['data'])
    pp, R = run(mon, None, ins, 0); chk('M5 monitor build, no second sink', all(r['status'] == 3 and r['word'] == pp.expect(i, 0) and not r['fork'] and not r['ovr'] for i, r in enumerate(R)))
    print('MONITOR RESULT %s bad=%d' % ('PASS' if not bad else 'FAIL', bad))
if __name__ == '__main__': main()
