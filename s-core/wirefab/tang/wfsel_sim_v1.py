#!/usr/bin/env python3
"""wfsel_sim_v1.py (ledger #2161): COMPUTE CORES in the 16 x 8 fused grid (gen_grid_v44, kinds C at cells 18 and 19, extra source S at cell 2). The stub S-Core is used (no -DREALSC): only the fabric is tested. Runs (plain, 32-bit words): a source 0 + source 2 -> add core 18 -> sink 127; xor core 19 the same; then add of two cores (add 18 -> xor 19 with source 4... see list). Usage: python3 wfcore_sim_v1.py"""
import os, sys, subprocess, tempfile, random
HERE = os.path.dirname(os.path.abspath(__file__)); S = os.path.join(HERE, '..', '..')
sys.path.insert(0, HERE); sys.path.insert(0, S)
import wfgrid_sim_v38 as simm, fused_image_v2 as FI
import wfprog_v4 as P
W, H, SRC, SRC2, OUT, IN, ANS = 16, 8, 0, 2, 16, 113, 127
SNK = {100: 3, 110: 5, 120: 9}
KINDS = ''.join('S' if c in (SRC, SRC2, OUT) else 'K' if c in (IN, ANS) else 'K' if c in SNK else 'W' for c in range(W * H))
def ent(s, port, dst, last=0, role=0): return (s << 8) | (role << 16) | (port << 18) | dst | (last << 31)
tmp = tempfile.mkdtemp(prefix='wfus_'); gdir = os.path.join(tmp, 'grid')
subprocess.run([sys.executable, os.path.join(HERE, 'gen_grid_v45.py'), '--w', str(W), '--h', str(H), '--out', gdir, '--ports', '%d,%d' % (IN, OUT), '--hold', '--routes', '--stream', '--sharedbuf', '--tol', '--anysink', '--idcell', '--watch', '40', '--auto', '--sel', '--kinds', KINDS], check=True, capture_output=True)

img = os.path.join(tmp, 'img.txt'); open(img, 'w').write('')
vvp = os.path.join(tmp, 'w.vvp'); RTL = os.path.join(HERE, '..', 'rtl'); FP = os.path.join(S, 'fpga')
subprocess.run(['iverilog', '-g2012', '-DSIM', '-y', S, '-s', 'tb', '-o', vvp, '-I' + gdir, '-I' + RTL, '-y', FP,
    os.path.join(HERE, 'tb_wfused_v6.v'), os.path.join(gdir, 'board_top_wfgrid.v'), os.path.join(HERE, 'wfram', 'board_uart_rx.v'), os.path.join(HERE, 'wfram', 'board_uart_tx.v'), os.path.join(FP, 'sc_top_k7_fused_v4.v'), os.path.join(FP, 'bscane2_stub_v1.v')]
    + [os.path.join(RTL, f) for f in simm.FILES] + [os.path.join(RTL, 'wf_sc_adapter_v3.v')], check=True)
M = 0xFFFFFFFF; rnd = random.Random(2161)
tests = [(3, 100), (5, 110), (9, 120), (5, 110), (3, 100), (9, 120)]
lines = ['W c0 0000001f', 'W c1 00000000'] + ['W %02x %08x' % (0x40 + c, (0x100 | i) << 16) for c, i in SNK.items()]
lines += ['W 37 %08x' % ent(SRC2, 6, 0, 1, 0)]
exp = []
for k, cell in tests:
    pay = rnd.getrandbits(32); key = (rnd.getrandbits(24) << 8) | k; exp.append((k, cell, pay))
    lines += ['W %02x %08x' % (0x80 + SRC, key), 'W %02x %08x' % (0x80 + SRC2, pay), 'W 00 %08x' % ent(SRC, 2, ANS, 1, 0), 'd', 'D 20000', 'q']
cf = os.path.join(tmp, 'cmds.txt'); open(cf, 'w').write('\n'.join(lines) + '\n')
out = subprocess.run(['vvp', vvp, '+cmds=' + cf, '+img=' + img], capture_output=True, text=True, timeout=3000).stdout
print(out[-1500:])
ars = [ln.split() for ln in out.splitlines() if ln.startswith('AR ')]
bad = 0
for (k, cell, pay), r in zip(exp, ars):
    ok = r[2] == '1' and r[3] == '0' and int(r[4]) == 3 and int(r[5]) == pay and int(r[6]) == cell; bad += not ok
    print('key ID %d: want sink %d word %08x   got sink %s word %08x status %s done %s bad %s  %s' % (k, cell, pay, r[6], int(r[5]), r[4], r[2], r[3], 'ok' if ok else 'BAD'))
print('DATA-CHOSEN PATH SIM: %s (%d runs, %d records)' % ('PASS' if not bad and len(ars) == len(exp) else 'FAIL', len(exp), len(ars)))
