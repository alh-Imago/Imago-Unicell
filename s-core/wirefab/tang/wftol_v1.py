#!/usr/bin/env python3
"""wftol_v1.py (ledger #2089): the TIME-OUT of held routes in the RTL simulation (gen_grid_v29 --routes --tol, wfgrid_sim_v27), 6 x 4 plugboard as wfhold_v1.py. TOL (RAM word 0xC1) = 30000 clocks, so a held route is given up after 30000 to 60000 clocks without data. A run costs about 12000 clocks of host writing in this simulation (serial speed), counted as idle time. Waits are done with the testbench command D.
 T1  HOLD: source 0 -> ID 3 (route 0 held)              table: route 0
 T2  wait 500, KEEP: source 0 resends                   works (a route used within the time-out stays)  status 3 sink 19
 T3  wait 500, KEEP: source 0 resends again             works again (each use renews it)
 T4  wait 70000 (over 2 x TOL), KEEP: source 0 resends        NOT delivered (the route was given up), table empty, refused-resend bit set
 T5  HOLD: source 0 -> ID 3 again                        sets up again after a time-out (the sink and the source were freed too)  status 3, route 0 in the table
 T6  HOLD (new route): source 3 -> ID 9 at route 1, wait 70000, KEEP: source 3 -> ID 5 NOT possible; both routes gone, table empty
 T7  control, TOL = 0: HOLD a route, wait 70000: KEEP resend still works (no time-out when TOL = 0)
  python3 wftol_v1.py"""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import wfgrid_sim_v27 as simm
import wfhold_v1 as h, wfroutes_v1 as rt
W, H = 6, 4
TOL = 30000
def runs(words, script, mode, rd, base, wait, tol=None):
    ws = [(0x40 + c, ((0x100 | h.SINKS[c]) << 16) if c in h.SINKS else 0) for c in range(W * H)]
    ws += [(0x80 + k, (words[k][0] | (words[k][1] << 31)) if k in words else 0) for k in h.SRCS]
    ws += [(0xC0, h.SLEN | (base << 16) | (rd << 24))] + [(i, e) for i, e in enumerate(script)]
    if tol is not None: ws.append((0xC1, tol))
    return (['D %d' % wait] if wait else []) + ['W %02x %08x' % (a, d) for a, d in ws] + ['G %02x' % mode, 'T']
KEEP, HOLD, REL = h.KEEP, h.HOLD, h.REL
A, B, C = h.A, h.B, h.C
# (name, wait before, words, script, mode, readout, base, tol, expected table, expected status&3 == 3 (delivered) or None)
R = [
 ('T1  HOLD: source 0 -> ID 3', 0, {0: (A(1), 1)}, [rt.ent(0, 6, 3, 1)], HOLD, 0, 0, TOL, {0: (0, 19, 1)}, None),
 ('T2  wait 500, KEEP: source 0 resends', 500, {0: (A(2), 1)}, [h.NOP], KEEP, 19, 0, None, {0: (0, 19, 1)}, True),
 ('T3  wait 500, KEEP: source 0 resends again', 500, {0: (A(3), 1)}, [h.NOP], KEEP, 19, 0, None, {0: (0, 19, 1)}, True),
 ('T4  wait 70000, KEEP: source 0 resends (given up)', 70000, {0: (A(4), 1)}, [h.NOP], KEEP, 19, 0, None, {}, False),
 ('T5  HOLD again after the time-out', 0, {0: (A(5), 1)}, [rt.ent(0, 6, 3, 1)], HOLD, 0, 0, None, {0: (0, 19, 1)}, None),
 ('T6  HOLD source 3 -> ID 9 (route 1), wait 70000, resend both: nothing', 70000, {0: (A(6), 1), 3: (B(6), 1)}, [h.NOP], KEEP, 19, 0, None, {}, False),
 ('T7  control TOL = 0: HOLD, wait 70000, resend still works', 0, {0: (A(7), 1)}, [rt.ent(0, 6, 3, 1)], HOLD, 0, 0, 0, {0: (0, 19, 1)}, None),
 ('T7b control TOL = 0: wait 70000, KEEP resend works', 70000, {0: (A(8), 1)}, [h.NOP], KEEP, 19, 0, None, {0: (0, 19, 1)}, True)]
def main():
    d = simm.Design(W, H, kinds=h.KINDS, watch=40, anysink=True, idcell=True, hold=True, routes=True, tol=True); lines = []
    for r in R: lines += runs(r[2], r[3], r[4], r[5], r[6], r[1], r[7])
    out = d._exec(lines, 0); qs = simm.parse_q(out, None, []); ts = rt.parse_t(out)
    if len(qs) != len(R) or len(ts) != len(R): print(out[-800:]); raise SystemExit('simulation gave %d Q and %d T for %d runs' % (len(qs), len(ts), len(R)))
    bad = 0
    for r, q, t in zip(R, qs, ts):
        deliv = (q['status'] == 3 and q['sink'] == 19)
        ok = bool(t == r[8] and (r[9] is None or deliv == r[9])); bad += not ok
        print('%-66s table %s  status %d sink %d  %s' % (r[0], t, q['status'], q['sink'], 'OK' if ok else 'FAILED want %s delivered %s' % (r[8], r[9])))
    print('TOL RESULT %s runs=%d bad=%d' % ('PASS' if not bad else 'FAIL', len(R), bad)); sys.exit(1 if bad else 0)
if __name__ == '__main__': main()
