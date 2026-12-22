#!/usr/bin/env python3
"""wfgps_sim_v2.py (ledger #2215): the GPS chain through the full simulated fused design: fix frames -> wf_hexn_gps_v2 (KEYALL 1) -> route memory -> S-Core input -> the GPS filter job (programs/gps_filter_v2.s, image fused_image_v3.py) -> answer word at sink 127; expected answers from gps_chain_model_v8 (front end copy + filter step + answer packing). Env NW (fixes), WAIT (clocks), REUSE=1 re-evaluates /tmp/gps_full3.log.
(was wfdet_sim_v9.py (ledger #2199): wfdet_sim_v8.py (left as is) with gen_grid_v53 --ram10 --rsel 4 (16 route slots at RAM 0x40.., sink tables on page 1). Same test as v8; same answers expected."""
"""wfdet_sim_v7.py (ledger #2190): wfdet_sim_v6.py (left as is, FAILED: #2189) with the detector adapter v4 (in_ready = 1). Was wfdet_sim_v8.py (ledger #2194): wfdet_sim_v7.py (left as is) with the REAL S-Core (vscale job, answer 2x+1) and gen_grid_v52 --scret: classes 0,2,1,2, class 2 = the S-Core input cell 113 (sink ID 0x12 in its table word), return header at RAM 0x36; the delivered word of a class 2 word must be 2x+1 of the word sent, sink 127, flag via-S-Core. Was wfdet_sim_v6.py (ledger #2189): wfdet_sim_v5.py (left as is) with a BAD stored route in the slot of class 0 (RAM 0x20 = route to cell 50, which is not a sink); words of classes 0,1,0,1: word 0 must fail its replay, clear the slot, be searched and delivered (flag FIRST), word 1 searched, words 2 and 3 replayed. Was wfdet_sim_v5.py (ledger #2188): wfdet_sim_v4.py (left as is) with gen_grid_v51 --rmem 0x10: no stored routes are written by the host, only the template (RAM 0x37) and the sink IDs 0x10 + class; words of classes 0,1,2,0,1,2: the first three must be searched, the repeats replayed. Was wfdet_sim_v4.py (ledger #2186): wfdet_sim_v3.py (left as is) with gen_grid_v50 --loopclk: the sink cell is the low 8 bits of frame n+i and the clocks per word are above them. Was wfdet_sim_v1.py (ledger #2173): the DETECTOR in front of the wirefab (gen_grid_v48 --ports2, command g, wf_det_adapter_v1), fabric only, stub S-Core. Was wfcore_sim_v1.py (ledger #2159): COMPUTE CORES in the 16 x 8 fused grid (gen_grid_v44, kinds C at cells 18 and 19, extra source S at cell 2). The stub S-Core is used (no -DREALSC): only the fabric is tested. Runs (plain, 32-bit words): a source 0 + source 2 -> add core 18 -> sink 127; xor core 19 the same; then add of two cores (add 18 -> xor 19 with source 4... see list). Usage: python3 wfcore_sim_v1.py"""
import os, sys, subprocess, tempfile, random
HERE = os.path.dirname(os.path.abspath(__file__)); S = os.path.join(HERE, '..', '..')
sys.path.insert(0, HERE); sys.path.insert(0, S)
import wfgrid_sim_v38 as simm, fused_image_v4 as FI, gps_chain_model_v8 as GM, gps_chain_model_v9 as G9
import wfprog_v4 as P, wfdet_teach_v1 as DT, wfdet_teach_v2 as D2
W, H, SRC, SRC2, OUT, IN, ANS, DIN, DOUT = 16, 8, 0, 2, 16, 113, 127, 10, 9
RSNK = {0: 100, 1: 101, 2: 102, 15: 103}   # v10: class 15 = NONE of the Hex-N layer
KINDS = ''.join('S' if c in (SRC, SRC2, OUT, DOUT) else 'K' if c in (IN, ANS, DIN) or c in RSNK.values() else 'W' for c in range(W * H))
def ent(s, port, dst, last=0, role=0): return (s << 8) | (role << 16) | (port << 18) | dst | (last << 31)
tmp = tempfile.mkdtemp(prefix='wfus_'); gdir = os.path.join(tmp, 'grid')
subprocess.run([sys.executable, os.path.join(HERE, 'gen_grid_v53.py'), '--w', str(W), '--h', str(H), '--out', gdir, '--ports', '%d,%d' % (IN, OUT), '--ports2', '%d,%d' % (DIN, DOUT), '--loop', str(SRC), '--loopclk', '--rmem', '0x10', '--scret', '--ram10', '--rsel', '4', '--hold', '--routes', '--stream', '--sharedbuf', '--tol', '--anysink', '--idcell', '--watch', '40', '--auto', '--sel', '--kinds', KINDS], check=True, capture_output=True)

d = FI.build(); assert (d['in_base'], d['len_a']) == (813, 806); img = os.path.join(tmp, 'img.txt')
with open(img, 'w') as f:
    for a in sorted(d['image']): f.write('%x %x\n' % (a, d['image'][a]))
