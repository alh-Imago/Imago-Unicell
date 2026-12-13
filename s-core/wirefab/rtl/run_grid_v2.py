#!/usr/bin/env python3
"""run_grid_v2.py (ledger #1978): run_nb_grid_v1 on wf_mut2_v6 with parameters NB and NOSELF (argv: N, NB list, stall, NOSELF list, mode). Was run_nb_grid_v1.py (ledger #1977): chain test A,B -> F -> S on the 12x8 grid of two-bank cells (tb_mut2_split_v2 copied with wf_mut2_v4 -> wf_mut2_v5), for NB=0 (= wf_mut2_v4) and NB=1 (node on bank A only), layouts 'split' (compute cells on the (q-r)%3 lattice, I/O in wire cells) and 'univ' (every cell core + I/O, one role at a time, the cell the model prices at 500). N random placements (seeded), MODE 1 (add), stall 0. Prints one line per run and a summary."""
import subprocess, random, os, sys, re
here = os.path.dirname(os.path.abspath(__file__)); os.chdir(here)
N = int(sys.argv[1]) if len(sys.argv) > 1 else 20
NBS = tuple(int(x) for x in sys.argv[2].split(",")) if len(sys.argv) > 2 else (0, 1)
STALL = int(sys.argv[3]) if len(sys.argv) > 3 else 0
NOSELF = int(sys.argv[4]) if len(sys.argv) > 4 else 1
MODE = int(sys.argv[5]) if len(sys.argv) > 5 else 1
src = open('tb_mut2_split_v2.v').read().replace('wf_mut2_v4', 'wf_mut2_v6')
assert '.C1(isC), .C2(0), .IO(!isC)' in src
RUN = ['wf_cell_v5.v', 'wf_cell_v4.v', 'wf_func_v4.v', 'wf_nodes_v4.v']
def build(nb, lay):
    d = '/tmp/g2_%d_%d_%s' % (nb, NOSELF, lay); os.makedirs(d, exist_ok=True)
    open(d + '/wf_mut2_v6.v', 'w').write(open('wf_mut2_v6.v').read().replace('parameter NB = 0', 'parameter NB = %d' % nb).replace('parameter NOSELF = 1', 'parameter NOSELF = %d' % NOSELF))
    t = src if lay == 'split' else src.replace('.C1(isC), .C2(0), .IO(!isC)', '.C1(1), .C2(0), .IO(1)')
    open(d + '/tb.v', 'w').write(t); return d
def one(d, pins, stall=0):
    AQ, AR, BQ, BR, SQ, SR = pins
    cmd = ['iverilog', '-g2012', '-o', d + '/t.vvp', '-I.', '-P', 'tb.MODE=%d' % MODE, '-P', 'tb.STALL=%d' % stall] + ['-P', 'tb.AQ=%d' % AQ, '-P', 'tb.AR=%d' % AR, '-P', 'tb.BQ=%d' % BQ, '-P', 'tb.BR=%d' % BR, '-P', 'tb.SQ=%d' % SQ, '-P', 'tb.SR=%d' % SR, d + '/tb.v', d + '/wf_mut2_v6.v'] + RUN
    subprocess.run(cmd, check=True, capture_output=True)
    o = subprocess.run(['vvp', d + '/t.vvp'], capture_output=True, text=True, timeout=300).stdout
    m = re.search(r'RESULT.*', o); return m.group(0)[:110] if m else 'NO RESULT'
rnd = random.Random(int(os.environ.get("SEED", "1977"))); W, H = 12, 8; FQ, FR = 6, 3
summ = {}
for lay in ('split', 'univ'):
    for k in range(N):
        while True:
            pts = rnd.sample([(q, r) for q in range(W) for r in range(H)], 3)
            if (FQ, FR) in pts: continue
            if lay == 'split' and any((q - r) % 3 == 0 for q, r in pts): continue
            break
        pins = (pts[0][0], pts[0][1], pts[1][0], pts[1][1], pts[2][0], pts[2][1])
        res = {}
        for nb in NBS:
            res[nb] = one(build(nb, lay), pins, STALL); print('%-5s NB=%d A(%d,%d) B(%d,%d) S(%d,%d): %s' % ((lay, nb) + pins + (res[nb],)), flush=True)
        for nb in NBS:
            key = (lay, nb, 'PASS' if 'PASS' in res[nb] else ('FAIL-DATA' if 'FAIL' in res[nb] and 'SETUP' not in res[nb] else 'NO-SETUP'))
            summ[key] = summ.get(key, 0) + 1
print('SUMMARY (layout, NB, outcome): count'); [print(k, v) for k, v in sorted(summ.items())]
