#!/usr/bin/env python3
"""wfroutes_v3.py (ledger #2091): wfroutes_v2.py (left as is) on the design with the serial buffer (gen_grid_v30 --stream), the same 8 runs. Was wfroutes_v2.py (ledger #2089): wfroutes_v1.py (left as is) on the design with the time-out (gen_grid_v29 --tol, TOL = 0 = off), the same 8 runs. Was wfroutes_v1.py (ledger #2086): the ROUTE TABLE in the RTL simulation (gen_grid_v28 --routes, wfgrid_sim_v26), 6 x 4 plugboard like wfhold_v1.py: sources 0, 3, 6; sinks 8, 19, 22 (IDs 5, 3, 9). Command T = 8 records of {flags (bit 7 valid, bit 6 held), source, sink}.
 R1  HOLD: source 0 -> ID 3                      table: route 0 = (0 -> 19, held)
 R2  KEEP+HOLD: source 3 -> ID 9, route base 1     route 1 = (3 -> 22, held), route 0 unchanged
 R3  KEEP, source 0 resends                       table unchanged, status 3, no refused resend
 R4  KEEP, source 6 resends (it has no route)     refused resend flag (Q status bit 5) set, table unchanged
 R5  KEEP, no HOLD: source 6 -> ID 5, base 2       route 2 = (6 -> 8, not held) is in the table after the run
 R6  KEEP: next run                                the not held route 2 is dropped (the tail released it); routes 0, 1 stay
 R7  KEEP+REL, source 0 sends                      route 0 dropped; route 1 stays
 R8  plain run, source 3 -> ID 9                   the table holds only this run's route (3 -> 22) at base 0, not held
  python3 wfroutes_v3.py"""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import wfgrid_sim_v28 as simm
import wfhold_v1 as h
W, H = 6, 4
def ent(s, port, dst, last=0): return h.ent(s, port, dst, last)
def run(words, script, mode, rd, base):
    ws = [(0x40 + c, ((0x100 | h.SINKS[c]) << 16) if c in h.SINKS else 0) for c in range(W * H)]
    ws += [(0x80 + k, (words[k][0] | (words[k][1] << 31)) if k in words else 0) for k in h.SRCS]
    ws += [(0xC0, h.SLEN | (base << 16) | (rd << 24))] + [(i, e) for i, e in enumerate(script)]
    return ['W %02x %08x' % (a, d) for a, d in ws] + ['G %02x' % mode, 'T']
KEEP, HOLD, REL = h.KEEP, h.HOLD, h.REL
A, B, C = h.A, h.B, h.C
# (name, words, script, mode, readout, base, expected table {route: (src, sink, held)}, want refused-resend)
R = [
 ('R1  HOLD: source 0 -> ID 3', {0: (A(1), 1)}, [ent(0, 6, 3, 1)], HOLD, 0, 0, {0: (0, 19, 1)}, False),
 ('R2  KEEP+HOLD: source 3 -> ID 9 at route 1', {3: (B(2), 0)}, [ent(3, 6, 9, 1)], KEEP | HOLD, 0, 1, {0: (0, 19, 1), 1: (3, 22, 1)}, False),
 ('R3  KEEP: source 0 resends', {0: (A(3), 1)}, [h.NOP], KEEP, 19, 0, {0: (0, 19, 1), 1: (3, 22, 1)}, False),
 ('R4  KEEP: source 6 resends (no route)', {6: (C(4), 1)}, [h.NOP], KEEP, 19, 0, {0: (0, 19, 1), 1: (3, 22, 1)}, True),
 ('R5  KEEP: source 6 -> ID 5 not held at route 2', {6: (C(5), 0)}, [ent(6, 6, 5, 1)], KEEP, 0, 2, {0: (0, 19, 1), 1: (3, 22, 1), 2: (6, 8, 0)}, False),
 ('R6  KEEP: next run drops the route that was not held', {0: (A(6), 1)}, [h.NOP], KEEP, 19, 0, {0: (0, 19, 1), 1: (3, 22, 1)}, False),
 ('R7  KEEP+REL: source 0 sends and releases route 0', {0: (A(7), 1)}, [h.NOP], KEEP | REL, 19, 0, {1: (3, 22, 1)}, False),
 ('R8  plain run: source 3 -> ID 9', {3: (B(8), 0)}, [ent(3, 6, 9, 1)], 0, 0, 0, {0: (3, 22, 0)}, False)]
def parse_t(out):
    tl = [ln for ln in out.splitlines() if ln.startswith('T ')]; res = []
    for ln in tl:
        v = [int(x) for x in ln.split()[1:]]; t = {}
        for i in range(8):
            f, s, k = v[3 * i:3 * i + 3]
            if f & 128: t[i] = (s, k, (f >> 6) & 1)
        res.append(t)
    return res
def main():
    d = simm.Design(W, H, kinds=h.KINDS, watch=40, anysink=True, idcell=True, hold=True, routes=True, tol=True, stream=True); lines = []
    for r in R: lines += run(r[1], r[2], r[3], r[4], r[5])
    out = d._exec(lines, 0); qs = simm.parse_q(out, None, []); ts = parse_t(out)
    if len(qs) != len(R) or len(ts) != len(R): print(out[-800:]); raise SystemExit('simulation gave %d Q and %d T for %d runs' % (len(qs), len(ts), len(R)))
    bad = 0
    for r, q, t in zip(R, qs, ts):
        ok = bool(t == r[6] and q['rsbad'] == r[7]); bad += not ok
        print('%-56s table %s  refused resend %s (want %s)  %s' % (r[0], t, q['rsbad'], r[7], 'OK' if ok else 'FAILED  want ' + str(r[6])))
    print('ROUTES RESULT %s runs=%d bad=%d' % ('PASS' if not bad else 'FAIL', len(R), bad)); sys.exit(1 if bad else 0)
if __name__ == '__main__': main()
