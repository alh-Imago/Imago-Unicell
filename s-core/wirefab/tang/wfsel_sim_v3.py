#!/usr/bin/env python3
"""wfsel_sim_v3.py (ledger #2166): the DATA-CHOSEN CHOICE (gen_grid_v47 --sel, command f) with the real S-Core: key low 2 bits pick a stored route: 0 = add core 18, 1 = xor core 19, 2 = sink 100, 3 = S-Core input (DATA IN 113; then the host arms the return). Was wfcore_sim_v2.py (ledger #2159): COMPUTE CORES in the 16 x 8 fused grid (gen_grid_v44, kinds C at cells 18 and 19, extra source S at cell 2). The stub S-Core is used (no -DREALSC): only the fabric is tested. Runs (plain, 32-bit words): a source 0 + source 2 -> add core 18 -> sink 127; xor core 19 the same; then add of two cores (add 18 -> xor 19 with source 4... see list). Usage: python3 wfcore_sim_v1.py"""
import os, sys, subprocess, tempfile, random
HERE = os.path.dirname(os.path.abspath(__file__)); S = os.path.join(HERE, '..', '..')
sys.path.insert(0, HERE); sys.path.insert(0, S)
import wfgrid_sim_v38 as simm, fused_image_v2 as FI
import wfprog_v4 as P, fused_image_v2 as FI
W, H, SRC, SRC2, SRC3, OUT, IN, ANS, C1, C2, SK2 = 16, 8, 0, 2, 4, 16, 113, 127, 18, 19, 100
KINDS = ''.join('S' if c in (SRC, SRC2, SRC3, OUT) else 'K' if c in (IN, ANS, SK2) else 'C' if c in (C1, C2) else 'W' for c in range(W * H))
def ent(s, port, dst, last=0, role=0): return (s << 8) | (role << 16) | (port << 18) | dst | (last << 31)
tmp = tempfile.mkdtemp(prefix='wfus_'); gdir = os.path.join(tmp, 'grid')
subprocess.run([sys.executable, os.path.join(HERE, 'gen_grid_v47.py'), '--w', str(W), '--h', str(H), '--out', gdir, '--ports', '%d,%d' % (IN, OUT), '--hold', '--routes', '--stream', '--sharedbuf', '--tol', '--anysink', '--idcell', '--watch', '40', '--auto', '--sel', '--kinds', KINDS], check=True, capture_output=True)

d = FI.build(1, 'vscale'); img = os.path.join(tmp, 'img.txt')
with open(img, 'w') as f:
    for a in sorted(d['image']): f.write('%x %x\n' % (a, d['image'][a]))
vvp = os.path.join(tmp, 'w.vvp'); RTL = os.path.join(HERE, '..', 'rtl'); FP = os.path.join(S, 'fpga')
subprocess.run(['iverilog', '-g2012', '-DSIM', '-DREALSC', '-y', S, '-s', 'tb', '-o', vvp, '-I' + gdir, '-I' + RTL, '-P', 'tb.IN_BASE=%d' % d['in_base'], '-P', 'tb.LEN_A=%d' % d['len_a'], '-P', 'tb.OUTMAX=32', '-y', FP,
    os.path.join(HERE, 'tb_wfused_v8.v'), os.path.join(gdir, 'board_top_wfgrid.v'), os.path.join(HERE, 'wfram', 'board_uart_rx.v'), os.path.join(HERE, 'wfram', 'board_uart_tx.v'), os.path.join(FP, 'sc_top_k7_fused_v4.v'), os.path.join(FP, 'bscane2_stub_v1.v')]
    + [os.path.join(RTL, f) for f in simm.FILES] + [os.path.join(RTL, 'wf_sc_adapter_v3.v')], check=True)
M = 0xFFFFFFFF; rnd = random.Random(2166)
lines = ['W c0 0000001f', 'W c1 00000000']
for op, cell in (('add', C1), ('xor', C2)):
    (to, tn), _n = P.OPS[op]; lines.append('W %02x %08x' % (0x40 + cell, to | (tn << 8)))
T = {0: [ent(SRC2, 3, C1, 0, 0), ent(SRC3, 4, C1, 0, 0), ent(C1, 2, ANS, 1, 2)], 1: [ent(SRC2, 3, C2, 0, 0), ent(SRC3, 4, C2, 0, 0), ent(C2, 2, ANS, 1, 2)],
     2: [ent(SRC2, 2, SK2, 1, 0), 0, 0], 3: [ent(SRC2, 2, IN, 1, 0), 0, 0]}
for sel, ws in T.items():
    for i, w in enumerate(ws): lines.append('W %02x %08x' % (0x20 + 4 * sel + i, w))
plan = []
for sel in (0, 1, 2, 3, 1, 0):
    a, b = rnd.getrandbits(32), rnd.getrandbits(32); key = (rnd.getrandbits(30) << 2) | sel
    lines += ['W %02x %08x' % (0x80 + SRC, key), 'W %02x %08x' % (0x80 + SRC2, a), 'W %02x %08x' % (0x80 + SRC3, b), 'W 00 %08x' % ent(SRC, 2, ANS, 1, 0), 'f', 'D 25000', 'q']
    if sel == 3: lines += ['W c0 0001001f', 'W 00 %08x' % ent(OUT, 2, ANS, 1), 'b 1 1', 'D 60000', 'q', 'W c0 0000001f']
    plan.append((sel, a, b))
cf = os.path.join(tmp, 'cmds.txt'); open(cf, 'w').write('\n'.join(lines) + '\n')
out = subprocess.run(['vvp', vvp, '+cmds=' + cf, '+img=' + img], capture_output=True, text=True, timeout=3000).stdout
open('/tmp/sel3_full.log', 'w').write(out); print(out[-900:])
ars = [ln.split() for ln in out.splitlines() if ln.startswith('AR ')]
bad = 0; ai = 0; names = {0: 'add core', 1: 'xor core', 2: 'sink 100', 3: 'S-Core'}
for sel, a, b in plan:
    r = ars[ai]; ai += 1
    want, wcell = {0: ((a + b) & M, 127), 1: (a ^ b, 127), 2: (a, SK2), 3: (a, IN)}[sel]
    ok = r[2] == '1' and int(r[4]) == 3 and int(r[5]) == want and int(r[6]) == wcell
    extra = ''
    if sel == 3:
        r2 = ars[ai]; ai += 1; w2 = (2 * a + 1) & M; ok2 = r2[2] == '1' and r2[3] == '0' and int(r2[5]) == w2; ok = ok and ok2; extra = '  S-Core answer %08x (want %08x)' % (int(r2[5]), w2)
    bad += not ok
    print('key sel %d (%s): sink %s word %08x (want %08x)%s  %s' % (sel, names[sel], r[6], int(r[5]), want, extra, 'ok' if ok else 'BAD'))
print('DATA-CHOSEN CHOICE SIM: %s (%d selects)' % ('PASS' if not bad and ai == len(ars) else 'FAIL', len(plan)))
