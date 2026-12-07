#!/usr/bin/env python3
"""unmix_import_v1.py (ledger #1896): read a folder (or several) of .xy files -- one 'position intensity' pair a line, one file a mixture, the form the thesis's interface takes (section 6.3) -- and turn each scan into what the unmixing flows use: 64 points (positions 0..127 after the flow's rounding, weights adding to 2,048), each point the mass-centre of an equal-mass slice of the scan.
Steps, in order (each is an option):
  1 cut every scan to the common range --lo..--hi (default 4.0 .. 21.5, the range most of the sample scans cover); a scan that does not reach it is left out and named;
  2 resample onto --grid evenly spaced points (default 2048, linear);
  3 remove the baseline: a rolling minimum over --window (default 1.5 units) smoothed over the same window, subtracted, negatives set to 0 (--baseline none keeps the raw counts);
  4 divide by the total (unit mass), then cut into 64 equal-mass slices: position = mass-centre of the slice, weight = its mass (unmix_ref_v1.signature).
Positions are scaled to 0..1 over lo..hi, so the flow's 7-bit rounding gives (hi-lo)/127 units a step (0.14 for 4.0..21.5).
Command line: python3 unmix_import_v1.py FOLDER [FOLDER ...] [--lo --hi --grid --window --baseline min|none --out FILE.npz]  prints what it read, left out and the mass left after the baseline step.
"""
import sys, os, glob, argparse
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); sys.path.insert(0, os.path.join(HERE, 'fpga'))
import unmix_ref_v1 as U

ND = 64


def read_xy(path):
    """-> (x, y) float arrays.  Blank lines and lines starting with # are skipped; commas count as spaces; a line with fewer than two numbers is an error."""
    xs = []; ys = []
    with open(path) as fh:
        for n, line in enumerate(fh, 1):
            t = line.split('#', 1)[0].replace(',', ' ').split()
            if not t: continue
            if len(t) < 2: raise ValueError('%s line %d: expected "position intensity", got %r' % (path, n, line.strip()))
            xs.append(float(t[0])); ys.append(float(t[1]))
    if len(xs) < 2: raise ValueError('%s: fewer than two points' % path)
    x = np.array(xs); y = np.array(ys)
    if (np.diff(x) <= 0).any(): raise ValueError('%s: positions are not increasing' % path)
    return x, y


def find_xy(folders):
    """every .xy file under the given folders (sub-folders included), sorted by name"""
    out = []
    for f in folders:
        if os.path.isfile(f): out.append(f)
        else: out += glob.glob(os.path.join(f, '**', '*.xy'), recursive=True)
    return sorted(set(out), key=lambda p: (os.path.basename(p), p))


def baseline(y, w):
    """rolling minimum over w points, then smoothed over w points (moving average, edges by reflection)"""
    w = max(3, int(w) | 1); h = w // 2
    yp = np.pad(y, h, mode='edge')
    mn = np.array([yp[i:i + w].min() for i in range(len(y))])
    mp = np.pad(mn, h, mode='reflect')
    return np.convolve(mp, np.ones(w) / w, mode='valid')


def load(folders, lo=4.0, hi=21.5, grid=2048, window=1.5, mode='min'):
    """-> dict(names, dens [n x grid] (unit mass), skipped [(name, why)], g (positions 0..1), raw_mass_kept [n])"""
    g_units = np.linspace(lo, hi, grid); step = (hi - lo) / (grid - 1); names = []; dens = []; skipped = []; kept = []
    for p in find_xy(folders):
        nm = os.path.basename(p)
        try: x, y = read_xy(p)
        except ValueError as e: skipped.append((nm, str(e))); continue
        if x[0] > lo + 1e-9 or x[-1] < hi - 1e-9: skipped.append((nm, 'covers %.2f..%.2f, not %.2f..%.2f' % (x[0], x[-1], lo, hi))); continue
        yy = np.interp(g_units, x, y); tot0 = yy.sum()
        if mode == 'min':
            yy = np.clip(yy - baseline(yy, window / step), 0, None)
        if yy.sum() <= 0: skipped.append((nm, 'nothing left after the baseline')); continue
        names.append(nm); kept.append(yy.sum() / tot0); dens.append(yy / yy.sum())
    return dict(names=names, dens=np.array(dens), skipped=skipped, g=np.linspace(0, 1, grid), mass_kept=np.array(kept))


def signatures(d, nd=ND):
    """-> [(positions 0..1, weights)] one per scan (unmix_ref_v1.signature: equal-mass slices)"""
    return [U.signature(d['g'], dn, nd) for dn in d['dens']]


def main(argv=None, out=print):
    ap = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    ap.add_argument('folders', nargs='+'); ap.add_argument('--lo', type=float, default=4.0); ap.add_argument('--hi', type=float, default=21.5)
    ap.add_argument('--grid', type=int, default=2048); ap.add_argument('--window', type=float, default=1.5); ap.add_argument('--baseline', default='min', choices=['min', 'none']); ap.add_argument('--out')
    a = ap.parse_args(argv)
    files = find_xy(a.folders)
    if not files: out('no .xy files under %s' % ' '.join(a.folders)); return 2
    d = load(a.folders, a.lo, a.hi, a.grid, a.window, a.baseline)
    out('%d .xy files found; %d read for %.2f..%.2f (%d points, baseline %s), %d left out' % (len(files), len(d['names']), a.lo, a.hi, a.grid, a.baseline, len(d['skipped'])))
    for nm, why in d['skipped']: out('  left out: %s (%s)' % (nm, why))
    if len(d['names']):
        mk = d['mass_kept']; out('mass left after the baseline step: %.1f%% to %.1f%% of the counts (mean %.1f%%)' % (100 * mk.min(), 100 * mk.max(), 100 * mk.mean()))
    if a.out:
        np.savez(a.out, names=np.array(d['names']), dens=d['dens'], g=d['g'], lo=a.lo, hi=a.hi); out('saved %s' % a.out)
    return 0 if len(d['names']) else 1


if __name__ == '__main__': sys.exit(main(sys.argv[1:]))
