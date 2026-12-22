#!/usr/bin/env python3
"""gps_real_v2.py (ledger #2213): gps_real_v1.py (left as is) with the TIME CODES and the probation of gps_chain_model_v9.py. Same data (/tmp/nmea), same bit-flip levels; adds the sequence of real gaps. usage: python3 gps_real_v2.py [run-folder-name]"""
import sys, math, random
import gps_real_v1 as R, gps_chain_model_v8 as G, gps_chain_model_v9 as G9
def main():
    folder = sys.argv[1] if len(sys.argv) > 1 else 'processed_2021_26_06_10_58'
    pts, ts = R.load(folder); n0 = pts[0]; fx = [(a - n0[0], b - n0[1]) for a, b in pts]; N = len(fx)
    dts = [1] + [G9.code_for(max(1, ts[i] - ts[i - 1])) for i in range(1, N)]
    print('%s: %d fixes, gaps >= 6 s at %s' % (folder, N, [(i, ts[i] - ts[i - 1]) for i in range(1, N) if ts[i] - ts[i - 1] >= 6]))
    print('%-10s | %-34s | %-34s' % ('bad fixes', 'v8 (no time): out rms / worst / jump', 'v9 (time codes + probation)'))
    for p in (0.0, 0.02, 0.05, 0.10, 0.20):
        rnd = random.Random(99); raw = []
        for i, (a, b) in enumerate(fx):
            if i > 0 and rnd.random() < p:
                w = ((a & 0x3FFF) << 14) | (b & 0x3FFF); w ^= 1 << rnd.randrange(28); raw.append((G.s14(w >> 14), G.s14(w)))
            else: raw.append((a, b))
        row = []
        for name in ('v8', 'v9'):
            outs, cls = R.chain(raw) if name == 'v8' else G9.run_fixes(raw, dts)
            eo = [math.hypot(*R.m(outs[i][0] - fx[i][0], outs[i][1] - fx[i][1])) for i in range(N)]
            jo = max(math.hypot(*R.m(outs[i][0] - outs[i - 1][0], outs[i][1] - outs[i - 1][1])) for i in range(1, N))
            row.append('%7.1f / %7.1f / %7.1f' % (math.sqrt(sum(e * e for e in eo) / N), max(eo), jo))
        print('%-10s | %-34s | %-34s' % ('%d %%' % int(100 * p), row[0], row[1]))
if __name__ == '__main__': main()
