#!/usr/bin/env python3
"""wfgrid_failover_exp_v1.py (ledger #1996): Alan's fail-over test in simulation. Establish the route, stream part of the data, kill one cell, set the route up again round the dead cell.
For the 8 bit multiplier on a 6 x 4 grid (placement sym 0 shift (0,0)): for every cell that has no role and every kill time in a list, run once with the kill (first run) and once more with the cell dead (second run).
  first run  : status 3 and the right product = the cell was not in use at that moment (kill had no effect); otherwise the run is damaged (wrong word, or the data timeout, status bit 3)
  second run : the re-established route; must give the right product."""
import sys, time
import wfgrid_prog_v2 as p2, wfgrid_sim_v1 as sim
W, H, n = 6, 4, 8; d = sim.Design(W, H); p = p2.PlacedMult(n, W, H, 0, 0, 0)
x, y = 0xA5, 0x6B; used = set(p.cells_used); free = [c for c in range(W * H) if c not in used]
times = [int(a) for a in sys.argv[1:]] or [150, 240, 262]
print("program: %s; free cells %s; kill times (clocks after the run starts) %s" % (p.describe(), free, times), flush=True)
t0 = time.time(); hit = 0; saved = 0
for c in free:
    for t in times:
        a, b = sim.run_failover(d, p, x, y, c, t)
        dmg = not a['ok']; hit += dmg; saved += (dmg and b['ok'])
        print("kill cell %2d at %3d: first run %-24s second run %s%s" % (c, t, "ok (cell not in use)" if a['ok'] else "DAMAGED status %d" % a['status'], "ok, setup %d data %d" % (b['setup'], b['data']) if b['ok'] else "FAILED status %d fail %d" % (b['status'], b['fail']), ""), flush=True)
print("kills that damaged the first run: %d; of those, re-established correctly on the second run: %d; done in %.0f s" % (hit, saved, time.time() - t0))
