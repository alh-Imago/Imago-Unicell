#!/usr/bin/env python3
"""gps_chain_model_v7.py (ledger #2208): gps_chain_model_v6.py (left as is) with the speed wires made by a front end that tracks its OWN reference: the last fix it classed PLAUSIBLE and the number of fixes since (no filter state needed, so it can sit in the detector adapter in hardware). Was gps_chain_model_v6.py (ledger #2208): gps_chain_model_v5.py (left as is, #2207) with the speed wires made from the PREVIOUS RAW fix (what the host knows without running the filter) instead of the filter position. A bad fix therefore also makes the next, good fix look like a jump. Was gps_chain_model_v5.py (ledger #2207): gps_chain_model_v4.py (left as is, #2206) with distances in METRES (clamped to +-2^15 m) so every square and every sum of two squares fits an unsigned 32-bit word (the S-Core is RV32I, 32-bit). Was gps_chain_model_v4.py (ledger #2206): gps_chain_model_v3.py (left as is, #2205) in INTEGER ARITHMETIC ONLY, the form the S-Core would run: positions in 1e-5 degree units with 4 fraction bits (Q4), distances in decimetres, squared distances compared with squared limits (no square root, no division), gains as shifts (full gain: position 1/2, velocity 1/8; half gain: 1/4 and 1/16), only add, subtract, multiply by constants, shift and compare. The speed wires use the same edges as v3. Output compared with the floating-point model v3 on the same data. Was gps_chain_model_v3.py (ledger #2205): gps_chain_model_v2.py (left as is, #2204) with a BIGGER S-CORE ROLE and the REJECTION-TYPE RATES. Every fix now goes to the S-Core together with its detector class; the S-Core runs an alpha-beta filter (position and velocity): plausible fixes update it with gain 0.5 / 0.15 (this also smooths the receiver noise), suspect fixes are gated (innovation within 15 m + 8 m per fix since the last accepted one) and update with half gain, garbage and NONE fixes only predict. The S-Core also keeps the class counts of the last 32 fixes and sends them out WITH every corrected fix (quality word: plausible / suspect / garbage / none counts). Reported at the end: detection rate of harmful bad fixes, false alarms, and how well the reported window rate follows the true bad-fix rate. Was gps_chain_model_v2.py (ledger #2204): gps_chain_model_v1.py (left as is, #2203) with TUNED wire edges (searched over a small grid on 4 seeds, see main) and LONGER OUTAGES (10, 30, 60, 120 bad fixes in a row). Was gps_chain_model_v1.py (ledger #2203): Python-only MODEL of the GPS cleaning chain Alan asked for (22 Dec). Nothing here runs on the card; it shows what each stage would catch before any grid or S-Core change.
Chain: clean synthetic track (1 fix per second, random smooth path from 52.95 N, 1.15 W, 8 to 14 m/s) -> corrupted in steps (bit flips in the 24-bit lat and lon words, units of 1e-5 degree) -> DETECTOR: the implied speed from the last ACCEPTED fix is coded into 12 wires (3 groups of 4, like the Hex-N build: wires 4k..4k+3 are one class) and the counted-bank arithmetic of the Hex-N layer (acc = 10 x ones, reach at >= 25, burst = min(6, acc-25)+1, class = unique longest burst, tie or none = NONE) gives PLAUSIBLE / SUSPECT / GARBAGE / NONE -> routing: PLAUSIBLE goes straight to the output, SUSPECT goes to the S-CORE check (is the fix within a tolerance of dead reckoning: last accepted fix + last velocity), GARBAGE and NONE are replaced by dead reckoning. After 5 replacements in a row the next fix that is plausible against the previous RAW fix is accepted (re-sync).
Wire coding (implied speed v in m/s): group 0 (plausible) wires: v <= 14, 18, 22, 26; group 1 (suspect): 26 <= v <= 150 with the lower edge at 26, 30, 36, 44; group 2 (garbage): v > 150, 170, 200, 250. Tolerance of the S-Core check: 25 m from dead reckoning. Honest scope: these numbers are my choices, not tuned; the track is synthetic; real GPS noise (a few metres) is added to every clean fix (sigma 2 m)."""
import math, random, sys
LAT0, LON0 = 52.95, -1.15; U = 1e-5; MLAT = 111320.0 * U; MLON = 111320.0 * math.cos(math.radians(LAT0)) * U   # metres per unit
def track(n, rnd):
    x = y = 0.0; hd = rnd.uniform(0, 6.28); sp = 11.0; out = []
    for _ in range(n):
        hd += rnd.gauss(0, 0.05); sp = min(14.0, max(8.0, sp + rnd.gauss(0, 0.3)))
        x += sp * math.sin(hd); y += sp * math.cos(hd); out.append((x, y))
    return out
