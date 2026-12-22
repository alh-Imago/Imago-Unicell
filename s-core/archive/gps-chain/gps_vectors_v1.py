#!/usr/bin/env python3
"""gps_vectors_v1.py (ledger #2209): vectors for tb_wf_hexn_gps_v1.v. Writes /tmp/gps_vec.txt, lines `F hex32 class`: a synthetic track (offsets in units of 1e-5 degree from a base, 14-bit signed), with bit flips in the 28 payload bits at several rates and two outages, and the class the front end must give, from an exact integer copy of the RTL arithmetic (north x 1139 >> 10, east x 686 >> 10, clamp +-32767, squares, limits T x steps) and the counted-bank model of the Hex-N layer (acc = 10 x ones, reach at 25, burst = min(6, acc-25)+1, unique longest burst = class, else NONE = 15). usage: python3 gps_vectors_v1.py [N]"""
import sys, math, random
N = int(sys.argv[1]) if len(sys.argv) > 1 else 300
E0 = (20, 25, 30, 35); E1 = (30, 36, 44, 55); E2 = (150, 170, 200, 250)
def s14(v): v &= 0x3FFF; return v - 0x4000 if v & 0x2000 else v
def bank(w):
    cnt = []
    for k in range(3):
        net = sum(w[4 * k:4 * k + 4]); acc = min(127, 10 * net); cnt.append(0 if acc < 25 else min(6, acc - 25) + 1)
    m = max(cnt); return 15 if m == 0 or cnt.count(m) > 1 else cnt.index(m)
class FE:
    def __init__(s): s.have = False; s.ref = (0, 0); s.rs = 0
    def fix(s, n, e):
        rn, re_ = s.ref if s.have else (n, e); dn, de = n - rn, e - re_; steps = 127 if s.rs == 127 else s.rs + 1
        cl = lambda v: max(-32767, min(32767, v)); nm = cl((dn * 1139) >> 10); em = cl((de * 686) >> 10); d2 = nm * nm + em * em
        sq = lambda t: (t * steps) ** 2
        le150 = d2 <= sq(150)
        w = [d2 <= sq(t) for t in E0] + [d2 >= sq(t) and le150 for t in E1] + [d2 > sq(t) for t in E2]
        c = bank(w)
        if c == 0: s.have = True; s.ref = (n, e); s.rs = 0
        elif s.rs != 127: s.rs += 1
        return c
rnd = random.Random(2209); x = y = 0.0; hd = 1.0; sp = 11.0; fe = FE(); out = []
def corrupt_bit(n, e, rnd):
    b = rnd.randrange(28)
    w = ((n & 0x3FFF) << 14) | (e & 0x3FFF); w ^= 1 << b; return s14(w >> 14), s14(w)
for i in range(N):
    hd += rnd.gauss(0, 0.05); sp = min(14.0, max(8.0, sp + rnd.gauss(0, 0.3)))
    x += sp * math.sin(hd); y += sp * math.cos(hd)
    # keep inside the 14-bit range: a track that turns back, offsets in units
    n = int(round(y / 1.113 + rnd.gauss(0, 2) / 1.113)); e = int(round(x / 0.670 + rnd.gauss(0, 2) / 0.670))
    n = max(-8000, min(8000, n)); e = max(-8000, min(8000, e))
    rate = 0.02 if i < 100 else 0.10 if i < 200 else 0.20
    if (120 <= i < 140) or (250 <= i < 270): bad = True      # two outages of 20 fixes
    else: bad = rnd.random() < rate and i > 0
    if bad: n, e = corrupt_bit(n, e, rnd)
    c = fe.fix(n, e); w = ((n & 0x3FFF) << 14) | (e & 0x3FFF); out.append('F %08x %d' % (w, c))
open('/tmp/gps_vec.txt', 'w').write('\n'.join(out) + '\n'); print('%d vectors, classes: %s' % (N, {k: sum(1 for l in out if int(l.split()[2]) == k) for k in (0, 1, 2, 15)}))
