#!/usr/bin/env python3
"""wfgrid_spread_exp_v1.py (ledger #1996): the multiplier SPREAD OUT on a grid of plain wire cells, in simulation. The roles sit two cells apart (placement scale 2); every other cell is a wire-only cell (kind W, 177 LUT4 against about 580 for a full cell).
So every link between roles runs through free wire cells, found by the header waves. Modes:
  C [n W H]            products on the spread placement: does it work, how long do the setup and data phases take
  F [n W H] [t ...]    fail-over test: kill, one at a time, every wire cell at each time t (clocks after the run start), then run again with it dead (wfgrid_sim_v1.run_failover)"""
import sys, time
import wfgrid_prog_v2 as p2, wfgrid_sim_v1 as sim
mode = sys.argv[1]; rest = sys.argv[2:]
n, W, H = (int(a) for a in rest[:3]) if len(rest) >= 3 else (8, 9, 5); times = [int(a) for a in rest[3:]]
p = p2.PlacedMult(n, W, H, 0, 0, 0, scale=2); kinds = p.kinds_string(); mx = (1 << n) - 1
print("%d bit multiplier, grid %d x %d: %d full cells, %d wire cells; %s" % (n, W, H, kinds.count('F'), kinds.count('W'), p.describe()), flush=True)
print("kinds (rows): %s" % '  '.join(kinds[r * W:(r + 1) * W] for r in range(H)), flush=True)
d = sim.Design(W, H, kinds); t0 = time.time()
if mode == 'C':
    prods = [(0xA5 & mx, 0x6B & mx), (mx, mx), (1, 1), (0, mx), (3, 5), (0x55 & mx, 0xAA & mx)]
    for m in (0, 1, 7):
        r = d.run(p, prods, mode=m); print("mode %d: %s; setup %s data %s clocks" % (m, "all %d products PASS" % len(prods) if all(q['ok'] for q in r) else "FAIL status %s" % [q['status'] for q in r], sorted(set(q['setup'] for q in r)), sorted(set(q['data'] for q in r))), flush=True)
else:
    x, y = 0xA5 & mx, 0x6B & mx; used = set(p.cells_used); free = [c for c in range(W * H) if c not in used]; times = times or [200, 262]
    print("free (wire) cells: %d; kill times %s" % (len(free), times), flush=True); hit = saved = 0
    for c in free:
        for t in times:
            a, b = sim.run_failover(d, p, x, y, c, t); dmg = not a['ok']; hit += dmg; saved += (dmg and b['ok'])
            print("kill cell %2d at %3d: first run %-22s second run %s" % (c, t, "ok (not in use)" if a['ok'] else "DAMAGED status %d" % a['status'], "ok, setup %d data %d" % (b['setup'], b['data']) if b['ok'] else "FAILED status %d fail %d" % (b['status'], b['fail'])), flush=True)
    print("kills that damaged the first run: %d; re-established correctly on the second run: %d" % (hit, saved))
print("done in %.0f s" % (time.time() - t0))
