#!/usr/bin/env python3
"""wfcore_sim_v2.py (ledger #2159): COMPUTE CORES in the 16 x 8 fused grid (gen_grid_v44, kinds C at cells 18 and 19, extra source S at cell 2). The stub S-Core is used (no -DREALSC): only the fabric is tested. Runs (plain, 32-bit words): a source 0 + source 2 -> add core 18 -> sink 127; xor core 19 the same; then add of two cores (add 18 -> xor 19 with source 4... see list). Usage: python3 wfcore_sim_v1.py"""
import os, sys, subprocess, tempfile, random
HERE = os.path.dirname(os.path.abspath(__file__)); S = os.path.join(HERE, '..', '..')
sys.path.insert(0, HERE); sys.path.insert(0, S)
import wfgrid_sim_v38 as simm, fused_image_v2 as FI
import wfprog_v4 as P, fused_image_v2 as FI
W, H, SRC, SRC2, OUT, IN, ANS, C1, C2 = 16, 8, 0, 2, 16, 113, 127, 18, 19
KINDS = ''.join('S' if c in (SRC, SRC2, OUT) else 'K' if c in (IN, ANS) else 'C' if c in (C1, C2) else 'W' for c in range(W * H))
def ent(s, port, dst, last=0, role=0): return (s << 8) | (role << 16) | (port << 18) | dst | (last << 31)
tmp = tempfile.mkdtemp(prefix='wfus_'); gdir = os.path.join(tmp, 'grid')
subprocess.run([sys.executable, os.path.join(HERE, 'gen_grid_v44.py'), '--w', str(W), '--h', str(H), '--out', gdir, '--ports', '%d,%d' % (IN, OUT), '--hold', '--routes', '--stream', '--sharedbuf', '--tol', '--anysink', '--idcell', '--watch', '40', '--auto', '--kinds', KINDS], check=True, capture_output=True)

d = FI.build(1, 'vscale'); img = os.path.join(tmp, 'img.txt')
with open(img, 'w') as f:
    for a in sorted(d['image']): f.write('%x %x\n' % (a, d['image'][a]))
vvp = os.path.join(tmp, 'w.vvp'); RTL = os.path.join(HERE, '..', 'rtl'); FP = os.path.join(S, 'fpga')
subprocess.run(['iverilog', '-g2012', '-DSIM', '-DREALSC', '-y', S, '-s', 'tb', '-o', vvp, '-I' + gdir, '-I' + RTL, '-P', 'tb.IN_BASE=%d' % d['in_base'], '-P', 'tb.LEN_A=%d' % d['len_a'], '-P', 'tb.OUTMAX=32', '-y', FP,
    os.path.join(HERE, 'tb_wfused_v5.v'), os.path.join(gdir, 'board_top_wfgrid.v'), os.path.join(HERE, 'wfram', 'board_uart_rx.v'), os.path.join(HERE, 'wfram', 'board_uart_tx.v'), os.path.join(FP, 'sc_top_k7_fused_v4.v'), os.path.join(FP, 'bscane2_stub_v1.v')]
    + [os.path.join(RTL, f) for f in simm.FILES] + [os.path.join(RTL, 'wf_sc_adapter_v3.v')], check=True)
M = 0xFFFFFFFF; rnd = random.Random(2159)
tests = []
for op, cell in (('add', C1), ('xor', C2)):
    for _ in range(1):
        a, b = rnd.getrandbits(32), rnd.getrandbits(32)
        exp = {'add': (a + b) & M, 'xor': a ^ b, 'sub': (a - b) & M, 'and': a & b}[op]
        tests.append((op, cell, a, b, exp))
lines = ['W c0 0000001f', 'W c1 00000000']
for op, cell, a, b, exp in tests:
    (to, tn), _n = P.OPS[op]
    lines += ['W %02x %08x' % (0x40 + cell, to | (tn << 8)), 'W %02x %08x' % (0x80 + SRC, a), 'W %02x %08x' % (0x80 + SRC2, b),
              'W 00 %08x' % ent(SRC, 3, cell, 0, 0), 'W 01 %08x' % ent(SRC2, 4, cell, 0, 0), 'W 02 %08x' % ent(cell, 2, ANS, 1, 2), 'G 00', 'D 6000']
CH = []
for op, cell in (('add', C1), ('xor', C2)):
    a, b = rnd.getrandbits(32), rnd.getrandbits(32); v = {'add': (a + b) & M, 'xor': a ^ b}[op]; CH.append((op, cell, a, b, (2 * v + 1) & M))
for op, cell, a, b, exp in CH:
    (to, tn), _n = P.OPS[op]
    lines += ['W %02x %08x' % (0x40 + cell, to | (tn << 8)), 'W %02x %08x' % (0x80 + SRC, a), 'W %02x %08x' % (0x80 + SRC2, b),
              'W 00 %08x' % ent(SRC, 3, cell, 0, 0), 'W 01 %08x' % ent(SRC2, 4, cell, 0, 0), 'W 02 %08x' % ent(cell, 2, IN, 1, 2), 'G 10',
              'W c0 0001001f', 'W 00 %08x' % ent(OUT, 2, ANS, 1), 'b 1 1', 'D 60000', 'q', 'W c0 0000001f']
cf = os.path.join(tmp, 'cmds.txt'); open(cf, 'w').write('\n'.join(lines) + '\n')
out = subprocess.run(['vvp', vvp, '+cmds=' + cf, '+img=' + img], capture_output=True, text=True, timeout=3000).stdout
print(out[-1800:])
qs = [ln.split() for ln in out.splitlines() if ln.startswith('Q ')]
ars = [ln.split() for ln in out.splitlines() if ln.startswith('AR ')]
bad = 0
for (op, cell, a, b, exp), q in zip(tests, qs):
    got = int(q[2]); ok = got == exp and int(q[1]) == 3; bad += not ok
    print('core only  %s cell %d  %08x , %08x  want %08x got %08x  %s' % (op, cell, a, b, exp, got, 'ok' if ok else 'BAD'))
for (op, cell, a, b, exp), r in zip(CH, ars):
    got = int(r[5]); ok = got == exp and r[2] == '1' and r[3] == '0'; bad += not ok
    print('core -> S-Core  %s cell %d  %08x , %08x  want %08x got %08x done %s bad %s  %s' % (op, cell, a, b, exp, got, r[2], r[3], 'ok' if ok else 'BAD'))
print('CORE+SCORE SIM: %s' % ('PASS' if not bad and len(qs) >= len(tests) and len(ars) == len(CH) else 'FAIL'))
