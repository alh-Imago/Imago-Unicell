#!/usr/bin/env python3
"""wfdet_teach_v2.py (ledger #2173): wfdet_teach_v1.py (left as is) made general for the RUN-TIME bank of wf_det_adapter_v2: it teaches a bank by counting from ANY three patterns (bank A = the toy bank of the build, wires 0-3, 4-7, 8-11; bank B = even wires 0,2,4,6 / odd wires 1,3,5,7 / wires 8-11), and turns a bank into the setup frames of the adapter (type 1 frames: bits 31:28 = 1, 27:26 = detector, 25:24 = field 0 WP / 1 WN / 2 THR, low bits = value). Window frames are type 0 (bits 31:28 = 0, bits 27:12 free).
Usage: python3 wfdet_teach_v2.py [--vectors2]   (prints the banks and their frames; --vectors2 writes /tmp/det_vectors2.txt for tb_wf_det_adapter_v2.v: lines `C hex32` = a setup frame, `W hex32 class conf` = a window frame and the model's answer)."""
import random, sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import wfdet_teach_v1 as T1
NB, K = T1.NB, T1.K
PAT_A = T1.PAT
PAT_B = [0b000001010101, 0b000010101010, 0b111100000000]
def sample(pat, c, p, rnd):
    w = pat[c]
    for j in range(NB):
        if rnd.random() < p: w ^= 1 << j
    return w
def teach(pat, rnd, n=300, p=0.08):
    """as wfdet_teach_v1.teach, for any patterns"""
    old = T1.PAT[:]; T1.PAT[:] = pat
    try: return T1.teach(rnd, n, p)
    finally: T1.PAT[:] = old
def thr9(t): return t & 0x1FF
def frames(wp, wn, thr):
    """setup frames of a bank: 3 fields x K detectors"""
    out = []
    for k in range(K):
        out.append((1 << 28) | (k << 26) | (0 << 24) | sum(wp[k][j] << j for j in range(NB)))
        out.append((1 << 28) | (k << 26) | (1 << 24) | sum(wn[k][j] << j for j in range(NB)))
        out.append((1 << 28) | (k << 26) | (2 << 24) | thr9(thr[k]))
    return out
def window_word(w, rnd): return (rnd.getrandbits(16) << 12) | w          # type 0, bits 27:12 random
def bank(pat, seed): return teach(pat, random.Random(seed))
if __name__ == '__main__':
    A = bank(PAT_A, 2170); B = bank(PAT_B, 2173)
    for nm, (wp, wn, thr) in (('A', A), ('B', B)):
        print('bank %s: +1 %s  -1 %s  thr %s' % (nm, [[j for j in range(NB) if wp[c][j]] for c in range(K)], [[j for j in range(NB) if wn[c][j]] for c in range(K)], thr))
        print('  frames:', ' '.join('%08x' % f for f in frames(wp, wn, thr)))
    rnd = random.Random(5)
    for nm, pat, (wp, wn, thr) in (('A', PAT_A, A), ('B', PAT_B, B)):
        for p in (0.0, 0.10, 0.20):
            r = sum(T1.classify(sample(pat, c, p, rnd), wp, wn, thr)[0] == c for c in range(K) for _ in range(1000))
            print('bank %s own patterns, noise %.2f: %.1f%% right' % (nm, p, r / 30))
    cross = sum(T1.classify(sample(PAT_B, c, 0.0, rnd), *A)[0] == c for c in range(K) for _ in range(300))
    print('bank A on bank B patterns (clean): %.1f%% right' % (cross / 9))
    if '--vectors2' in sys.argv:
        rv = random.Random(11); lines = []
        for nm, pat, (wp, wn, thr) in (('B', PAT_B, B), ('A', PAT_A, A)):
            lines += ['C %08x' % f for f in frames(wp, wn, thr)]
            for i in range(12):
                c = i % K; w = sample(pat, c, (0.0, 0.1)[(i // K) % 2], rv) if i < 9 else rv.getrandbits(NB)
                cl, cf = T1.classify(w, wp, wn, thr); lines.append('W %08x %d %d' % (window_word(w, rv), cl, cf))
        lines.append('W %08x %d %d' % (0x20000000 | 0x00f, T1.K, 0))      # type 2 frame: NONE conf 0
        lines.append('C %08x' % ((1 << 28) | (3 << 26)))                   # bad k (ignored, counted)
        open('/tmp/det_vectors2.txt', 'w').write('\n'.join(lines) + '\n'); print('wrote /tmp/det_vectors2.txt (%d lines)' % len(lines))
