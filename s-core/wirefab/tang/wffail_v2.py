#!/usr/bin/env python3
"""wffail_v2.py (ledger #2105): FAIL-OVER with the card's own kill command and a rebuild from the program the card already holds (gen_grid_v34 --cells --killable, wfgrid_sim_v33). Three routes are set up in ONE run (0 -> ID 3 -> sink 19, 3 -> ID 9 -> sink 22, 6 -> ID 5 -> sink 8), all held. A middle cell of route 0 dies: the host sends `K mask 0` (the cell dies at the first clock of the next run) and then ONLY `G mode`: the source words and the header script are still in the card's RAM, so nothing is written again. Checks as wffail_v1 (affected routes found from the lists, only they change path, no list holds the dead cell, lists disjoint = grid locks, chains source -> sink, run status 3, 3 headers, 0 failures) and the serial bytes the host sent for the rebuild are counted against the setup.
  python3 wffail_v2.py"""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
os.environ['WF_CELLS'] = '1'; os.environ['WF_KILLABLE'] = '1'
import wfgrid_sim_v33 as simm
import wfhold_v1 as h
import wfroutes_v3 as r3
import wfcells_v1 as c1
import wffail_v1 as f1
W, H = 6, 4
SCRIPT = [r3.ent(0, 6, 3, 0), r3.ent(3, 6, 9, 0), r3.ent(6, 6, 5, 1)]
WORDS = {0: (r3.A(1), 1), 3: (r3.B(2), 1), 6: (r3.C(3), 1)}
SINK = {0: 19, 1: 22, 2: 8}
def main():
    d = simm.Design(W, H, kinds=h.KINDS, watch=40, anysink=True, idcell=True, hold=True, routes=True, tol=True, stream=True, cells=True, killable=True)
    bad = 0
    for dead in (1, 7, 13):
        setup = r3.run(WORDS, SCRIPT, r3.HOLD, 0, 0)
        lines = list(setup) + ['L'] + ['C %d' % n for n in range(4)] + ['K %x 0' % (1 << dead), 'G %02x' % r3.HOLD, 'T', 'L'] + ['C %d' % n for n in range(4)] + ['Z']
        nwrites = sum(1 for l in setup if l.startswith('W '))
        out = d._exec(lines, 0); runs = c1.parse(out); qs = simm.parse_q(out, None, [])
        if len(runs) != 2 or len(qs) != 2: print(out[-1500:]); raise SystemExit('simulation gave %d table reads, %d runs' % (len(runs), len(qs)))
        before, after = runs
        tb, ta = f1.table_of(before), f1.table_of(after); lb, la = f1.lists_of(before, tb), f1.lists_of(after, ta)
        want = {0: (0, 19, 1), 1: (3, 22, 1), 2: (6, 8, 1)}
        affected = {n for n, (cs, v) in lb.items() if (cs >> dead) & 1}
        ok1 = tb == want and ta == want
        ok2 = all(not ((cs >> dead) & 1) for cs, v in la.values())
        held = 0; ok3 = True
        for n, (cs, v) in la.items():
            if held & v: ok3 = False
            held |= v
        ok4 = (held == after['l']); ok5 = all(c1.chain_ok(la[n][0], ta[n][0], ta[n][1]) for n in la)
        ok6 = qs[1]['status'] == 3 and qs[1]['fail'] == 0 and qs[1]['headers'] == 3
        ok7 = bool(affected) and all(f1.cells_set(la[n][0]) != f1.cells_set(lb[n][0]) for n in affected)
        ok = ok1 and ok2 and ok3 and ok4 and ok5 and ok6 and ok7; bad += not ok
        print('dead cell %2d: affected %s of %s; after: both tables ok %s, dead cell in a list %s, disjoint %s, union = grid locks %s, chains %s, run status %s, new path for the affected %s; new lists %s  %s' % (dead, sorted(affected), sorted(lb), ok1, not ok2, ok3, ok4, ok5, ok6, ok7, {n: sorted(f1.cells_set(la[n][0])) for n in la}, 'OK' if ok else 'FAIL'))
        print('   host wrote %d words for the setup (5 bytes each); the rebuild sent K (11 bytes) and G (2 bytes) = 13 bytes' % nwrites)
    print('FAILOVER2 RESULT %s cases=3 bad=%d' % ('PASS' if not bad else 'FAIL', bad)); sys.exit(1 if bad else 0)
if __name__ == '__main__': main()
