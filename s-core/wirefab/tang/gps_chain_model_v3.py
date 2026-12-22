#!/usr/bin/env python3
"""gps_chain_model_v3.py (ledger #2205): gps_chain_model_v2.py (left as is, #2204) with a BIGGER S-CORE ROLE and the REJECTION-TYPE RATES. Every fix now goes to the S-Core together with its detector class; the S-Core runs an alpha-beta filter (position and velocity): plausible fixes update it with gain 0.5 / 0.15 (this also smooths the receiver noise), suspect fixes are gated (innovation within 15 m + 8 m per fix since the last accepted one) and update with half gain, garbage and NONE fixes only predict. The S-Core also keeps the class counts of the last 32 fixes and sends them out WITH every corrected fix (quality word: plausible / suspect / garbage / none counts). Reported at the end: detection rate of harmful bad fixes, false alarms, and how well the reported window rate follows the true bad-fix rate. Was gps_chain_model_v2.py (ledger #2204): gps_chain_model_v1.py (left as is, #2203) with TUNED wire edges (searched over a small grid on 4 seeds, see main) and LONGER OUTAGES (10, 30, 60, 120 bad fixes in a row). Was gps_chain_model_v1.py (ledger #2203): Python-only MODEL of the GPS cleaning chain Alan asked for (22 Dec). Nothing here runs on the card; it shows what each stage would catch before any grid or S-Core change.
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
def chain3(raw, hw=32):
    """returns the corrected positions, the quality words (counts of the last hw classes) and the class of every fix"""
    x = None; recent = []; v = (0.0, 0.0); nrej = 0; out = []; cls = []; qual = []; win = []; A, B = 0.5, 0.15
    for w in raw:
        p = dec(w)
        if x is None: x = p; out.append(x); cls.append(0); win.append(0); qual.append(tuple(win.count(k) for k in range(4))); continue
        steps = nrej + 1; pred = (x[0] + v[0], x[1] + v[1])
        c = bank_class(wires(math.hypot(p[0] - x[0], p[1] - x[1]) / steps))
        recent.append(p); recent[:] = recent[-4:]
        if REACQ and nrej >= 8 and len(recent) == 4 and all(math.hypot(recent[j][0] - recent[j - 1][0], recent[j][1] - recent[j - 1][1]) <= 25 for j in range(1, 4)):
            x = p; v = ((recent[3][0] - recent[0][0]) / 3, (recent[3][1] - recent[0][1]) / 3); nrej = 0; out.append(x); cls.append(c); win.append(c); win[:] = win[-hw:]; qual.append(tuple(win.count(k) for k in range(4))); nre[0] += 1; continue
        r = (p[0] - pred[0], p[1] - pred[1]); take = 0
        if c == 0: take = 1.0
        elif c == 1 and math.hypot(*r) <= 15 + 8 * nrej: take = 0.5
        if take:
            a, b = A * take, B * take
            x = (pred[0] + a * r[0], pred[1] + a * r[1]); v = (v[0] + b * r[0], v[1] + b * r[1]); nrej = 0
        else: x = pred; nrej += 1
        out.append(x); cls.append(c); win.append(c)
        if len(win) > hw: win.pop(0)
        qual.append(tuple(win.count(k) for k in range(4)))
    return out, qual, cls
def run(raw, tr, hw=32, bad=None):
    N = len(tr); out, qual, cls = chain3(raw, hw)
    err = [math.hypot(out[i][0] - tr[i][0], out[i][1] - tr[i][1]) for i in range(N)]
    jump = max(math.hypot(out[i][0] - out[i - 1][0], out[i][1] - out[i - 1][1]) for i in range(1, N))
    return math.sqrt(sum(e * e for e in err) / N), max(err), jump, qual, cls
def main():
    N = 900; rnd = random.Random(2203); tr = track(N, rnd); clean = [enc(p, rnd) for p in tr]
    import sys
    REACQ_ = '--noreacq' not in sys.argv
    global REACQ
    REACQ = REACQ_; print('re-acquire after 8 refusals and 4 mutually consistent fixes:', REACQ)
    print('%-26s %8s %8s %8s | %6s %6s | %9s %9s | %s' % ('level', 'out rms', 'out max', 'max jump', 'harmful', 'caught', 'false al.', 'true bad %', 'class counts (plaus/susp/garb/none), last-32 window mean of (susp+garb+none) in %'))
    for name, p, burst in [('clean', 0.0, 0), ('2 % bad fixes', 0.02, 0), ('5 %', 0.05, 0), ('10 %', 0.10, 0), ('20 %', 0.20, 0), ('3 outages of 10 s', 0, 10), ('3 outages of 30 s', 0, 30), ('3 outages of 60 s', 0, 60), ('3 outages of 120 s', 0, 120)]:
        r2 = random.Random(77); raw = list(clean); bad = set()
        if burst:
            for s0 in (100, 300, 450): bad |= set(range(s0, s0 + burst))
        else: bad = {i for i in range(1, N) if r2.random() < p}
        for i in bad: raw[i] = corrupt(raw[i], r2)
        rms, mx, jump, qual, cls = run(raw, tr)
        harm = [i for i in bad if math.hypot(dec(raw[i])[0] - tr[i][0], dec(raw[i])[1] - tr[i][1]) > 10]
        caught = sum(1 for i in harm if cls[i] != 0); good = [i for i in range(1, N) if i not in bad]; fa = sum(1 for i in good if cls[i] != 0)
        cnt = [cls.count(k) for k in range(4)]
        est = sum(100.0 * (q[1] + q[2] + q[3]) / 32 for q in qual[32:]) / max(1, N - 32); tb = 100.0 * len(bad) / N
        print('%-26s %8.1f %8.1f %8.1f | %6d %6d | %9d %9.1f | %s   est %.1f %%  reacq %d' % (name, rms, mx, jump, len(harm), caught, fa, tb, '/'.join(map(str, cnt)), est, nre[0])); nre[0] = 0
if __name__ == "__main__": main()
