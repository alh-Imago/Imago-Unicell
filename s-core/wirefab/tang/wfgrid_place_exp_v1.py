#!/usr/bin/env python3
"""wfgrid_place_exp_v1.py (ledger #1996): placement experiments in simulation. A: every allowed placement of the 8 bit multiplier on a 6 x 4 grid (no dead cell). B: dead cells off the roles and on them.
  python3 wfgrid_place_exp_v1.py A|B [W H n]"""
import sys, time
import wfgrid_prog_v2 as p2, wfgrid_sim_v1 as sim
mode = sys.argv[1]; W, H, n = (int(a) for a in sys.argv[2:5]) if len(sys.argv) > 4 else (6, 4, 8)
d = sim.Design(W, H); prods = [(0xA5 & ((1 << n) - 1), 0x6B & ((1 << n) - 1)), ((1 << n) - 1, (1 << n) - 1)]
L = p2.all_placements(n, W, H); print("grid %d x %d, %d bit multiplier, %d allowed placements" % (W, H, n, len(L)), flush=True)
t0 = time.time()
if mode == 'A':
    for s, dq, dr, p in L:
        r = d.run(p, prods); print("sym %2d shift (%d,%d): %s  setup %s data %s   [%s]" % (s, dq, dr, "PASS" if all(q['ok'] for q in r) else "FAIL status %s" % [q['status'] for q in r], r[0]['setup'], r[0]['data'], p.describe()), flush=True)
else:
    s, dq, dr, p = L[0]; used = set(p.cells_used); box = [c for c in range(W * H) if c not in used]
    print("base placement %s" % p.describe())
    print("unused cells %s" % box, flush=True)
    for c in box:                 # a dead cell where the program has no role: the waves must route around it
        r = d.run(p, prods, dead=1 << c); print("dead cell %2d (no role): %s  setup %s data %s headers %s fail %s" % (c, "PASS" if all(q['ok'] for q in r) else "FAIL status %s" % [q['status'] for q in r], r[0]['setup'], r[0]['data'], r[0]['headers'], r[0]['fail']), flush=True)
    for c in sorted(used):        # a dead cell that hosts a role: the program cannot run as placed
        r = d.run(p, prods[:1], dead=1 << c); print("dead cell %2d (a role): %s  status %s headers %s fail at header %s" % (c, "PASS" if all(q['ok'] for q in r) else "FAIL", [q['status'] for q in r], r[0]['headers'], r[0]['fail']), flush=True)
print("done in %.0f s" % (time.time() - t0))
