#!/usr/bin/env python3
"""gps_real_v1.py (ledger #2212): the GPS chain model v8 (front end copy + S-Core filter step) on REAL recorded fixes: github ChrisvdHoorn/NMEA_message_GPS_data (MIT licence; smartphone GPS on a bicycle, Netherlands, 26-27 June 2021, 1 fix per second, unfiltered).  Needs the three zips unpacked under /tmp/nmea (see ledger).
Fixes = the GPGGA latitude/longitude in units of 1e-5 degree, as offsets from the first fix of the run (north, east); the model's gates assume 1.113 m north and 0.670 m east per unit (true east here 0.686 m: 2.4 % off, not corrected).
Test: the recorded fixes are taken as the truth (they ARE what the phone said; no better reference exists here), then bit flips in the 28 payload bits are added at 0, 2, 5, 10, 20 % and the chain's answer is compared with the original recorded fix and the jump between consecutive answers is checked.
usage: python3 gps_real_v1.py [run-folder-name] [max fixes]"""
import sys, os, glob, math, random
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import gps_chain_model_v8 as GM
def load(folder):
    f = glob.glob('/tmp/nmea/%s/*/NMEA_GPGGA.txt' % folder)[0]; out = []; tl = []
    for ln in open(f):
        p = ln.split(',')
        if len(p) < 7 or p[6] not in ('1', '2') or not p[2] or not p[4]: continue
        la = p[2]; lo = p[4]; lat = int(la[:2]) + float(la[2:]) / 60; lon = int(lo[:3]) + float(lo[3:]) / 60
        if p[3] == 'S': lat = -lat
        if p[5] == 'W': lon = -lon
        t = p[1]; ts = int(t[:2]) * 3600 + int(t[2:4]) * 60 + int(t[4:6]); out.append((round(lat * 1e5), round(lon * 1e5))); tl.append(ts)
    return out, tl
def chain(raw):
    fe = GM.FE(); S = GM.new_state(); outs = []; cls = []
    for a, b in raw:
        c = fe.fix(a, b); S, ol, oo, q = GM.step(S, a, b, c); outs.append((ol / 16.0, oo / 16.0)); cls.append(c)
    return outs, cls
def m(n, e): return (n * 1.113, e * 0.686)
def main():
    folder = sys.argv[1] if len(sys.argv) > 1 else 'processed_2021_26_06_10_58'; mx = int(sys.argv[2]) if len(sys.argv) > 2 else 10 ** 9
    pts, ts = load(folder); pts = pts[:mx]; ts = ts[:mx]; n0 = pts[0]; fx = [(a - n0[0], b - n0[1]) for a, b in pts]; N = len(fx)
    gaps = sum(1 for i in range(1, N) if ts[i] - ts[i - 1] != 1)
    ext = (max(abs(a) for a, b in fx), max(abs(b) for a, b in fx))
    stp = [math.hypot(*m(fx[i][0] - fx[i - 1][0], fx[i][1] - fx[i - 1][1])) for i in range(1, N)]
    print('%s: %d fixes, %d time gaps (not 1 s), offsets up to %d north / %d east units (14-bit limit 8191), step median %.1f m max %.1f m' % (folder, N, gaps, ext[0], ext[1], sorted(stp)[len(stp) // 2], max(stp)))
    print('%-12s %9s %9s %9s %9s  %s' % ('bad fixes', 'raw rms', 'raw worst', 'out rms', 'out worst', 'max jump out / raw   classes 0/1/2/none'))
    for p in (0.0, 0.02, 0.05, 0.10, 0.20):
        rnd = random.Random(99); raw = []
        for i, (a, b) in enumerate(fx):
            if i > 0 and rnd.random() < p:
                bit = rnd.randrange(28); w = ((a & 0x3FFF) << 14) | (b & 0x3FFF)
                # flip a bit of the 14-bit offset words as the hardware would see them; keep sign by extending
                w ^= 1 << bit; a2, b2 = GM.s14(w >> 14), GM.s14(w)
                raw.append((a2, b2))
            else: raw.append((a, b))
        outs, cls = chain(raw)
        er = [math.hypot(*m(raw[i][0] - fx[i][0], raw[i][1] - fx[i][1])) for i in range(N)]; eo = [math.hypot(*m(outs[i][0] - fx[i][0], outs[i][1] - fx[i][1])) for i in range(N)]
        jo = max(math.hypot(*m(outs[i][0] - outs[i - 1][0], outs[i][1] - outs[i - 1][1])) for i in range(1, N)); jr = max(math.hypot(*m(raw[i][0] - raw[i - 1][0], raw[i][1] - raw[i - 1][1])) for i in range(1, N))
        print('%-12s %9.1f %9.1f %9.1f %9.1f  %.1f / %.1f      %d/%d/%d/%d' % ('%d %%' % int(100 * p), math.sqrt(sum(e * e for e in er) / N), max(er), math.sqrt(sum(e * e for e in eo) / N), max(eo), jo, jr, cls.count(0), cls.count(1), cls.count(2), sum(1 for c in cls if c > 2)))
if __name__ == '__main__': main()
