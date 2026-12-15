#!/usr/bin/env python3
"""wfplug_heat_v1.py (ledger #2014): where does the 16 x 4 plugboard (1 lock per bank, S top, K bottom) fill up? For m = 6, 7, 8 connections at once (random, one try each, seeds 500..) count, per cell, the runs in which the cell holds TWO paths (both banks used = nothing left for a third) when the data phase starts. The cells with the highest counts are where a second lock slot would help. Prints the map (16 per row) and the cells ranked; --top N prints the lock map string with '2' at the N busiest cells (and '1' elsewhere)."""
import os, sys, random, argparse
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import wfgrid_sim_v6 as sim, wfgrid_plug_v2 as p2
ap = argparse.ArgumentParser(); ap.add_argument('--seeds', type=int, default=20); ap.add_argument('--top', type=int, default=24); a = ap.parse_args()
n, W, H = 8, 16, 4; NC = W * H; ins = [2 * i for i in range(n)]; outs = [(H - 1) * W + 2 * j + 1 for j in range(n)]
kinds = ''.join('S' if c in ins else 'K' if c in outs else 'W' for c in range(NC)); tb = '/tmp/tb_heat.v'; p2.probe_tb(tb, NC)
d = sim.Design(W, H, kinds=kinds, watch=40, tb=tb); scen = []
for m in (6, 7, 8):
    for s in range(a.seeds):
        rnd = random.Random(500 + s); I = rnd.sample(range(n), m); O = rnd.sample(range(n), m); scen.append([(ins[i], outs[j]) for i, j in zip(I, O)])
R = p2.run_all(d, scen); two = [0] * NC; used = [0] * NC
for r in R:
    for c, v in enumerate(r['paths']): used[c] += v > 0; two[c] += v >= 2
print("%d runs (m = 6, 7, 8, %d seeds each); cells holding two paths when the data starts (count of runs), by cell, 16 per row:" % (len(R), a.seeds))
for r in range(H): print(" ".join("%3d" % two[r * W + q] for q in range(W)))
order = sorted(range(NC), key=lambda c: (-two[c], -used[c], c)); top = sorted(order[:a.top])
print("busiest %d cells: %s" % (a.top, top)); print("lockmap: " + "".join('2' if c in top else '1' for c in range(NC)))
