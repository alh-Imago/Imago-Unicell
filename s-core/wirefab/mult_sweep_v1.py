#!/usr/bin/env python3
"""mult_sweep_v1.py (ledger #1980): how many n x n bit-serial multipliers each layout loads at equal LUT (model only, many_exp_v12 SHAPE=mult: n sources, n-1 cores in a chain, one sink, pins in the radius window, 100 dry runs per program, touching allowed).
Layouts: P1 = one plane, one role per cell (265 LUT, wire 59); B1 = combined two-bank cell on every site; B1/3 = combined cell on a 1-in-3 lattice, two-bank wire cells (174) elsewhere. Combined cell cost c: 500 (v6 NB=0, nodes on either layer) or 354 (v6 NB=1: run with --nodeb 1).
Usage: python3 mult_sweep_v1.py N cost1,cost2 [--nodeb 0|1] [--K 40] [--seeds 4]"""
import sys, os, argparse
import many_exp_v12 as M
here = os.path.dirname(os.path.abspath(__file__))
ap = argparse.ArgumentParser(); ap.add_argument("n", type=int); ap.add_argument("costs"); ap.add_argument("--nodeb", type=int, default=0); ap.add_argument("--K", type=int, default=40); ap.add_argument("--seeds", type=int, default=4); ap.add_argument("--designs", default="P1,B1,B1/3"); ap.add_argument("--budget", type=int, default=238880); ap.add_argument("--p1", type=int, default=265); ap.add_argument("--wire", type=int, default=174)
x = ap.parse_args()
M.BUDGET = x.budget; M.SHAPE = "mult"; M.NODEB = bool(x.nodeb); M.S_ = x.n; M.DEPTH = 0; M.TOUCH = 1; M.set_via(True, True)
out = ["%d x %d multiplier (%d sources, %d cores, 1 sink) per program, %d asked per run, %d seeds, budget %d LUT; model only; nodes on bank A only: %s" % (x.n, x.n, x.n, x.n - 1, x.K, x.seeds, M.BUDGET, bool(x.nodeb))]
for c in [int(v) for v in x.costs.split(",")]:
    M.COST = {'P': (x.p1, 59), 'B1': (c, x.wire), 'B2': (717, x.wire)}
    for d in x.designs.split(","):
        rs = [M.run(d, s, x.K) for s in range(x.seeds)]; r0 = rs[0]; mean = sum(r['loaded'] for r in rs) / float(x.seeds)
        out.append("mult %dx%d  combined cell %3d  %-5s %2dx%-2d cells %4d combined %4d  LUT %6d  multipliers per run %5.1f (of %d asked)  runs %s" % (x.n, x.n, c, d, r0['W'], r0['W'], r0['cells'], r0['cap'], r0['lut'], mean, x.K, [r['loaded'] for r in rs])); print(out[-1], flush=True)
open(os.path.join(here, "mult_sweep_results_v1_n%d_nb%d%s.txt" % (x.n, x.nodeb, "" if x.budget == 238880 else "_b%d" % x.budget)), "w").write("\n".join(out) + "\n")
