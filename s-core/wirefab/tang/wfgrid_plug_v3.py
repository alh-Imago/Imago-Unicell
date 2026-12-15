#!/usr/bin/env python3
"""wfgrid_plug_v3.py (ledger #2009): the plugboard tests with the pins moved out of full cells: pins as plain wire cells that carry only the source role (inputs, kind S) or only the sink role (outputs, kind K), every other cell a plain wire cell (kind W), 1 lock slot per bank (the card cell, wf_mut2_v10). Compared with all-full cells (F), and with I pins (source+sink, no core).
  routes   T2 every input to every output alone; T3 m random connections at once (one try each); inputs on the top row (cells 2i), outputs on the bottom row (cells 2j+1)
  data     3 connections at once, each source streaming its own 8-bit word; every sink must get its source's 8 bits
Usage: python3 wfgrid_plug_v3.py [--n 4] [--h 6] [--seeds 20] [--what routes data] [--mmin 2] [--pins F IW SK]"""
import os, sys, random, argparse, statistics
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import wfgrid_sim_v4 as sim, wfgrid_plug_v2 as p2

def kinds_for(pins, W, H, n):
    ins = [2 * i for i in range(n)]; outs = [(H - 1) * W + 2 * j + 1 for j in range(n)]; k = []
    for c in range(W * H):
        if pins == 'F': k.append('F')
        elif c in ins: k.append({'IW': 'I', 'SK': 'S'}[pins])
        elif c in outs: k.append({'IW': 'I', 'SK': 'K'}[pins])
        else: k.append('W')
    return ''.join(k), ins, outs

if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument('--n', type=int, default=4); ap.add_argument('--h', type=int, default=6); ap.add_argument('--seeds', type=int, default=20)
    ap.add_argument('--what', nargs='+', default=['routes', 'data']); ap.add_argument('--mmin', type=int, default=2); ap.add_argument('--pins', nargs='+', default=['F', 'IW', 'SK']); a = ap.parse_args()
    n, H = a.n, a.h; W = 2 * n; NC = W * H
    tb = os.path.join('/tmp', 'tb_probe3d_%dx%d.v' % (W, H)); p2.probe_tb(tb, NC, data=True)
    for pins in a.pins:
        kinds, ins, outs = kinds_for(pins, W, H, n); d = sim.Design(W, H, kinds=kinds, watch=40, tb=tb)
        print("pins %s on %d x %d (%d inputs top row, %d outputs bottom row):" % ({'F': 'full cells (F)', 'IW': 'source+sink cells (I), rest plain wire', 'SK': 'source-only / sink-only cells (S / K), rest plain wire'}[pins], W, H, n, n), flush=True)
        if 'routes' in a.what:
            scen = [[(ins[i], outs[j])] for i in range(n) for j in range(n)]; r = p2.run_all(d, scen)
            print("  each input to each output alone: %d of %d lock; header phase %d to %d clocks" % (sum(x['locked'] == 1 for x in r), len(r), min(x['setup'] for x in r), max(x['setup'] for x in r)), flush=True)
            row = []
            for m in range(a.mmin, n + 1):
                scen = []
                for s in range(a.seeds):
                    rnd = random.Random(500 + s); I = rnd.sample(range(n), m); O = rnd.sample(range(n), m); scen.append([(ins[i], outs[j]) for i, j in zip(I, O)])
                r = p2.run_all(d, scen); got = [x['locked'] for x in r]; row.append("m=%d: %.2f of %d (min %d)" % (m, statistics.mean(got), m, min(got)))
            print("  several at once, %d seeds: " % a.seeds + "; ".join(row), flush=True)
        if 'data' in a.what:
            ok = tot = 0
            for s in range(a.seeds):
                rnd = random.Random(900 + s); I = rnd.sample(range(n), 3); O = rnd.sample(range(n), 3); conns = [(ins[i], outs[j]) for i, j in zip(I, O)]
                words = {c[0]: w for c, w in zip(conns, (0xB5, 0x6C, 0x9A))}; exp = {c[1]: w for c, w in zip(conns, (0xB5, 0x6C, 0x9A))}
                x = p2.run_data(d, [conns], words)[0]; tot += 1; ok += all(x['sinks'].get(dst) == (8, exp[dst]) for _, dst in conns) and x['status'] == 3
            print("  data: 3 connections at once, each source its own 8-bit word: %d of %d runs delivered all three words correctly" % (ok, tot), flush=True)
