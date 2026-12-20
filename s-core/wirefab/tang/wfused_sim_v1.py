#!/usr/bin/env python3
"""wfused_sim_v1.py (ledger #2145): the wirefab (16 x 8, gen_grid_v40 --ports) and the S-Core (sc_top_k7_fused_v1) in ONE simulation.
One-word job (vscale: answer = 2x + 1) in two host runs on the wirefab:
  run 1: source cell 0 -> DATA IN sink (cell 113) -> adapter -> far RAM; the tail starts the S-Core batch; the S-Core runs the job
  (the test waits for the adapter: command A)
  run 2: DATA OUT source (cell 16) -> answer sink (cell 127): the host reads the answer word.
usage: python3 wfused_sim_v1.py [x]   (x = the input word, hex, default 12345678)"""
import os, sys, subprocess, tempfile
HERE = os.path.dirname(os.path.abspath(__file__)); S = os.path.join(HERE, '..', '..')
sys.path.insert(0, HERE); sys.path.insert(0, S)
import wfgrid_sim_v38 as simm, fused_image_v1 as FI
X = int(sys.argv[1], 16) if len(sys.argv) > 1 else 0x12345678
W, H, SRC, OUT, IN, ANS = 16, 8, 0, 16, 113, 127
KINDS = ''.join('S' if c in (SRC, OUT) else 'K' if c in (IN, ANS) else 'W' for c in range(W * H))
def ent(s, port, dst, last=0, role=0): return (s << 8) | (role << 16) | (port << 18) | dst | (last << 31)
tmp = tempfile.mkdtemp(prefix='wfused_'); gdir = os.path.join(tmp, 'grid')
subprocess.run([sys.executable, os.path.join(HERE, 'gen_grid_v40.py'), '--w', str(W), '--h', str(H), '--out', gdir, '--ports', '%d,%d' % (IN, OUT), '--hold', '--routes', '--tol', '--anysink', '--idcell', '--watch', '40', '--kinds', KINDS], check=True, capture_output=True)
d = FI.build(1, 'vscale'); img = os.path.join(tmp, 'img.txt')
with open(img, 'w') as f:
    for a in sorted(d['image']): f.write('%x %x\n' % (a, d['image'][a]))
vvp = os.path.join(tmp, 'w.vvp'); RTL = os.path.join(HERE, '..', 'rtl'); FP = os.path.join(S, 'fpga')
REAL = os.environ.get('WF_REALSC') == '1'   # the real S-Core of the build (sc_top_k7_fused_v2: 2 blocks x 8 slices, 32-lane units, 1024 code words) instead of the small one
subprocess.run(['iverilog', '-g2012', '-DSIM'] + (['-DREALSC', '-y', S] if REAL else []) + [ '-s', 'tb', '-o', vvp, '-I' + gdir, '-I' + RTL, '-P', 'tb.IN_BASE=%d' % d['in_base'], '-P', 'tb.OUTW=%d' % d['outw'], '-y', FP, '-y', S, '-y', RTL, '-I', FP, '-I', S,
    os.path.join(HERE, 'tb_wfused_v1.v'), os.path.join(gdir, 'board_top_wfgrid.v'), os.path.join(HERE, 'wfram', 'board_uart_rx.v'), os.path.join(HERE, 'wfram', 'board_uart_tx.v'), os.path.join(FP, 'sc_top_k7_fused_v2.v' if REAL else 'sc_top_k7_fused_v1.v'), os.path.join(RTL, 'wf_sc_adapter_v1.v'), os.path.join(FP, 'bscane2_stub_v1.v')]
    + [os.path.join(RTL, f) for f in simm.FILES], check=True)
lines = ['W c0 0000001f', 'W c1 00000000', 'W %02x %08x' % (0x80 + SRC, X), 'W 00 %08x' % ent(SRC, 2, IN, 1), 'G 00', 'A', 'W 00 %08x' % ent(OUT, 2, ANS, 1), 'G 00']
cf = os.path.join(tmp, 'cmds.txt'); open(cf, 'w').write('\n'.join(lines) + '\n')
out = subprocess.run(['vvp', vvp, '+cmds=' + cf, '+img=' + img], capture_output=True, text=True, timeout=110).stdout
print(out[-1500:])
q = [ln.split() for ln in out.splitlines() if ln.startswith('Q ')]
if len(q) == 2:
    want = (2 * X + 1) & 0xFFFFFFFF
    print('run 1: status %s word %08x (the input word)   run 2: status %s word %08x   expected %08x   -> %s' % (q[0][1], int(q[0][2]), q[1][1], int(q[1][2]), want, 'PASS' if int(q[1][2]) == want and q[1][1] == '3' and int(q[0][2]) == X else 'FAIL'))
else: print('FAIL: %d Q lines' % len(q))