def enc(xy, rnd):   # metres east/north -> (lat_u, lon_u) words, with 2 m receiver noise
    return (int(round((xy[1] + rnd.gauss(0, 2)) / MLAT)) + (1 << 22), int(round((xy[0] + rnd.gauss(0, 2)) / MLON)) + (1 << 22))
def dec(w): return ((w[1] - (1 << 22)) * MLON, (w[0] - (1 << 22)) * MLAT)
def corrupt(w, rnd): 
    la, lo = w; b = rnd.randrange(48)
    return (la ^ (1 << b), lo) if b < 24 else (la, lo ^ (1 << (b - 24)))
RESYNC = False; SMOOTH = True; ALPHA = 0.3
E0 = (20, 25, 30, 35); E1 = (30, 36, 44, 55); E2 = (150, 170, 200, 250)
def wires(v):
    g0 = [v <= t for t in E0]; g1 = [t <= v <= 150 for t in E1]; g2 = [v > t for t in E2]
    return g0 + g1 + g2
def bank_class(w):
    cnt = []
    for k in range(3):
        net = sum(w[4 * k:4 * k + 4]); acc = min(127, 10 * net); cnt.append(0 if acc < 25 else min(6, acc - 25) + 1)
    m = max(cnt); return 3 if m == 0 or cnt.count(m) > 1 else cnt.index(m)
