#!/usr/bin/env python3
"""scan_distance_v1.py (ledger #1917): how alike are scans?  Usage:  python3 scan_distance_v1.py FILE.npz FRAGMENT [FRAGMENT ...]
FILE.npz is what `import pxrd_4_21_v1 FOLDER save FILE.npz` wrote (names, pos, w: 64 equal-mass slice positions per scan).  A FRAGMENT picks scans whose file name contains it (for example AT027-47 and AT027-48).
Prints the scans picked, the distance between each pair of them (mean absolute difference of the 64 positions, in the 0..1 position scale), and for comparison the smallest, median and largest distance over ALL pairs of scans in the file, plus for each picked scan its nearest other scan.
It shows similarity only; it cannot prove that two scans are a repeat of the same sample.  No card is used."""
import sys, numpy as np


def run(npz, frags, out=print):
    z = np.load(npz); names = [str(n) for n in z['names']]; P = np.asarray(z['pos'], float)
    n = len(names); D = np.abs(P[:, None, :] - P[None, :, :]).mean(axis=2)
    iu = np.triu_indices(n, 1); allp = D[iu]
    out('%d scans; distance over all pairs: smallest %.5f, median %.5f, largest %.5f' % (n, allp.min(), np.median(allp), allp.max()))
    pick = [i for i, nm in enumerate(names) if any(f in nm for f in frags)]
    if not pick: out('no scan name contains %s' % ' or '.join(frags)); return 1
    for i in pick: out('  picked: %s' % names[i])
    for a in range(len(pick)):
        for b in range(a + 1, len(pick)):
            out('  distance %s  <->  %s : %.5f' % (names[pick[a]][:34], names[pick[b]][:34], D[pick[a], pick[b]]))
    for i in pick:
        d = D[i].copy(); d[i] = np.inf; j = int(np.argmin(d))
        out('  nearest to %s : %s (%.5f)' % (names[i][:34], names[j][:60], d[j]))
    return 0


if __name__ == '__main__':
    if len(sys.argv) < 3: print(__doc__); sys.exit(2)
    sys.exit(run(sys.argv[1], sys.argv[2:]))
