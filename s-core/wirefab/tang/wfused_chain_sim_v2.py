#!/usr/bin/env python3
"""wfused_chain_sim_v2.py (ledger #2157): wfused_chain_sim_v1.py (left as is) with the RETURN TABLE: K jobs in a row (usage: wfused_chain_sim_v2.py N K): the host writes the headers for the K returns (return j loops back into the DATA IN sink, the last one goes to the answer sink 127; headers j >= 1 at RAM 0x38 + j), arms ONCE (b N K) and only reads at the end. Expected: the job (2x+1) applied K times.
(wfused_chain_sim_v1.py (ledger #2156): TWO JOBS IN A CHAIN with the adapter v3: the autonomous return of job 1 goes into the DATA IN sink (cell 113) as the input of job 2; the return of job 2 goes to the answer sink (127) and is read with q and Y. Expected word i = 2 * (2 * x_i + 1) + 1.
(wfused_auto_sim_v1.py (ledger #2151): wfused_stream_sim_v1.py (left as is) with the AUTONOMOUS RETURN: after the input words the host writes the return header, arms (a N) and does nothing else; the grid starts the return run itself when the adapter has the result; then q and Y N-1 read it.
(wfused_stream_sim_v1.py (ledger #2149): the wirefab (16 x 8, gen_grid_v41 --ports --stream --sharedbuf) and the REAL S-Core (sc_top_k7_fused_v3 with the stream adapter wf_sc_adapter_v2) in ONE simulation: a job of N words (vscale: output word i = 2 * x_i + 1, N outputs).
  run 1 (HOLD, route 0: source 0 -> DATA IN sink 113): the run sends word 0, then U (N-1 frames) and P 0 (N-1) send the rest over the held route; the adapter starts the S-Core when N words have arrived (command A waits for the result)
  run 2 (KEEP+HOLD, route 1: DATA OUT source 16 -> answer sink 127): the run delivers result word 0, then U (N-1 dummy frames), P 1 (N-1) and Y (N-1) bring the other result words
usage: python3 wfused_stream_sim_v1.py [N] [seed]      (written to run in the background: the real S-Core simulation takes minutes)"""
import os, sys, subprocess, tempfile, random
HERE = os.path.dirname(os.path.abspath(__file__)); S = os.path.join(HERE, '..', '..')
sys.path.insert(0, HERE); sys.path.insert(0, S)
import wfgrid_sim_v38 as simm, fused_image_v2 as FI
N = int(sys.argv[1]) if len(sys.argv) > 1 else 3
K = int(sys.argv[2]) if len(sys.argv) > 2 else 2
rnd = random.Random(2149)
X = [rnd.getrandbits(32) for _ in range(N)]; X[0] = 0x12345678
W, H, SRC, OUT, IN, ANS = 16, 8, 0, 16, 113, 127
KINDS = ''.join('S' if c in (SRC, OUT) else 'K' if c in (IN, ANS) else 'W' for c in range(W * H))
def ent(s, port, dst, last=0, role=0): return (s << 8) | (role << 16) | (port << 18) | dst | (last << 31)
tmp = tempfile.mkdtemp(prefix='wfus_'); gdir = os.path.join(tmp, 'grid')
subprocess.run([sys.executable, os.path.join(HERE, 'gen_grid_v44.py'), '--w', str(W), '--h', str(H), '--out', gdir, '--ports', '%d,%d' % (IN, OUT), '--hold', '--routes', '--stream', '--sharedbuf', '--tol', '--anysink', '--idcell', '--watch', '40', '--auto', '--kinds', KINDS], check=True, capture_output=True)
d = FI.build(N, 'vscale'); img = os.path.join(tmp, 'img.txt')
with open(img, 'w') as f:
    for a in sorted(d['image']): f.write('%x %x\n' % (a, d['image'][a]))
vvp = os.path.join(tmp, 'w.vvp'); RTL = os.path.join(HERE, '..', 'rtl'); FP = os.path.join(S, 'fpga')
subprocess.run(['iverilog', '-g2012', '-DSIM', '-DREALSC', '-y', S, '-s', 'tb', '-o', vvp, '-I' + gdir, '-I' + RTL, '-P', 'tb.IN_BASE=%d' % d['in_base'], '-P', 'tb.LEN_A=%d' % d['len_a'], '-P', 'tb.OUTMAX=32', '-y', FP,
    os.path.join(HERE, 'tb_wfused_v5.v'), os.path.join(gdir, 'board_top_wfgrid.v'), os.path.join(HERE, 'wfram', 'board_uart_rx.v'), os.path.join(HERE, 'wfram', 'board_uart_tx.v'), os.path.join(FP, 'sc_top_k7_fused_v4.v'), os.path.join(FP, 'bscane2_stub_v1.v')]
    + [os.path.join(RTL, f) for f in simm.FILES] + [os.path.join(RTL, 'wf_sc_adapter_v3.v')], check=True)
hdr = [ent(OUT, 2, IN, 1)] * (K - 1) + [ent(OUT, 2, ANS, 1)]
lines = ['W c0 0000001f', 'W c1 00000000', 'W %02x %08x' % (0x80 + SRC, X[0]), 'W 00 %08x' % ent(SRC, 2, IN, 1), 'G 10']
if N > 1: lines += ['U %d' % (N - 1)] + ['%08x' % x for x in X[1:]] + ['P 0 %d' % (N - 1)]
lines += ['W %02x %08x' % (0x38 + j, hdr[j]) for j in range(1, K)]
lines += ['W c0 0001001f', 'W 00 %08x' % hdr[0], 'b %d %d' % (N, K), 'D %d' % ((25000 + 4000 * N) * K + 15000), 'q']
if N > 1: lines += ['Y %d' % (N - 1)]
cf = os.path.join(tmp, 'cmds.txt'); open(cf, 'w').write('\n'.join(lines) + '\n')
out = subprocess.run(['vvp', vvp, '+cmds=' + cf, '+img=' + img], capture_output=True, text=True, timeout=3000).stdout
open('/tmp/chain_full.log','w').write(out); print(out[-2500:])
ar = [ln.split() for ln in out.splitlines() if ln.startswith('AR ')]
ys = [int(ln.split()[1], 16) for ln in out.splitlines() if ln.startswith('Y ')]
def f(x):
    for _ in range(K): x = (2 * x + 1) & 0xFFFFFFFF
    return x
want = [f(x) for x in X]
if ar:
    a_ = [int(v) for v in ar[0][1:]]
    got = [a_[4]] + ys
    j = [ln.split()[1] for ln in out.splitlines() if ln.startswith('ARJ ')]
    print('record: armed %s done %s bad %s last return index %s runstatus %s word0 %08x count %s' % (ar[0][1], ar[0][2], ar[0][3], j[0] if j else '?', ar[0][4], int(ar[0][5]), ar[0][6]))
    print('want %s' % ' '.join('%08x' % w for w in want)); print('got  %s' % ' '.join('%08x' % w for w in got))
    print('RETURN TABLE SIM N=%d K=%d: %s' % (N, K, 'PASS' if got == want and a_[1] == 1 and a_[2] == 0 else 'FAIL'))
else: print('FAIL: no AR line')
