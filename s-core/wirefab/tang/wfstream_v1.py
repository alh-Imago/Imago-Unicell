#!/usr/bin/env python3
"""wfstream_v1.py (ledger #2091): the SERIAL BUFFER in the RTL simulation (gen_grid_v30 --routes --tol --stream, wfgrid_sim_v28), 6 x 4 plugboard as wfhold_v1.py; frames of 32 bits.
 S1 HOLD route 0 (source 0 -> ID 3, sink 19), S2 KEEP+HOLD route 1 (source 3 -> ID 9, sink 22, at route base 1);
 then: U 20 frames, P route 0 20: all 20 arrive in the receive RAM and Y gives them back equal; U 12 other frames, P route 1 12, Y 12 equal;
 refusals: P route 5 (no record), P route 0 with n = 0, P route 0 with n = 600; a plain run (cells reset) and then P route 0: refused;
 a P after a fresh HOLD run again works (the receive RAM holds the new frames).
  python3 wfstream_v1.py"""
import os, sys, random
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import wfgrid_sim_v28 as simm
import wfhold_v1 as h, wfroutes_v1 as rt
W, H = 6, 4
HOLD, KEEP = h.HOLD, h.KEEP
def setup(words, script, mode, base, rd=0, slen=31):
    ws = [(0x40 + c, ((0x100 | h.SINKS[c]) << 16) if c in h.SINKS else 0) for c in range(W * H)]
    ws += [(0x80 + k, words.get(k, 0)) for k in h.SRCS]
    ws += [(0xC0, slen | (base << 16) | (rd << 24))] + [(i, e) for i, e in enumerate(script)]
    return ['W %02x %08x' % (a, d) for a, d in ws] + ['G %02x' % mode, 'T']
def main():
    rnd = random.Random(2091)
    FA = [rnd.getrandbits(32) for _ in range(18)] + [0xFFFFFFFF, 0x80000001]
    FB = [rnd.getrandbits(32) for _ in range(12)]
    FC = [rnd.getrandbits(32) for _ in range(5)]
    L = []
    L += setup({0: 0x12345678}, [rt.ent(0, 6, 3, 1)], HOLD, 0)                    # S1
    L += setup({3: 0x0BADF00D}, [rt.ent(3, 6, 9, 1)], KEEP | HOLD, 1)             # S2
    L += ['U %d' % len(FA)] + ['%08x' % x for x in FA] + ['P 0 %d' % len(FA), 'Y %d' % len(FA)]       # route 0
    L += ['U %d' % len(FB)] + ['%08x' % x for x in FB] + ['P 1 %d' % len(FB), 'Y %d' % len(FB)]       # route 1
    L += ['P 5 3', 'P 0 0', 'P 0 600']                                                                  # refusals
    L += setup({0: 0x11111111}, [rt.ent(0, 6, 3, 1)], 0, 0)                      # a plain run: the table holds only a route that is not held
    L += ['U %d' % len(FC)] + ['%08x' % x for x in FC] + ['P 0 %d' % len(FC)]                         # refused: not held
    L += setup({0: 0x22222222}, [rt.ent(0, 6, 3, 1)], HOLD, 0)                    # a fresh held route
    L += ['P 0 %d' % len(FC), 'Y %d' % len(FC)]                                                         # FC still in the transmit RAM
    d = simm.Design(W, H, kinds=h.KINDS, watch=40, anysink=True, idcell=True, hold=True, routes=True, tol=True, stream=True)
    out = d._exec(L, 0, timeout=1800)
    us = [ln.split() for ln in out.splitlines() if ln.startswith('U ')]; ps = [ln.split() for ln in out.splitlines() if ln.startswith('P ')]; ys = [int(ln.split()[1], 16) for ln in out.splitlines() if ln.startswith('Y ')]
    bad = 0
    def chk(name, ok, info=''):
        nonlocal bad; bad += not ok; print('%-70s %s %s' % (name, 'OK' if ok else 'FAILED', info))
    if len(ps) != 7 or len(us) != 3: print(out[-1500:]); raise SystemExit('simulation gave %d P and %d U lines' % (len(ps), len(us)))
    chk('U 20 frames stored', us[0] == ['U', str(len(FA))])
    chk('P route 0, 20 frames: status 0, 20 played', ps[0][1:3] == ['0', '20'], 'clocks %s (%.1f a frame)' % (ps[0][3], int(ps[0][3]) / 20))
    chk('Y 20: the receive RAM equals the frames sent', ys[:20] == FA)
    chk('P route 1, 12 frames: status 0, 12 played', ps[1][1:3] == ['0', '12'], 'clocks %s' % ps[1][3])
    chk('Y 12: equal', ys[20:32] == FB)
    chk('P route 5 (no record): refused, status 1', ps[2][1] == '1')
    chk('P route 0 with n = 0: refused', ps[3][1] == '1')
    chk('P route 0 with n = 600: refused', ps[4][1] == '1')
    chk('P after a plain run (route not held): refused', ps[5][1] == '1')
    chk('P after a fresh HOLD run: 5 frames, status 0', ps[6][1:3] == ['0', '5'])
    chk('Y 5: the frames uploaded before are played now', ys[32:37] == FC)
    print('STREAM RESULT %s checks bad=%d' % ('PASS' if not bad else 'FAIL', bad)); sys.exit(1 if bad else 0)
if __name__ == '__main__': main()
