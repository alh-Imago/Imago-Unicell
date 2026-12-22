#!/usr/bin/env python3
"""gps_chain_model_v2.py (ledger #2204): gps_chain_model_v1.py (left as is, #2203) with TUNED wire edges (searched over a small grid on 4 seeds, see main) and LONGER OUTAGES (10, 30, 60, 120 bad fixes in a row). Was gps_chain_model_v1.py (ledger #2203): Python-only MODEL of the GPS cleaning chain Alan asked for (22 Dec). Nothing here runs on the card; it shows what each stage would catch before any grid or S-Core change.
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
RESYNC = True; SMOOTH = False; ALPHA = 0.3
E0 = (14, 18, 22, 26); E1 = (26, 30, 36, 44); E2 = (150, 170, 200, 250)
def wires(v):
    g0 = [v <= t for t in E0]; g1 = [t <= v <= 150 for t in E1]; g2 = [v > t for t in E2]
    return g0 + g1 + g2
def bank_class(w):
    cnt = []
    for k in range(3):
        net = sum(w[4 * k:4 * k + 4]); acc = min(127, 10 * net); cnt.append(0 if acc < 25 else min(6, acc - 25) + 1)
    m = max(cnt); return 3 if m == 0 or cnt.count(m) > 1 else cnt.index(m)
def chain(raw, truth, use_det=True):
    acc = None; vel = (0.0, 0.0); out = []; nrej = 0; prev_raw = None; stat = {'plaus': 0, 'susp_ok': 0, 'susp_bad': 0, 'garb': 0, 'none': 0, 'resync': 0}
    for w in raw:
        p = dec(w)
        if acc is None: acc = p; out.append(p); prev_raw = p; continue
        pred = (acc[0] + vel[0], acc[1] + vel[1]); steps = nrej + 1
        v = math.hypot(p[0] - acc[0], p[1] - acc[1]) / steps
        c = bank_class(wires(v)) if use_det else 1
        take = False
        if c == 0: take = True; stat['plaus'] += 1
        elif c == 1:
            if math.hypot(p[0] - pred[0], p[1] - pred[1]) <= 25 + 10 * nrej: take = True; stat['susp_ok'] += 1
            else: stat['susp_bad'] += 1
        else: stat['garb' if c == 2 else 'none'] += 1
        if RESYNC and not take and nrej >= 5 and prev_raw is not None and math.hypot(p[0] - prev_raw[0], p[1] - prev_raw[1]) <= 30: take = True; stat['resync'] += 1
        if take:
            nv = ((p[0] - acc[0]) / steps, (p[1] - acc[1]) / steps); vel = nv if not SMOOTH else (vel[0] + ALPHA * (nv[0] - vel[0]), vel[1] + ALPHA * (nv[1] - vel[1])); acc = p; nrej = 0
        else: acc = pred; nrej += 1
        out.append(acc); prev_raw = p
    return out, stat
def scenario(raw_clean, tr, kind, p, burst, seed):
    N = len(tr); r2 = random.Random(seed); raw = list(raw_clean); bad = set()
    if burst:
        for s0 in (100, 300, 450): bad |= set(range(s0, s0 + burst))
    else: bad = {i for i in range(1, N) if r2.random() < p}
    for i in bad: raw[i] = corrupt(raw[i], r2)
    return raw
def evaluate(raw, tr):
    N = len(tr); out, st = chain(raw, tr)
    err = [math.hypot(out[i][0] - tr[i][0], out[i][1] - tr[i][1]) for i in range(N)]
    jump = max(math.hypot(out[i][0] - out[i - 1][0], out[i][1] - out[i - 1][1]) for i in range(1, N))
    return math.sqrt(sum(x * x for x in err) / N), max(err), jump, st
def main():
    global E0, E1, E2, RESYNC, SMOOTH
    import sys
    RESYNC = '--resync' in sys.argv; SMOOTH = '--nosmooth' not in sys.argv   # default: no re-sync rule, velocity smoothed (alpha 0.3)
    print('re-sync rule:', RESYNC, ' velocity smoothing:', SMOOTH)
    N = 900; levels = [(0.0, 0), (0.02, 0), (0.05, 0), (0.10, 0), (0.20, 0)]
    def score(seeds=(1, 2, 3, 4)):
        tot = 0.0
        for sd in seeds:
            rnd = random.Random(sd); tr = track(N, rnd); clean = [enc(p, rnd) for p in tr]
            for p, b in levels: tot += evaluate(scenario(clean, tr, 0, p, b, 77 + sd), tr)[0]
        return tot
    base = score(); best = (base, E0, E1, E2)
    import itertools
    for e0 in ((14, 18, 22, 26), (16, 20, 24, 28), (18, 22, 26, 30), (20, 25, 30, 35)):
        for e1 in ((26, 30, 36, 44), (30, 36, 44, 55), (35, 45, 60, 80)):
            for e2 in ((150, 170, 200, 250), (100, 130, 160, 200)):
                E0, E1, E2 = e0, e1, e2; sc = score()
                if sc < best[0]: best = (sc, e0, e1, e2)
    E0, E1, E2 = best[1], best[2], best[3]
    print('edges: v1 %s %s %s (score %.1f) -> tuned %s %s %s (score %.1f)' % ((14, 18, 22, 26), (26, 30, 36, 44), (150, 170, 200, 250), base, E0, E1, E2, best[0]))
    rnd = random.Random(2203); tr = track(N, rnd); clean = [enc(p, rnd) for p in tr]
    print('%-30s %9s %9s | %9s %9s %9s | %s' % ('corruption level', 'raw rms m', 'raw max m', 'out rms m', 'out max m', 'max jump', 'plaus / S-Core ok / S-Core refused / garbage / none / resync'))
    for name, p, burst in [('clean', 0.0, 0), ('2 % bad fixes', 0.02, 0), ('5 %', 0.05, 0), ('10 %', 0.10, 0), ('20 %', 0.20, 0), ('3 outages of 10 s', 0, 10), ('3 outages of 30 s', 0, 30), ('3 outages of 60 s', 0, 60), ('3 outages of 120 s', 0, 120)]:
        raw = scenario(clean, tr, 0, p, burst, 77)
        er = [math.hypot(dec(raw[i])[0] - tr[i][0], dec(raw[i])[1] - tr[i][1]) for i in range(N)]
        rms, mx, jump, st = evaluate(raw, tr)
        print('%-30s %9.0f %9.0f | %9.1f %9.1f %9.1f | %d / %d / %d / %d / %d / %d' % (name, math.sqrt(sum(x * x for x in er) / N), max(er), rms, mx, jump, st['plaus'], st['susp_ok'], st['susp_bad'], st['garb'], st['none'], st['resync']))
main()
