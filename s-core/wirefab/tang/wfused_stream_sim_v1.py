#!/usr/bin/env python3
"""wfused_stream_sim_v1.py (ledger #2149): the wirefab (16 x 8, gen_grid_v41 --ports --stream --sharedbuf) and the REAL S-Core (sc_top_k7_fused_v3 with the stream adapter wf_sc_adapter_v2) in ONE simulation: a job of N words (vscale: output word i = 2 * x_i + 1, N outputs).
  run 1 (HOLD, route 0: source 0 -> DATA IN sink 113): the run sends word 0, then U (N-1 frames) and P 0 (N-1) send the rest over the held route; the adapter starts the S-Core when N words have arrived (command A waits for the result)
  run 2 (KEEP+HOLD, route 1: DATA OUT source 16 -> answer sink 127): the run delivers result word 0, then U (N-1 dummy frames), P 1 (N-1) and Y (N-1) bring the other result words
usage: python3 wfused_stream_sim_v1.py [N] [seed]      (written to run in the background: the real S-Core simulation takes minutes)"""
import os, sys, subprocess, tempfile, random
HERE = os.path.dirname(os.path.abspath(__file__)); S = os.path.join(HERE, '..', '..')
sys.path.insert(0, HERE); sys.path.insert(0, S)
import wfgrid_sim_v38 as simm, fused_image_v2 as FI
N = int(sys.argv[1]) if len(sys.argv) > 1 else 3
rnd = random.Random(int(sys.argv[2]) if len(sys.argv) > 2 else 2149)
X = [rnd.getrandbits(32) for _ in range(N)]; X[0] = 0x12345678
W, H, SRC, OUT, IN, ANS = 16, 8, 0, 16, 113, 127
KINDS = ''.join('S' if c in (SRC, OUT) else 'K' if c in (IN, ANS) else 'W' for c in range(W * H))
def ent(s, port, dst, last=0, role=0): return (s << 8) | (role << 16) | (port << 18) | dst | (last << 31)
tmp = tempfile.mkdtemp(prefix='wfus_'); gdir = os.path.join(tmp, 'grid')
subprocess.run([sys.executable, os.path.join(HERE, 'gen_grid_v41.py'), '--w', str(W), '--h', str(H), '--out', gdir, '--ports', '%d,%d' % (IN, OUT), '--hold', '--routes', '--stream', '--sharedbuf', '--tol', '--anysink', '--idcell', '--watch', '40', '--kinds', KINDS], check=True, capture_output=True)
d = FI.build(N, 'vscale'); img = os.path.join(tmp, 'img.txt')
with open(img, 'w') as f:
    for a in sorted(d['image']): f.write('%x %x\n' % (a, d['image'][a]))
vvp = os.path.join(tmp, 'w.vvp'); RTL = os.path.join(HERE, '..', 'rtl'); FP = os.path.join(S, 'fpga')
subprocess.run(['iverilog', '-g2012', '-DSIM', '-DREALSC', '-y', S, '-s', 'tb', '-o', vvp, '-I' + gdir, '-I' + RTL, '-P', 'tb.IN_BASE=%d' % d['in_base'], '-P', 'tb.LEN_A=%d' % d['len_a'], '-P', 'tb.OUTMAX=32', '-y', FP,
    os.path.join(HERE, 'tb_wfused_v2.v'), os.path.join(gdir, 'board_top_wfgrid.v'), os.path.join(HERE, 'wfram', 'board_uart_rx.v'), os.path.join(HERE, 'wfram', 'board_uart_tx.v'), os.path.join(FP, 'sc_top_k7_fused_v3.v'), os.path.join(FP, 'bscane2_stub_v1.v')]
    + [os.path.join(RTL, f) for f in simm.FILES] + [os.path.join(RTL, 'wf_sc_adapter_v2.v')], check=True)
lines = ['W c0 0000001f', 'W c1 00000000', 'W %02x %08x' % (0x80 + SRC, X[0]), 'W 00 %08x' % ent(SRC, 2, IN, 1), 'G 10']
if N > 1: lines += ['U %d' % (N - 1)] + ['%08x' % x for x in X[1:]] + ['P 0 %d' % (N - 1)]
lines += ['A', 'W c0 0001001f', 'W 00 %08x' % ent(OUT, 2, ANS, 1), 'G 18']
if N > 1: lines += ['U %d' % (N - 1)] + ['00000000'] * (N - 1) + ['P 1 %d' % (N - 1), 'Y %d' % (N - 1)]
cf = os.path.join(tmp, 'cmds.txt'); open(cf, 'w').write('\n'.join(lines) + '\n')
out = subprocess.run(['vvp', vvp, '+cmds=' + cf, '+img=' + img], capture_output=True, text=True, timeout=3000).stdout
print(out[-2500:])
q = [ln.split() for ln in out.splitlines() if ln.startswith('Q ')]
ys = [int(ln.split()[1], 16) for ln in out.splitlines() if ln.startswith('Y ')]
want = [(2 * x + 1) & 0xFFFFFFFF for x in X]
if len(q) == 2:
    got = [int(q[1][2])] + ys
    print('N=%d inputs %s' % (N, ' '.join('%08x' % x for x in X)))
    print('run 1 status %s   run 2 status %s' % (q[0][1], q[1][1]))
    print('want %s' % ' '.join('%08x' % w for w in want)); print('got  %s' % ' '.join('%08x' % w for w in got))
    print('STREAM FUSED SIM N=%d: %s' % (N, 'PASS' if got == want else 'FAIL'))
else: print('FAIL: %d Q lines' % len(q))
