#!/usr/bin/env python3
"""wfgrid_mult_v3check.py (ledger #2005): DATA PHASE check of the multi-lock cells: the 8-bit multiplier placed on a 6 x 4 grid (all F cells), several placements (cheapest first, then evenly spread over the whole list, so some are long and cross each other), several products each,
run on every lock layout. A run is ok when the sink word is the product and all headers locked (wfgrid_sim_v3 'ok'). Prints, per layout, ok runs and the mean header and data clocks. Usage: python3 wfgrid_mult_v3check.py [--w 6 --h 4 --placements 6 --products 4]"""
import os, sys, random, argparse
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import wfgrid_sim_v3 as sim, wfgrid_preload_v1 as pre, wfgrid_plug_v2 as pl2
ap = argparse.ArgumentParser(); ap.add_argument('--w', type=int, default=6); ap.add_argument('--h', type=int, default=4); ap.add_argument('--n', type=int, default=8)
ap.add_argument('--placements', type=int, default=6); ap.add_argument('--products', type=int, default=4); ap.add_argument('--layouts', default='1,1 2,1 2,2 3,3'); ap.add_argument('--cellv', type=int, default=8); a = ap.parse_args()
W, H, n = a.w, a.h, a.n
rnd = random.Random(7); prods = [(rnd.randrange(256), rnd.randrange(256)) for _ in range(a.products)]
for lay in a.layouts.split():
    L = tuple(int(v) for v in lay.split(',')); tbp = os.path.join('/tmp', 'tb_probe2_%dx%d.v' % (W, H)); pl2.probe_tb(tbp, W * H); d = sim.Design(W, H, watch=40, locks=L, cellv=a.cellv, tb=tbp); P0 = pre.Preloader(n, W, H, pre.SimBackend(d)); c = P0.cands
    shared = []
    idx = sorted(set([0] + [round(i * (len(c) - 1) / max(1, a.placements - 1)) for i in range(a.placements)])); ok = tot = 0; su = da = 0
    for i in idx:
        prog = c[i]; res = d.run(prog, prods)
        lines = ['W %02x %08x' % (x, v) for x, v in prog.fixed()]
        for x, y in prods: lines += ['W %02x %08x' % (x2, v2) for x2, v2 in prog.per_run(x, y)] + ['G 00']
        for ln in d._exec(lines, 0).splitlines():
            if ln.startswith('P '): shared.append(sum(1 for v in ln.split()[2:] if int(v) >= 2))
        for r in res: tot += 1; ok += r['ok']; su += r['setup']; da += r['data']
    print("locks %d+%d: %d of %d runs correct (placements %s of %d; products %d each); mean header phase %.1f clocks, data phase %.1f clocks; cells carrying two or more paths when the data starts: %d runs of %d had at least one, most in one run %d" % (L + (ok, tot, idx, len(c), a.products, su / tot, da / tot, sum(1 for v in shared if v), len(shared), max(shared or [0]))), flush=True)
