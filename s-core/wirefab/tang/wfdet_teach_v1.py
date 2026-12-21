#!/usr/bin/env python3
"""wfdet_teach_v1.py (ledger #2170): teach the TOY detector bank (3 classes, 12 wires) by COUNTING (the Hex-N rule in miniature: a wire is +1 where it is mostly on in the class and mostly off elsewhere, -1 where it is mostly off in the class and mostly on elsewhere, else 0; the threshold is the midpoint between the mean total on the class's own samples and on the others), print the Verilog parameters for wf_det_adapter_v1, and test the model on noisy windows.
Usage: python3 wfdet_teach_v1.py [--vectors N]   (prints PARAMS: lines and a model accuracy table; --vectors writes /tmp/det_vectors.txt: `window_hex class conf` lines from the model for the Verilog bench)."""
import random, sys
NB, K = 12, 3
PAT = [0b000000001111, 0b000011110000, 0b111100000000]   # wires 0-3, 4-7, 8-11
def sample(c, p, rnd):
    w = PAT[c]
    for j in range(NB):
        if rnd.random() < p: w ^= 1 << j
    return w
def bits(w): return [(w >> j) & 1 for j in range(NB)]
def teach(rnd, n=300, p=0.08):
    S = [[sample(c, p, rnd) for _ in range(n)] for c in range(K)]
    wp = [[0]*NB for _ in range(K)]; wn = [[0]*NB for _ in range(K)]
    for c in range(K):
        for j in range(NB):
            own = sum(bits(w)[j] for w in S[c]) / n
            oth = sum(bits(w)[j] for cc in range(K) if cc != c for w in S[cc]) / (n * (K - 1))
            if own > 0.7 and oth < 0.5: wp[c][j] = 1
            elif own < 0.3 and oth > 0.3: wn[c][j] = 1
    thr = []
    for c in range(K):
        def net(w): return sum(bits(w)[j] & wp[c][j] for j in range(NB)) - sum(bits(w)[j] & wn[c][j] for j in range(NB))
        mo = sum(net(w) for w in S[c]) / n; mt = sum(net(w) for cc in range(K) if cc != c for w in S[cc]) / (n * (K - 1))
        thr.append(int(round((mo + mt) / 2)))
    return wp, wn, thr
def classify(w, wp, wn, thr):
    best, win = -10**9, 0
    for c in range(K):
        net = sum(bits(w)[j] & wp[c][j] for j in range(NB)) - sum(bits(w)[j] & wn[c][j] for j in range(NB))
        mg = net - thr[c]
        if mg > best: best, win = mg, c
    return (K, 0) if best < 0 else (win, min(best, 255))
def pack(rows): return sum(rows[c][j] << (c * NB + j) for c in range(K) for j in range(NB))
if __name__ == '__main__':
    rnd = random.Random(2170); wp, wn, thr = teach(rnd)
    print("PARAMS: .NB(%d), .K(%d), .WP(%d'h%x), .WN(%d'h%x), .THR({%s})" % (NB, K, K*NB, pack(wp), K*NB, pack(wn), ", ".join("9'sd%d" % t if t >= 0 else "-9'sd%d" % -t for t in reversed(thr))))
    print("weights +1:", [[j for j in range(NB) if wp[c][j]] for c in range(K)], " -1:", [[j for j in range(NB) if wn[c][j]] for c in range(K)], " thr:", thr)
    print("noise  right  wrong  NONE   (1000 windows per class; flipped-bit probability per wire)")
    for p in (0.0, 0.05, 0.10, 0.20, 0.30):
        r = w = n = 0
        for c in range(K):
            for _ in range(1000):
                cl, _cf = classify(sample(c, p, rnd), wp, wn, thr)
                if cl == c: r += 1
                elif cl == K: n += 1
                else: w += 1
        print("%.2f  %5.1f%% %5.1f%% %5.1f%%" % (p, r / 30, w / 30, n / 30))
    nn = sum(1 for _ in range(3000) if classify(rnd.getrandbits(NB), wp, wn, thr)[0] == K)
    print("random windows -> NONE: %.1f%%" % (nn / 30))
    if '--vectors' in sys.argv:
        rv = random.Random(7)
        with open('/tmp/det_vectors.txt', 'w') as f:
            for i in range(24):
                c = i % K; w = sample(c, (0.0, 0.1, 0.2)[(i // K) % 3], rv) if i < 18 else rv.getrandbits(NB)
                f.write('%03x %d %d\n' % (w, *classify(w, wp, wn, thr)))
        print('wrote /tmp/det_vectors.txt')
