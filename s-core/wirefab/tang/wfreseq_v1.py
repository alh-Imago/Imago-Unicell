#!/usr/bin/env python3
"""wfreseq_v1.py (ledger #2115): REBUILD FROM THE ROUTE TABLE ALONE, routes set up in SEPARATE runs (the case #2105 left open). No hardware change: gen_grid_v34 --cells --killable, wfgrid_sim_v33, 6 x 4.
Three routes are set up in three runs (route 0 HOLD; route 1 KEEP+HOLD; route 2 KEEP+HOLD), each run carries only its own header. The host reads the table (T) and the cell lists (C n), K kills one cell, and the host builds a NEW script from the table alone: one header per held route, source = the table's source, destination = the table's SINK CELL (id_mode bit 21 set), and runs it as one HOLD run (a plain run resets the cells).
Checks: the table before = [(0,19),(3,22),(6,8)] held; after the rebuild the same three (source, sink) held; the dead cell is in no list; lists disjoint; run status 3, 3 headers, no failure; affected routes took another path.
  python3 wfreseq_v1.py"""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
os.environ['WF_CELLS'] = '1'; os.environ['WF_KILLABLE'] = '1'
import wfgrid_sim_v33 as simm
import wfhold_v1 as h
import wfroutes_v3 as r3
import wfcells_v1 as c1
import wffail_v1 as f1
W, H = 6, 4
WORDS = {0: (r3.A(1), 1), 3: (r3.B(2), 1), 6: (r3.C(3), 1)}
PORT = int(os.environ.get("WF_RPORT", "2"))
def main():
    d = simm.Design(W, H, kinds=h.KINDS, watch=40, anysink=True, idcell=True, hold=True, routes=True, tol=True, stream=True, cells=True, killable=True)
    bad = 0
    for dead in (1, 7, 13):
        s1 = r3.run({0: WORDS[0]}, [r3.ent(0, 6, 3, 1)], r3.HOLD, 0, 0)
        s2 = r3.run({3: WORDS[3]}, [r3.ent(3, 6, 9, 1)], r3.KEEP | r3.HOLD, 0, 1)
        s3 = r3.run({6: WORDS[6]}, [r3.ent(6, 6, 5, 1)], r3.KEEP | r3.HOLD, 0, 2)
        lines = list(s1)[:-1] + list(s2)[:-1] + list(s3)[:-1] + ['T', 'L'] + ['C %d' % n for n in range(4)]
        out = d._exec(lines, 0); runs = c1.parse(out)
        if not runs: print(out[-1200:]); raise SystemExit('no table read')
        before = runs[0]; tb = f1.table_of(before); lb = f1.lists_of(before, tb)
        # the host builds the script from the table alone
        routes = sorted(tb.items()); ents = []
        for i, (n, (src, snk, held)) in enumerate(routes):
            ents.append(r3.ent(src, PORT, snk, 1 if i == len(routes) - 1 else 0))
        words = {src: WORDS[src] for n, (src, snk, held) in routes}
        s4 = r3.run(words, ents, r3.HOLD, 0, 0)
        lines2 = list(s1)[:-1] + list(s2)[:-1] + list(s3)[:-1] + ['T', 'L'] + ['C %d' % n for n in range(4)] + ['K %x 0' % (1 << dead)] + s4[:-2] + ['G %02x' % r3.HOLD, 'T', 'L'] + ['C %d' % n for n in range(4)]
        out = d._exec(lines2, 0); runs = c1.parse(out); qs = simm.parse_q(out, None, [])
        if len(runs) != 2 or not qs: print(out[-1500:]); raise SystemExit('got %d reads, %d runs' % (len(runs), len(qs)))
        before, after = runs; tb, ta = f1.table_of(before), f1.table_of(after); lb, la = f1.lists_of(before, tb), f1.lists_of(after, ta)
        want = {0: (0, 19, 1), 1: (3, 22, 1), 2: (6, 8, 1)}
        affected = {n for n, (cs, v) in lb.items() if (cs >> dead) & 1}
        ok1 = tb == want; ok2 = ({(s, k, hd) for s, k, hd in ta.values()} == set(want.values()))
        ok3 = all(not ((cs >> dead) & 1) for cs, v in la.values())
        held = 0; ok4 = True
        for n, (cs, v) in la.items():
            if held & v: ok4 = False
            held |= v
        ok5 = qs[-1]['status'] == 3 and qs[-1]['fail'] == 0 and qs[-1]['headers'] == 3
        ok6 = bool(affected) and all(f1.cells_set(la[n][0]) != f1.cells_set(lb[n][0]) for n in la if n in affected)
        ok = ok1 and ok2 and ok3 and ok4 and ok5 and ok6; bad += not ok
        print('dead cell %2d: table before %s; affected %s; after: table %s, dead cell in a list %s, disjoint %s, run status %s headers %s fail %s  %s' % (dead, tb, sorted(affected), ta, not ok3, ok4, qs[-1]['status'], qs[-1]['headers'], qs[-1]['fail'], 'OK' if ok else 'FAIL (%s)' % [ok1, ok2, ok3, ok4, ok5, ok6]), flush=True)
    print('RESEQ RESULT %s cases=3 bad=%d' % ('PASS' if not bad else 'FAIL', bad)); sys.exit(1 if bad else 0)
if __name__ == '__main__': main()
