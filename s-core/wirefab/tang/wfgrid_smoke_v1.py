#!/usr/bin/env python3
"""wfgrid_smoke_v1.py (ledger #2020): simulation step for `wfab build general ... sim`. Any word map: RTL simulation of the grid (wfgrid_sim_v6.Design, the generator gen_grid_v7), then single routes: every source cell (kinds S I F) to its nearest and its farthest sink cell (kinds K I F), at most --max sources (default 8, spread over the list). Each run must lock and deliver the source's word to the sink (the host test of #2012). Last line: SMOKE RESULT PASS|FAIL runs=N bad=M.
  python3 wfgrid_smoke_v1.py --kinds LETTERS --w W --h H [--lockmap STR | --locks A,B] [--watch N] [--max N]"""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
from wfgrid_plug_host_v1 import PlugProg

def main():
    a = sys.argv[1:]
    def opt(n, d=None): return a[a.index(n) + 1] if n in a else d
    kinds = opt('--kinds'); W, H = int(opt('--w')), int(opt('--h')); lm = opt('--lockmap'); lk = tuple(int(v) for v in opt('--locks', '1,1').split(',')); watch = int(opt('--watch', 40)); mx = int(opt('--max', 8))
    srcs = [c for c, k in enumerate(kinds) if k in 'SIF']; snks = [c for c, k in enumerate(kinds) if k in 'KIF']
    if not srcs or not snks: print('SMOKE RESULT SKIP no source cell or no sink cell in this word map'); return
    if len(srcs) > mx: srcs = [srcs[(i * len(srcs)) // mx] for i in range(mx)]
    def dist(c, d):                       # hex distance on the axial grid, c = r * W + q
        q1, r1, q2, r2 = c % W, c // W, d % W, d // W; dq, dr = q2 - q1, r2 - r1; return max(abs(dq), abs(dr), abs(dq + dr))
    scen = []
    for s in srcs:
        o = sorted((d for d in snks if d != s), key=lambda d: dist(s, d))
        if o: scen += [[(s, o[0])]] + ([[(s, o[-1])]] if len(o) > 1 else [])
    import wfgrid_sim_v6 as simm
    d = simm.Design(W, H, kinds=kinds, watch=watch, locks=lk, lockmap=lm); prog = PlugProg(W * H, set(srcs), scen)
    R = d.run(prog, [(i, 0) for i in range(len(scen))]); bad = 0
    for i, r in enumerate(R):
        good = bool(r['status'] & 1 and r['status'] & 2 and not r['stalled'] and r['word'] == prog.expect(i, 0))
        if not good: bad += 1; print('  FAILED: %d to %d: status %d word %08x header %d' % (scen[i][0][0], scen[i][0][1], r['status'], r['word'], r['setup']))
    print('%d single routes in the RTL simulation (%d sources, nearest and farthest sink each): %d right' % (len(scen), len(srcs), len(scen) - bad))
    print('SMOKE RESULT %s runs=%d bad=%d' % ('PASS' if not bad else 'FAIL', len(scen), bad))
if __name__ == '__main__': main()
