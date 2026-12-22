#!/usr/bin/env python3
"""gps_vectors_v2.py (ledger #2215): vectors for tb_wf_hexn_gps_v3.v. Writes /tmp/gps_vec3.txt, lines `F hex32 nibble`: fix words WITH the type nibble = time code (gaps of 128 s, 12 s, 48 s, 3 s, 6 s and a gap at the very start, in a synthetic track that really moves during the gap), bit flips 2 % / 10 % / 20 %, two outages; the expected data-frame nibble {gap, 0, class[1:0]} comes from gps_chain_model_v9.FE9 (an integer copy of what the RTL should do). usage: python3 gps_vectors_v2.py [N]"""
import sys, math, random
import gps_chain_model_v8 as G, gps_chain_model_v9 as G9
N = int(sys.argv[1]) if len(sys.argv) > 1 else 400
TYPE = {1: 0, 2: 2, 3: 3, 4: 4, 6: 5, 8: 6, 12: 7, 16: 8, 24: 9, 32: 10, 48: 11, 64: 12, 96: 13, 128: 14}
GAPS = {60: 128, 120: 12, 180: 48, 230: 3, 260: 6, 300: 32, 301: 1, 340: 64}
rnd = random.Random(2215); x = y = 0.0; hd = 1.0; sp = 11.0; fe = G9.FE9(); out = []; hist = {}
for i in range(N):
    dt = GAPS.get(i, 1)
    for _ in range(dt):
        hd += rnd.gauss(0, 0.05); sp = min(14.0, max(8.0, sp + rnd.gauss(0, 0.3))); x += sp * math.sin(hd); y += sp * math.cos(hd)
    n = int(round(y / 1.113 + rnd.gauss(0, 2) / 1.113)); e = int(round(x / 0.670 + rnd.gauss(0, 2) / 0.670))
    n = max(-8000, min(8000, n)); e = max(-8000, min(8000, e))
    rate = 0.02 if i < 130 else 0.10 if i < 260 else 0.20
    bad = (150 <= i < 165) or (320 <= i < 335) or (rnd.random() < rate and i > 0)
    if bad:
        w = ((n & 0x3FFF) << 14) | (e & 0x3FFF); w ^= 1 << rnd.randrange(28); n, e = G.s14(w >> 14), G.s14(w)
    code = G9.code_for(dt); c, gap = fe.fix(n, e, code); nib = (8 if gap else 0) | (c if c in (0, 1, 2) else 3)
    w = (TYPE[code] << 28) | ((n & 0x3FFF) << 14) | (e & 0x3FFF); out.append('F %08x %d' % (w, nib)); hist[nib] = hist.get(nib, 0) + 1
open('/tmp/gps_vec3.txt', 'w').write('\n'.join(out) + '\n'); print('%d vectors, expected nibbles: %s' % (N, dict(sorted(hist.items()))))
