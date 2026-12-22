#!/usr/bin/env python3
"""gps_chain_model_v8.py (ledger #2210): the S-Core half of the GPS chain as a state machine that an RV32I program can copy line for line (no multiply, no divide, no squares).
Front end: a Python copy of rtl/wf_hexn_gps_v1.v (class 0 plausible, 1 suspect, 2 garbage, 15 NONE; the job treats 15 like 3).  Filter = the v7 filter with these changes, all so that the core needs only add, shift, compare:
  * units -> metres by shift-add: north x + (x>>3) - (x>>7) (1.117, true 1.113), east (x>>1)+(x>>3)+(x>>5)+(x>>6) (0.672, true 0.670)
  * the gates compare L1 length |n|+|e| (not the square sum) with 1.5 x the old radius R + (R>>1)
  * re-acquire: L1 <= 35 for the three steps of the last four fixes; velocity = ((newest-oldest)<<4)*43>>7 (about /3) 
  * the check 'four fixes recorded' is dropped (nrej >= 8 implies it)
State (21 words): 0 xl, 1 xo (Q4 metres-units), 2 vl, 3 vo, 4 nrej, 5 n (fixes seen, capped 255), 6..9 counts of class 0..3 in the last 32, 10 H0, 11 H1 (history, 2 bits a class, newest in H0 low bits), 12 nwin (<=32), 13..20 recent (l,o) x4 oldest first.
Honest scope: these choices are mine; results below are for the synthetic track, not for real receiver data."""
import math, random
E0 = (20, 25, 30, 35); E1 = (30, 36, 44, 55); E2 = (150, 170, 200, 250)
M32 = 0xFFFFFFFF
def s14(v): v &= 0x3FFF; return v - 0x4000 if v & 0x2000 else v
def bank(w):
    cnt = []
    for k in range(3):
        net = sum(w[4 * k:4 * k + 4]); acc = min(127, 10 * net); cnt.append(0 if acc < 25 else min(6, acc - 25) + 1)
    m = max(cnt); return 15 if m == 0 or cnt.count(m) > 1 else cnt.index(m)
class FE:   # copy of the RTL front end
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
def cn(x): return x + (x >> 3) - (x >> 7)
def ce(x): return (x >> 1) + (x >> 3) + (x >> 5) + (x >> 6)
def l1(a, b): return abs(a) + abs(b)
def new_state(): return [0] * 21
def step(S, n, e, c):
    """S: list of 21 ints (signed where meant), n/e signed 14-bit offsets, c class.  Returns (S', out_l, out_o, qual) ; qual = cnt0 | cnt1<<6 | cnt2<<12 | cnt3<<18"""
    S = list(S); c = c if c < 3 else 3
    first = S[5] == 0
    if first:
        S[0], S[1], S[2], S[3], S[4] = n << 4, e << 4, 0, 0, 0; cc = 0
    else:
        predl, predo = S[0] + S[2], S[1] + S[3]; nrej = S[4]
        rl, ro = (n << 4) - predl, (e << 4) - predo
        rn, re_ = cn(rl >> 4), ce(ro >> 4)
        rec = S[13:21]; rec = rec[2:] + [n, e]; S[13:21] = rec
        ok = nrej >= 8
        if ok:
            for j in range(1, 4):
                if l1(cn(rec[2 * j] - rec[2 * j - 2]), ce(rec[2 * j + 1] - rec[2 * j - 1])) > 35: ok = False
        if ok:
            S[0], S[1] = n << 4, e << 4
            S[2] = (((rec[6] - rec[0]) << 4) * 43) >> 7; S[3] = (((rec[7] - rec[1]) << 4) * 43) >> 7; S[4] = 0
        else:
            sh = 0
            if c == 0: sh = 1
            elif c == 1:
                R = 15 + 8 * nrej
                if l1(rn, re_) <= R + (R >> 1): sh = 2
            if sh:
                S[0], S[1] = predl + (rl >> sh), predo + (ro >> sh); S[2] += rl >> (sh + 2); S[3] += ro >> (sh + 2); S[4] = 0
            else: S[0], S[1] = predl, predo; S[4] = nrej + 1
        cc = c
    # history
    if S[12] == 32:
        old = (S[11] >> 30) & 3; S[6 + old] -= 1
    else: S[12] += 1
    S[11] = ((S[11] << 2) | (S[10] >> 30)) & M32; S[10] = ((S[10] << 2) | cc) & M32; S[6 + cc] += 1
    if S[5] < 255: S[5] += 1
    return S, S[0], S[1], S[6] | (S[7] << 6) | (S[8] << 12) | (S[9] << 18)
def make_track(N, rnd):
    x = y = 0.0; hd = rnd.uniform(0, 6.28); sp = 11.0; out = []
    for _ in range(N):
        hd += rnd.gauss(0, 0.05); sp = min(14.0, max(8.0, sp + rnd.gauss(0, 0.3)))
        x += sp * math.sin(hd); y += sp * math.cos(hd); out.append((x, y))
    return out
def corrupt_bit(n, e, rnd):
    b = rnd.randrange(28); w = ((n & 0x3FFF) << 14) | (e & 0x3FFF); w ^= 1 << b; return s14(w >> 14), s14(w)
def run(N=900, seed=2203, p=0.0, burst=0, step_fn=step):
    rnd = random.Random(seed); tr = make_track(N, rnd)
    fixes = [(int(round((y + rnd.gauss(0, 2)) / 1.113)), int(round((x + rnd.gauss(0, 2)) / 0.670))) for x, y in tr]
    r2 = random.Random(77); bad = set()
    if burst:
        for s0 in (100, 300, 450): bad |= set(range(s0, s0 + burst))
    else: bad = {i for i in range(1, N) if r2.random() < p}
    mx = max(max(abs(a), abs(b)) for a, b in fixes)
    fixes = [corrupt_bit(a, b, r2) if i in bad else (a, b) for i, (a, b) in enumerate(fixes)]
    fe = FE(); S = new_state(); errs = []; outs = []; classes = []; q = None
    for i, (a, b) in enumerate(fixes):
        c = fe.fix(a, b); classes.append(c); S, ol, oo, q = step_fn(S, a, b, c)
        om = (oo / 16.0 * 0.670, ol / 16.0 * 1.113); outs.append(om); errs.append(math.hypot(om[0] - tr[i][0], om[1] - tr[i][1]))
    jmp = max(math.hypot(outs[i][0] - outs[i - 1][0], outs[i][1] - outs[i - 1][1]) for i in range(1, N))
    return math.sqrt(sum(e * e for e in errs) / N), max(errs), jmp, classes, mx
if __name__ == '__main__':
    print('v8 (shift-add, L1 gates) on the same track as v7 (offsets from the first fix; max offset shown must stay < 8191 units)')
    print('%-22s %8s %8s %8s  %s' % ('level', 'rms m', 'worst m', 'jump m', 'classes 0/1/2/other   max offset'))
    for name, p, burst in [('clean', 0.0, 0), ('2 % bad', 0.02, 0), ('5 %', 0.05, 0), ('10 %', 0.10, 0), ('20 %', 0.20, 0), ('3 outages of 10 s', 0, 10), ('3 outages of 30 s', 0, 30), ('3 outages of 60 s', 0, 60), ('3 outages of 120 s', 0, 120)]:
        r, m, j, cl, mx = run(p=p, burst=burst)
        print('%-22s %8.1f %8.1f %8.1f  %d/%d/%d/%d   %d' % (name, r, m, j, cl.count(0), cl.count(1), cl.count(2), sum(1 for c in cl if c > 2), mx))
