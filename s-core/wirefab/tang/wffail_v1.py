#!/usr/bin/env python3
"""wffail_v1.py (ledger #2104): FAIL-OVER in the RTL simulation on the design with the bitmap cell lists (gen_grid_v33 --cells, wfgrid_sim_v31). Two routes are held (0 -> sink 19, 3 -> sink 22). Then a cell that route 0 passes through dies (testbench command g: the cell stops answering). The host
  1  reads the table and the cell lists (T, C n) and finds the AFFECTED routes: those whose list holds the dead cell (the others are untouched)
  2  rebuilds: ONE plain run (the cells are reset, so every held route is dropped) with the headers of ALL routes again, the dead cell dead from the first clock. (A broken route cannot be released selectively: its release signal stops at the dead cell and the cells beyond it, and the sink, would stay locked.)
Checks after the rebuild: the table has both routes held with the same source and sink; no list holds the dead cell; the lists together are exactly the locked cells of the grid (command L), disjoint; every list is one connected chain from its source to its sink; the sink got a word of each route (status of the run); the affected route took a DIFFERENT path than before; the unaffected route is the same path or any other valid one (reported, not required).
Dead cell: every middle cell of route 0 in turn (cells 1, 7, 13 of the 6 x 4 grid), one dead cell per case.
  python3 wffail_v1.py"""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
os.environ['WF_CELLS'] = '1'
import wfgrid_sim_v31 as simm
import wfhold_v1 as h
import wfroutes_v3 as r3
import wfcells_v1 as c1
W, H = 6, 4
def lists_of(run, tab):
    out = {}
    for n in range(4):
        if n in tab:
            fl, a, b = run['c'][n]; out[n] = (a | b, c1.vec(a, b))
    return out
def table_of(run):
    tab = {}
    for i in range(8):
        f, s, k = run['raw'][3 * i:3 * i + 3]
        if f & 128: tab[i] = (s, k, (f >> 6) & 1)
    return tab
def cells_set(m): return {c for c in range(W * H) if (m >> c) & 1}
BASE = [r3.R[0], r3.R[1]]   # R1 HOLD 0 -> ID 3 ; R2 KEEP+HOLD 3 -> ID 9 at route 1
REB = ('REBUILD', {0: (r3.A(1), 1), 3: (r3.B(2), 1)}, [r3.ent(0, 6, 3, 0), r3.ent(3, 6, 9, 1)], r3.HOLD, 0, 0)
def main():
    d = simm.Design(W, H, kinds=h.KINDS, watch=40, anysink=True, idcell=True, hold=True, routes=True, tol=True, stream=True, cells=True)
    bad = 0
    for dead in (1, 7, 13):
        lines = []
        for r in BASE: lines += r3.run(r[1], r[2], r[3], r[4], r[5]) + ['L'] + ['C %d' % n for n in range(4)]
        reb = r3.run(REB[1], REB[2], REB[3], REB[4], REB[5]); assert reb[-2].startswith('G ')
        reb[-2] = 'g %02x 0 %x' % (REB[3], 1 << dead)
        lines += reb + ['L'] + ['C %d' % n for n in range(4)]
        out = d._exec(lines, 0); runs = c1.parse(out); qs = simm.parse_q(out, None, [])
        if len(runs) != 3: print(out[-1500:]); raise SystemExit('simulation gave %d table reads' % len(runs))
        before, after = runs[1], runs[2]
        tb, ta = table_of(before), table_of(after); lb, la = lists_of(before, tb), lists_of(after, ta)
        affected = {n for n, (cs, v) in lb.items() if (cs >> dead) & 1}; untouched = set(lb) - affected
        ok1 = tb == {0: (0, 19, 1), 1: (3, 22, 1)}
        ok2 = ta == {0: (0, 19, 1), 1: (3, 22, 1)}
        ok3 = all(not ((cs >> dead) & 1) for cs, v in la.values())
        held = 0; ok4 = True
        for n, (cs, v) in la.items():
            if held & v: ok4 = False
            held |= v
        ok5 = (held == after['l'])
        ok6 = all(c1.chain_ok(la[n][0], ta[n][0], ta[n][1]) for n in la)
        ok7 = qs[-1]['status'] == 3 and qs[-1]['fail'] == 0 and qs[-1]['headers'] == 2
        ok8 = all(cells_set(la[n][0]) != cells_set(lb[n][0]) for n in affected)
        ok = ok1 and ok2 and ok3 and ok4 and ok5 and ok6 and ok7 and ok8 and bool(affected); bad += not ok
        print('dead cell %2d: before lists %s, affected %s untouched %s; after: table %s, dead cell in a list %s, disjoint %s, union = grid locks %s, chains %s, affected took another path %s; new lists %s  %s' % (dead, {n: sorted(cells_set(lb[n][0])) for n in lb}, sorted(affected), sorted(untouched), 'ok' if ok2 else ta, not ok3, ok4, ok5, ok6, ok8, {n: sorted(cells_set(la[n][0])) for n in la}, 'OK' if ok else 'FAIL'))
        print('   run status (rebuild): %s' % {k: qs[-1][k] for k in ('status', 'word', 'sink', 'headers', 'fail')})
    print('FAILOVER RESULT %s cases=3 bad=%d' % ('PASS' if not bad else 'FAIL', bad)); sys.exit(1 if bad else 0)
if __name__ == '__main__': main()
