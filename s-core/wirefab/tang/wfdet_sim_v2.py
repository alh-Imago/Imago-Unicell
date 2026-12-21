#!/usr/bin/env python3
"""wfdet_sim_v1.py (ledger #2173): the DETECTOR in front of the wirefab (gen_grid_v48 --ports2, command g, wf_det_adapter_v1), fabric only, stub S-Core. Was wfcore_sim_v1.py (ledger #2159): COMPUTE CORES in the 16 x 8 fused grid (gen_grid_v44, kinds C at cells 18 and 19, extra source S at cell 2). The stub S-Core is used (no -DREALSC): only the fabric is tested. Runs (plain, 32-bit words): a source 0 + source 2 -> add core 18 -> sink 127; xor core 19 the same; then add of two cores (add 18 -> xor 19 with source 4... see list). Usage: python3 wfcore_sim_v1.py"""
import os, sys, subprocess, tempfile, random
HERE = os.path.dirname(os.path.abspath(__file__)); S = os.path.join(HERE, '..', '..')
sys.path.insert(0, HERE); sys.path.insert(0, S)
import wfgrid_sim_v38 as simm, fused_image_v2 as FI
import wfprog_v4 as P, wfdet_teach_v1 as DT, wfdet_teach_v2 as D2
W, H, SRC, SRC2, OUT, IN, ANS, DIN, DOUT = 16, 8, 0, 2, 16, 113, 127, 10, 9
RSNK = {0: 100, 1: 101, 2: 102, 3: 103}
KINDS = ''.join('S' if c in (SRC, SRC2, OUT, DOUT) else 'K' if c in (IN, ANS, DIN) or c in RSNK.values() else 'W' for c in range(W * H))
def ent(s, port, dst, last=0, role=0): return (s << 8) | (role << 16) | (port << 18) | dst | (last << 31)
tmp = tempfile.mkdtemp(prefix='wfus_'); gdir = os.path.join(tmp, 'grid')
subprocess.run([sys.executable, os.path.join(HERE, 'gen_grid_v48.py'), '--w', str(W), '--h', str(H), '--out', gdir, '--ports', '%d,%d' % (IN, OUT), '--ports2', '%d,%d' % (DIN, DOUT), '--hold', '--routes', '--stream', '--sharedbuf', '--tol', '--anysink', '--idcell', '--watch', '40', '--auto', '--sel', '--kinds', KINDS], check=True, capture_output=True)

img = os.path.join(tmp, 'img.txt'); open(img, 'w').write('')
vvp = os.path.join(tmp, 'w.vvp'); RTL = os.path.join(HERE, '..', 'rtl'); FP = os.path.join(S, 'fpga')
subprocess.run(['iverilog', '-g2012', '-DSIM', '-y', S, '-s', 'tb', '-o', vvp, '-I' + gdir, '-I' + RTL, '-y', FP,
    os.path.join(HERE, 'tb_wfdet_v2.v'), os.path.join(gdir, 'board_top_wfgrid.v'), os.path.join(HERE, 'wfram', 'board_uart_rx.v'), os.path.join(HERE, 'wfram', 'board_uart_tx.v'), os.path.join(FP, 'sc_top_k7_fused_v4.v'), os.path.join(FP, 'bscane2_stub_v1.v')]
    + [os.path.join(RTL, f) for f in simm.FILES] + [os.path.join(RTL, 'wf_sc_adapter_v3.v'), os.path.join(RTL, 'wf_det_adapter_v2.v')], check=True)
M = 0xFFFFFFFF; rnd = random.Random(2170)
A = D2.bank(D2.PAT_A, 2170); B = D2.bank(D2.PAT_B, 2173)
lines = ['W c0 0000001f', 'W c1 00000000']
for sel, sk in RSNK.items(): lines += ['W %02x %08x' % (0x20 + 4 * sel + 0, ent(SRC2, 2, sk, 1, 0)), 'W %02x 00000000' % (0x20 + 4 * sel + 1), 'W %02x 00000000' % (0x20 + 4 * sel + 2)]
plan = []
def cfgframes(bank):
    for fr in D2.frames(*bank):
        lines.extend(['W %02x %08x' % (0x80 + SRC, fr), 'W 00 %08x' % ent(SRC, 2, DIN, 1, 0), 'G 00', 'D 3000'])
def windows(pat, bank, ws):
    for w in ws:
        cl, cf_ = DT.classify(w, *bank); pay = rnd.getrandbits(32); word = D2.window_word(w, rnd)
        lines.extend(['W %02x %08x' % (0x80 + SRC, word), 'W %02x %08x' % (0x80 + SRC2, pay), 'W 00 %08x' % ent(SRC, 2, DIN, 1, 0), 'G 00', 'D 3000',
                      'W 00 %08x' % ent(DOUT, 2, ANS, 1, 0), 'j', 'D 25000', 'q'])
        plan.append((w, cl, cf_, pay))
# 1. the build's own bank A (as #2172), 3 windows that differ between the banks
windows(D2.PAT_A, A, [D2.sample(D2.PAT_A, 0, 0.0, rnd), D2.sample(D2.PAT_A, 1, 0.0, rnd), D2.sample(D2.PAT_A, 2, 0.1, rnd)])
# 2. load bank B through the grid, then test it
cfgframes(B)
windows(D2.PAT_B, B, [D2.sample(D2.PAT_B, 0, 0.0, rnd), D2.sample(D2.PAT_B, 1, 0.0, rnd), D2.sample(D2.PAT_B, 2, 0.1, rnd), D2.sample(D2.PAT_A, 1, 0.0, rnd), rnd.getrandbits(12)])
# 3. load bank A again, test it
cfgframes(A)
windows(D2.PAT_A, A, [D2.sample(D2.PAT_A, 0, 0.0, rnd), D2.sample(D2.PAT_A, 1, 0.1, rnd), D2.sample(D2.PAT_B, 0, 0.0, rnd)])
cf = os.path.join(tmp, 'cmds.txt'); open(cf, 'w').write('\n'.join(lines) + '\n')
out = subprocess.run(['vvp', vvp, '+cmds=' + cf, '+img=' + img], capture_output=True, text=True, timeout=3000).stdout
open('/tmp/det3_full.log', 'w').write(out); print(out[-700:])
ars = [ln.split() for ln in out.splitlines() if ln.startswith('AR ')]
bad = 0; hist = {0: 0, 1: 0, 2: 0, 3: 0}
for (w, cl, cf_, pay), r in zip(plan, ars):
    want = RSNK[cl]; ok = r[2] == '1' and r[3] == '0' and int(r[4]) == 3 and int(r[5]) == pay and int(r[6]) == want; bad += not ok; hist[cl] += 1
    print('window %03x: model class %s (%s) -> sink %d; got sink %s status %s word %s  %s' % (w, cl if cl < 3 else 'NONE', 'conf %d' % cf_, want, r[6], r[4], 'ok' if int(r[5]) == pay else 'WORD BAD', 'ok' if ok else 'BAD'))
print('DETECTOR RUN-TIME BANK SIM: %s (%d windows, %d records; classes 0,1,2,NONE: %s)' % ('PASS' if not bad and len(ars) == len(plan) else 'FAIL', len(plan), len(ars), hist))
