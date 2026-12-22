#!/usr/bin/env python3
"""gps_chain_model_v9.py (ledger #2213): model v8 with TIME CODES and a PROBATION after a gap (Alan's design, 22 Dec).
 * The host reads the time stamp of every fix and puts the seconds since the previous fix into the type nibble of the fix word as a code: 0 = 1 s, 2.. = 2,3,4,6,8,12,16,24,32,48,64,96,128 s (the largest code not above the real gap; 1 is the setup type and is not used).
 * Front end: 'steps' = seconds since the reference fix (not fixes; cap 127). A gap = a code of 6 s or more. A gap fix does not become the reference as trusted: the front end enters PROBATION (count 3): in probation it outputs class UNVERIFIED (3) for every fix until three fixes IN A ROW are plausible against the previous fix (class 0 with the reference = the previous fix, steps = its seconds); a fix that is not plausible restarts the count of 3 and becomes the new candidate reference.
 * Filter job: the data frame class nibble is {gap flag [3], class [2:0]}; on a gap flag the job sets nrej to at least 8, so its existing re-acquire (last 4 raw fixes within 35 m L1 step to step) takes over and holds/dead-reckons until then.
Everything else as gps_chain_model_v8 (filter step reused unchanged except the gap flag)."""
import gps_chain_model_v8 as G
CODES = (1, 2, 3, 4, 6, 8, 12, 16, 24, 32, 48, 64, 96, 128)
def code_for(gap_s):
    c = 1
    for v in CODES:
        if v <= gap_s: c = v
    return c
class FE9:
    def __init__(s): s.have = False; s.ref = (0, 0); s.rs = 0; s.prob = 0
    def fix(s, n, e, dt):
        gap = dt >= 6
        if not s.have: s.have = True; s.ref = (n, e); s.rs = 0; s.prob = 0; return 0, False
        rn, re_ = s.ref; steps = min(127, s.rs + dt)
        dn, de = n - rn, e - re_
        cl = lambda v: max(-32767, min(32767, v)); nm = cl((dn * 1139) >> 10); em = cl((de * 686) >> 10); d2 = nm * nm + em * em
        sq = lambda t: (t * steps) ** 2; le150 = d2 <= sq(150)
        w = [d2 <= sq(t) for t in G.E0] + [d2 >= sq(t) and le150 for t in G.E1] + [d2 > sq(t) for t in G.E2]
        c = G.bank(w)
        if gap:
            s.prob = 3; s.ref = (n, e); s.rs = 0; return 3, True
        if s.prob > 0:
            if c == 0: s.prob -= 1; s.ref = (n, e); s.rs = 0; return (0 if s.prob == 0 else 3), False
            s.prob = 3; s.ref = (n, e); s.rs = 0; return 3, False
        if c == 0: s.ref = (n, e); s.rs = 0
        else: s.rs = min(127, s.rs + dt)
        return c, False
def step9(S, n, e, c, gap):
    S = list(S)
    if gap and S[5] != 0 and S[4] < 8: S[4] = 8
    return G.step(S, n, e, c)
def run_fixes(raw, dts):
    fe = FE9(); S = G.new_state(); outs = []; cls = []
    for (a, b), dt in zip(raw, dts):
        c, gap = fe.fix(a, b, dt); S, ol, oo, q = step9(S, a, b, c, gap); outs.append((ol / 16.0, oo / 16.0)); cls.append(c)
    return outs, cls
