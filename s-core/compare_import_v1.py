#!/usr/bin/env python3
"""compare_import_v1.py (ledger #1916): does the shell's `import pxrd_4_21_v1 FOLDER save FILE.npz` give the same 64-point patterns as unmix_import_v1.py (the code the blind-unmixing runs of #1896 to #1897 used)?
Usage:  python3 compare_import_v1.py FILE.npz FOLDER [FOLDER ...]
Runs unmix_import_v1.load/signatures on the folders with its default settings (4.0..21.5, 2048 points, window 1.5, baseline min) and compares, scan by scan (matched by file name), the positions and weights.
Prints the numbers of scans on each side, any name only on one side, and the largest difference in positions and in weights.  Exit 0 only when the same scans are present and the differences are below 1e-9 (identical up to rounding), else 1.  No card is used."""
import sys, numpy as np
import unmix_import_v1 as I


def compare(npz, folders, out=print):
    z = np.load(npz); rn = [str(n) for n in z['names']]; rp, rw = z['pos'], z['w']
    d = I.load(folders, 4.0, 21.5, 2048, 1.5, 'min'); sg = I.signatures(d)
    ref = dict(zip([str(n) for n in d['names']], sg)); mine = dict(zip(rn, zip(rp, rw)))
    out('recipe import: %d scans; unmix_import_v1: %d scans' % (len(mine), len(ref)))
    only_a = sorted(set(mine) - set(ref)); only_b = sorted(set(ref) - set(mine))
    for n in only_a: out('  only in the recipe import: %s' % n)
    for n in only_b: out('  only in unmix_import_v1: %s' % n)
    dp = dw = 0.0
    for n in sorted(set(mine) & set(ref)):
        p, w = mine[n]; p2, w2 = ref[n]
        dp = max(dp, float(np.max(np.abs(np.asarray(p) - np.asarray(p2))))); dw = max(dw, float(np.max(np.abs(np.asarray(w) - np.asarray(w2)))))
    out('%d scans compared: largest difference in positions %.3g, in weights %.3g' % (len(set(mine) & set(ref)), dp, dw))
    ok = not only_a and not only_b and dp < 1e-9 and dw < 1e-9
    out('RESULT: %s' % ('the same patterns' if ok else 'DIFFERENT (see above)')); return 0 if ok else 1


if __name__ == '__main__':
    if len(sys.argv) < 3: print(__doc__); sys.exit(2)
    sys.exit(compare(sys.argv[1], sys.argv[2:]))