vvp = os.path.join(tmp, 'w.vvp'); RTL = os.path.join(HERE, '..', 'rtl'); FP = os.path.join(S, 'fpga')
subprocess.run(['iverilog', '-g2012', '-DSIM', '-DREALSC', '-P', 'tb.IN_BASE=%d' % d['in_base'], '-P', 'tb.LEN_A=%d' % d['len_a'], '-P', 'tb.OUTMAX=32', '-y', S, '-s', 'tb', '-o', vvp, '-I' + gdir, '-I' + RTL, '-y', FP,
    os.path.join(HERE, 'tb_wfgps_v2.v'), os.path.join(gdir, 'board_top_wfgrid.v'), os.path.join(HERE, 'wfram', 'board_uart_rx.v'), os.path.join(HERE, 'wfram', 'board_uart_tx.v'), os.path.join(FP, 'sc_top_k7_fused_v4.v'), os.path.join(FP, 'bscane2_stub_v1.v')]
    + [os.path.join(RTL, f) for f in simm.FILES] + [os.path.join(RTL, 'wf_sc_adapter_v3.v'), os.path.join(RTL, 'wf_hexn_gps_v3.v')] + [os.path.join(RTL, 'hexn_l1', f) for f in sorted(os.listdir(os.path.join(RTL, 'hexn_l1')))], check=True)
M = 0xFFFFFFFF; rnd = random.Random(2211)
NW = int(os.environ.get('NW', '4')); WAIT = int(os.environ.get('WAIT', '2000000'))
lines = ['W c0 0000001f', 'W c1 00000000', 'W 34 %08x' % ent(SRC, 2, DIN, 1, 0), 'W 35 %08x' % ent(DOUT, 2, ANS, 1, 0)]
lines += ['W 37 %08x' % ent(DOUT, 6, 0, 1, 0), 'W 36 %08x' % ent(OUT, 2, ANS, 1, 0)]
lines += ['H 1', 'W %02x %08x' % (IN, (0x100 | 0x10) << 16), 'H 0']       # class 0 (key 0 for every fix) -> ID 0x10 -> the S-Core input cell
# a short synthetic track; fix 2 gets a bit flip (a garbage jump), so the state, the class and the answer all matter
tr = GM.make_track(NW, random.Random(2203)); fx = [(int(round(y / 1.113)), int(round(x / 0.670))) for x, y in tr]
if os.environ.get('CORR'): fx[2] = GM.corrupt_bit(fx[2][0], fx[2][1], random.Random(5)); fx[2] = (fx[2][0] if abs(fx[2][0]) < 8000 else fx[2][0], fx[2][1])
TYPE = {1: 0, 2: 2, 3: 3, 4: 4, 6: 5, 8: 6, 12: 7, 16: 8, 24: 9, 32: 10, 48: 11, 64: 12, 96: 13, 128: 14}
GAPS = {int(k): int(v) for k, v in (kv.split(':') for kv in os.environ.get('GAPS', '2:128').split(',') if kv)}   # fix index : gap in seconds
fe = G9.FE9(); S = GM.new_state(); want = []; words = []
def answer(S):
    cl = lambda v: max(-8192, min(8191, v)); nn = cl((S[0] + 8) >> 4); ee = cl((S[1] + 8) >> 4); g = S[8]; gq = 0 if g == 0 else 1 if g < 3 else 2 if g < 6 else 3
    return (((gq | (4 if S[7] else 0) | (8 if S[9] else 0)) << 28) | ((nn & 0x3FFF) << 14) | (ee & 0x3FFF)) & M
for (a, b_) in fx:
    dt = G9.code_for(GAPS.get(len(words), 1)); c, gap = fe.fix(a, b_, dt); S = G9.step9(S, a, b_, c, gap)[0]; words.append((TYPE[dt] << 28) | ((a & 0x3FFF) << 14) | (b_ & 0x3FFF)); want.append((c, answer(S)))
lines += ['U %d ' % NW + ' '.join('%08x' % wd for wd in words), 'h %d' % NW, 'D %d' % WAIT, 'q', 'Y %d' % (2 * NW)]
cf = os.path.join(tmp, 'cmds.txt'); open(cf, 'w').write('\n'.join(lines) + '\n')
out = open('/tmp/gps_full3.log').read() if os.environ.get('REUSE') else subprocess.run(['vvp', vvp, '+cmds=' + cf, '+img=' + img], capture_output=True, text=True, timeout=20000).stdout
open('/tmp/gps_full3.log', 'w').write(out); print(out[-700:])
ars = [ln.split() for ln in out.splitlines() if ln.startswith('AR ')]
ys = [int(ln.split()[1], 16) for ln in out.splitlines() if ln.startswith('Y ')]
bad = 0; rec = ars[-1] if ars else None
print('record:', rec)
if not rec or rec[2] != '1' or rec[3] != '0' or int(rec[6]) != NW: bad += 1; print('RECORD NOT DONE or BAD (want done, not bad, count %d)' % NW)
if len(ys) != 2 * NW: bad += 1; print('Y gave %d frames, want %d' % (len(ys), 2 * NW))
else:
    for i, (c, wa) in enumerate(want):
        fst = ys[NW + i] >> 31; via = (ys[NW + i] >> 30) & 1
        ok = ys[i] == wa and (ys[NW + i] & 255) == ANS and via == 1 and fst == (1 if i == 0 else 0); bad += not ok
        print('fix %d: front end class %d; answer got %08x want %08x; sink %d, via S-Core %d, %d clocks, %s  %s' % (i, c, ys[i], wa, ys[NW + i] & 255, via, (ys[NW + i] >> 8) & 0xFFFF, 'FIRST' if fst else 'replay', 'ok' if ok else 'NOT OK'))
print('GPS CHAIN SIM: %s (%d fixes)' % ('PASS' if not bad else 'FAIL', NW)); sys.exit(1 if bad else 0)
