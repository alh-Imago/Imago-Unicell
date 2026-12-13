#!/usr/bin/env python3
"""placement_tol_v2.py - placement_tol_v1 on many_exp_v11 (switch M.NODEB, ledger #1977). Was placement_tol_v1.py - PLACEMENT TOLERANCE of two layouts at equal LUT budget (ledger #1975): B1 (combined two-bank cell with vertical link on EVERY site, 21x21) against B1/3 (combined cell on a 1-in-3 lattice, wire cells elsewhere, 29x29). Model only (many_exp_v10 machinery, touching allowed, vertical link on, measured costs, 238,880 Xilinx LUT).
Question: how often does ONE program route when its pins are put where they are NOT chosen to suit it?
 T1  PIN SPREAD: empty fabric, one program, pins random inside a window of radius R (3, 4, 8, 12, 20 cells; a window needs only nsrc+1 free I/O cells); success rate over TRIALS fabrics.
 T2  LOAD: R=12, the fabric first loaded to 0 / 25 / 50 / 75 / 100 / 125 % of that layout's own measured capacity, then one more program; success rate over TRIALS fabrics.
Both use the same placer and router as many_exp_v10 (8 candidate placements, 100 dry runs). Pins can only sit on cells able to host I/O (every cell for B1, the 281 lattice cells for B1/3) - that restriction is part of what is measured.
Usage: python3 placement_tol_v1.py [--trials 120] [--nsrc 8 --depth 0]"""
import argparse, os, random, time
import many_exp_v11 as M
here = os.path.dirname(os.path.abspath(__file__))

def pins_free1(fab, rnd, W, s):
    """as many_exp_v10.pins_free but a window needs only s+1 free I/O cells (v10 wanted 3x, which a 1-in-3 lattice can never give in a small window - a test harness artefact, not a routing limit)"""
    for _ in range(400):
        cq, cr = rnd.randrange(W), rnd.randrange(W)
        cand = [(q, r) for q in range(max(0, cq - M.RAD), min(W, cq + M.RAD + 1)) for r in range(max(0, cr - M.RAD), min(W, cr + M.RAD + 1))
                if fab.g.dist(fab.g.cell(q, r), fab.g.cell(cq, cr)) <= M.RAD and M.free9(fab, fab.g.cell(q, r), False, {})]
        if len(cand) < s + 1: continue
        a = rnd.sample(cand, s + 1); return a[:-1], a[-1]
    return None
M.pins_free = pins_free1

def make(design, seed):
    W, avg, k, kind, half = M.size_for(design)
    fab = M.LFab9(W, W, seed, banks=True, two_cores=False, via=M.VIA)
    fab.cap = None if k == 1 else [M.cap_of('lat', k, c, W) for c in range(W * W)]; fab.io_any = False
    return fab, W

def trial(design, seed, rad, load):
    M.RAD = rad
    fab, W = make(design, seed); rnd = random.Random(seed * 7919 + 13)
    got = 0; tries = 0
    while got < load and tries < 3 * load + 10:
        tries += 1; p, d = M.load_program(fab, 'L%d' % tries, W, rnd, 100)
        if p: got += 1
    p, d = M.load_program(fab, 'T', W, rnd, 100)
    return p is not None, got

def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--trials", type=int, default=120); ap.add_argument("--nsrc", type=int, default=8); ap.add_argument("--depth", type=int, default=0); ap.add_argument("--tag", default="")
    x = ap.parse_args(); M.S_ = x.nsrc; M.DEPTH = x.depth; M.TOUCH = 1; M.set_via(True, True)
    cap = {'B1': {(8, 0): 6.7, (4, 8): 11.3}, 'B1/3': {(8, 0): 11.7, (4, 8): 15.0}}      # measured programs per run, many_results_v6_touch_n8d0 / n4d8 (ledger #1971)
    out = ["placement tolerance, %d sources + %d unary relay cells per program, %d trials per cell of the table, equal budget %d Xilinx LUT, touching allowed, vertical link, model only" % (x.nsrc, x.depth, x.trials, M.BUDGET)]
    out.append("T1 pin spread (empty fabric): success %% of one program")
    out.append("%-6s | " % "layout" + " | ".join("R=%-2d" % r for r in (3, 4, 8, 12, 20)))
    for d in ('B1', 'B1/3'):
        row = []
        for r in (3, 4, 8, 12, 20):
            ok = sum(trial(d, s, r, 0)[0] for s in range(x.trials)); row.append("%5.1f" % (100.0 * ok / x.trials))
        out.append("%-6s | " % d + " | ".join(row)); print(out[-1], flush=True)
    out.append("T2 load (R=12): success %% of one more program after loading to a share of the layout's own capacity (programs preloaded in brackets)")
    out.append("%-6s | " % "layout" + " | ".join("%3d%%" % p for p in (0, 25, 50, 75, 100, 125)))
    for d in ('B1', 'B1/3'):
        row = []
        for p in (0, 25, 50, 75, 100, 125):
            n = int(round(cap[d][(x.nsrc, x.depth)] * p / 100.0)); ok = 0; ld = 0
            for s in range(x.trials):
                o, g = trial(d, 1000 + s, 12, n); ok += o; ld += g
            row.append("%5.1f (%d)" % (100.0 * ok / x.trials, n))
        out.append("%-6s | " % d + " | ".join(row)); print(out[-1], flush=True)
    open(os.path.join(here, "placement_tol_results_v1%s.txt" % x.tag), "w").write("\n".join(out) + "\n")
if __name__ == "__main__": main()