REACQ = True; nre = [0]
HOSTRAW = True; REFMODE = True
LATM, LONM = 1113, 670   # decimetres per 100 units (v5: the same constants, the result is divided by 1000 to give metres): 1e-5 degree = 1.113 m north, 0.670 m east at 52.95 N (integer constants)
CL = 1 << 15      # differences are clamped to +-2^20 decimetres (105 km): a square then needs 41 bits, a sum of two 42 bits; beyond the clamp a fix is garbage for any steps up to 400
def clamp(v): return max(-CL, min(CL, v))
def dm(dlat, dlon): return clamp((dlat * LATM) // 1000), clamp((dlon * LONM) // 1000)          # unit differences -> decimetres (north, east); integer
def d2(a, b): return a * a + b * b
def wires_i(dist2, steps):
    def le(t): return dist2 <= (t * steps) ** 2     # v <= t m/s, compared squared in decimetres
    def gt(t): return dist2 > (t * steps) ** 2
    g0 = [le(t) for t in E0]; g1 = [(dist2 >= (t * steps) ** 2) and le(150) for t in E1]; g2 = [gt(t) for t in E2]
    return g0 + g1 + g2
def bank_class(w):
    cnt = []
    for k in range(3):
        net = sum(w[4 * k:4 * k + 4]); acc = min(127, 10 * net); cnt.append(0 if acc < 25 else min(6, acc - 25) + 1)
    m = max(cnt); return 3 if m == 0 or cnt.count(m) > 1 else cnt.index(m)
REACQ = True; nre = [0]
LATM, LONM = 1113, 670   # decimetres per 100 units (v5: the same constants, the result is divided by 1000 to give metres): 1e-5 degree = 1.113 m north, 0.670 m east at 52.95 N (integer constants)
CL = 1 << 15      # differences are clamped to +-2^20 decimetres (105 km): a square then needs 41 bits, a sum of two 42 bits; beyond the clamp a fix is garbage for any steps up to 400
def clamp(v): return max(-CL, min(CL, v))
def dm(dlat, dlon): return clamp((dlat * LATM) // 1000), clamp((dlon * LONM) // 1000)          # unit differences -> decimetres (north, east); integer
def d2(a, b): return a * a + b * b
def wires_i(dist2, steps):
    def le(t): return dist2 <= (t * steps) ** 2     # v <= t m/s, compared squared in decimetres
    def gt(t): return dist2 > (t * steps) ** 2
    g0 = [le(t) for t in E0]; g1 = [gt(t) - 0 == 1 and le(150) or False for t in E1]; g1 = [(not le(t)) or dist2 == (t * steps) ** 2 for t in E1]; g1 = [(dist2 >= (t * steps) ** 2) and le(150) for t in E1]; g2 = [gt(t) for t in E2]
    return g0 + g1 + g2
def chain4(raw, hw=32):
    xl = None; ref = (0, 0); rsteps = 0; recent = []; vl = vo = 0; nrej = 0; out = []; cls = []; qual = []; win = []; nre = 0
    for w in raw:
        pl, po = w[0] - (1 << 22), w[1] - (1 << 22)
        if xl is None: ref = (pl, po); xl, xo = pl << 4, po << 4; out.append((xl, xo)); cls.append(0); win.append(0); qual.append(tuple(win.count(k) for k in range(4))); continue
        steps = nrej + 1; predl, predo = xl + vl, xo + vo
        dn, de = dm(pl - ref[0], po - ref[1]); rsteps += 1
        c = bank_class(wires_i(d2(dn, de), min(rsteps, 127)))
        if c == 0: ref = (pl, po); rsteps = 0
        rl, ro = (pl << 4) - predl, (po << 4) - predo; rn, re_ = dm(rl >> 4, ro >> 4)          # innovation in decimetres
        recent.append((pl, po)); recent[:] = recent[-4:]
        if nrej >= 8 and len(recent) == 4 and all(d2(*dm(recent[j][0] - recent[j - 1][0], recent[j][1] - recent[j - 1][1])) <= 25 ** 2 for j in range(1, 4)):
            xl, xo = pl << 4, po << 4; vl = ((recent[3][0] - recent[0][0]) << 4) // 3; vo = ((recent[3][1] - recent[0][1]) << 4) // 3; nrej = 0; nre += 1
            out.append((xl, xo)); cls.append(c); win.append(c); win[:] = win[-hw:]; qual.append(tuple(win.count(k) for k in range(4))); continue
        sh = 0
        if c == 0: sh = 1
        elif c == 1 and d2(rn, re_) <= (15 + 8 * nrej) ** 2: sh = 2
        if sh:
            xl, xo = predl + (rl >> sh), predo + (ro >> sh); vl, vo = vl + (rl >> (sh + 2)), vo + (ro >> (sh + 2)); nrej = 0
        else: xl, xo = predl, predo; nrej += 1
        out.append((xl, xo)); cls.append(c); win.append(c)
        if len(win) > hw: win.pop(0)
        qual.append(tuple(win.count(k) for k in range(4)))
    return out, qual, cls, nre
def to_m(q): return (q[1] / 16.0 * MLON, q[0] / 16.0 * MLAT)     # only for the error report (not part of the S-Core arithmetic)
def main():
    import sys; N = 900; rnd = random.Random(2203); tr = track(N, rnd); clean = [enc(p, rnd) for p in tr]
    print('32-BIT METRES model (v5) against the floating-point model (v3), same data')
    print('%-24s | %8s %8s %8s | %8s %8s %8s | %s' % ('level', 'int rms', 'int max', 'int jump', 'flt rms', 'flt max', 'flt jump', 'classes int (plaus/susp/garb/none); same class on every fix as float?'))
    import gps_chain_model_v3 as F3
    mx2 = [0]
    _d2 = d2
    def d2m(a, b):
        r = _d2(a, b); mx2[0] = max(mx2[0], r); return r
    globals()['d2'] = d2m
    for name, p, burst in [('clean', 0.0, 0), ('2 % bad fixes', 0.02, 0), ('5 %', 0.05, 0), ('10 %', 0.10, 0), ('20 %', 0.20, 0), ('3 outages of 10 s', 0, 10), ('3 outages of 30 s', 0, 30), ('3 outages of 60 s', 0, 60), ('3 outages of 120 s', 0, 120)]:
        r2 = random.Random(77); raw = list(clean); bad = set()
        if burst:
            for s0 in (100, 300, 450): bad |= set(range(s0, s0 + burst))
        else: bad = {i for i in range(1, N) if r2.random() < p}
        for i in bad: raw[i] = corrupt(raw[i], r2)
        o, q, c, nre = chain4(raw); om = [to_m(x) for x in o]
        err = [math.hypot(om[i][0] - tr[i][0], om[i][1] - tr[i][1]) for i in range(N)]; jmp = max(math.hypot(om[i][0] - om[i - 1][0], om[i][1] - om[i - 1][1]) for i in range(1, N))
        fr, fm, fj, fq, fc = F3.run(raw, tr)
        same = sum(1 for i in range(N) if c[i] == fc[i])
        print('%-24s | %8.1f %8.1f %8.1f | %8.1f %8.1f %8.1f | %s; same class %d of %d; largest square-sum %d (32-bit limit 4294967295)' % (name, math.sqrt(sum(e * e for e in err) / N), max(err), jmp, fr, fm, fj, '/'.join(str(c.count(k)) for k in range(4)), same, N, mx2[0]))
main()
