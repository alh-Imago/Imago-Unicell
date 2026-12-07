#!/usr/bin/env python3
"""unmix_blind_ref_v3.py (ledger #1891; clone of v2 plus --init spread: start at K mixtures picked far apart; v2: clone of v1 plus --from-truth: start the loop at the TRUE bases to see whether it stays): the BLIND unmixing loop of D. Mirauta's thesis (Variation Robust Unmixing, Algorithm 3), offline in Python, with the card's own integer separation inside it.  No card.

Blind = the K basis patterns are NOT known; only the M mixtures are.  Algorithm 3 alternates, like k-means:
  start     every mixture point's mass is split at random among the K bases: each mixture j gets K "varied bases" b~(i,j) (measures on its own points) and abundances a(i,j).
  averaging each basis i becomes the weighted barycentre of its M varied versions b~(i,1..M), weighted by the abundances a(i,j).  In ONE dimension the barycentre is exact: average the quantile functions (the thesis uses a hierarchical pairwise approximation, because on a GPU that is the form that parallelises; the exact form is used here).
  separation each mixture is unmixed against the current bases (the card's integer step-halving search of programs/unmix_pat_v4.s, here its Python answer examples_v13), and its transport plan is read off the merge sweep: the mass that basis i sends to each of the mixture's points is the new varied basis b~(i,j).
  repeat N_iter times; run several random starts and keep the one with the smallest total separation cost (the thesis: best of 8).
What this file shows (and does not): see ledger #1889; the figures it prints are for the toy data of unmix_ref_v1.make_dataset (the thesis's recipe), one run each unless --sets says more.

  python3 unmix_blind_ref_v1.py --M 100 --iters 20 --starts 3 --preset medium --sets 3
"""
import sys, os, time, argparse
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); sys.path.insert(0, os.path.join(HERE, 'fpga'))
import unmix_ref_v1 as U
import programs.examples_v13 as E

ND = E.ND                    # 64 points a signature
ASTEP = 128                  # counts add up to this
POS_MAX, WTOT = 127, 2048    # the integers of the 64-point flows (unmix_flow_v6 / v7)
START = [42, 42, 44]


def quant_pos(p): return np.rint(np.asarray(p) * POS_MAX).astype(np.int64)


def quant_w(w):
    """integer weights that add up to WTOT (the same rule as unmix_ref_v1.ProblemInt._intw)"""
    w = np.asarray(w, float); w = w / w.sum() * WTOT
    iw = np.floor(w).astype(np.int64); iw[np.argmax(w - iw)] += WTOT - iw.sum()
    return iw


def split_plan(bx, bw, counts, cx, cw1):
    """the transport plan of the merge sweep: m[i][p] = mass that basis i sends to mixture point p.
    bx, bw: the K bases (integer positions, integer weights); counts: the K counts; cx, cw1: the mixture (weights add up to WTOT)."""
    K = len(bx)
    xs = np.concatenate(bx); ws = np.concatenate([bw[i] * counts[i] for i in range(K)])
    own = np.concatenate([np.full(len(bx[i]), i) for i in range(K)])
    order = np.argsort(xs, kind='stable'); xs, ws, own = xs[order], ws[order], own[order]
    cw = np.asarray(cw1) * ASTEP
    m = np.zeros((K, len(cx)), np.int64); a = b = 0; ra = int(ws[0]); rb = int(cw[0])
    na, nb = len(xs), len(cx)
    while a < na and b < nb:
        t = min(ra, rb)
        if t: m[own[a], b] += t
        ra -= t; rb -= t
        if ra == 0:
            a += 1
            if a < na: ra = int(ws[a])
        if rb == 0:
            b += 1
            if b < nb: rb = int(cw[b])
    return m


def quantiles(pos, mass, levels):
    """the quantile function of a discrete measure (support pos sorted ascending, masses mass) at the given levels in (0,1)"""
    c = np.cumsum(mass, dtype=float)
    if c[-1] <= 0: return np.full(len(levels), np.nan)
    c /= c[-1]
    return pos[np.minimum(np.searchsorted(c, levels, side='left'), len(pos) - 1)]


def average(cpos, M_ij, a):
    """averaging step: basis i = the barycentre of its varied versions, weights a[:, i]; exact in 1-D (mean of the quantile functions).
    cpos: (M, ND) float positions of each mixture's points; M_ij: (M, K, ND) masses; a: (M, K) abundances."""
    M, K, nd = M_ij.shape
    levels = (np.arange(nd) + 0.5) / nd
    B = []
    for i in range(K):
        acc = np.zeros(nd); wsum = 0.0
        for j in range(M):
            if a[j, i] <= 0 or M_ij[j, i].sum() <= 0: continue
            acc += a[j, i] * quantiles(cpos[j], M_ij[j, i], levels); wsum += a[j, i]
        B.append((acc / wsum, np.full(nd, 1.0 / nd)))       # equal masses: 64 points, weight 32 each of 2048
    return B


def separate(B, csig_q):
    """separation step with the card's search: -> counts (M, K), plan masses (M, K, ND), total cost"""
    K = len(B)
    bx = [quant_pos(b[0]) for b in B]; bw = [quant_w(b[1]) for b in B]
    bs = [list(zip(bx[i].tolist(), bw[i].tolist())) for i in range(K)]
    counts = np.zeros((len(csig_q), K), np.int64); plans = []; total = 0
    for j, (cx, cw1) in enumerate(csig_q):
        cs = list(zip(cx.tolist(), cw1.tolist()))
        st = E.pack_static(bs, cs, ASTEP)
        s, _ = E.run_to_end(st, E.fresh_state(START, 32), 0)
        counts[j] = s[:3]; total += s[3]
        plans.append(split_plan(bx, bw, s[:3], cx, cw1))
    return counts, np.array(plans), total


def blind(csig, K, iters, rng, B0=None, trace=None):
    """one random start of Algorithm 3 -> (bases, counts, total cost)"""
    M = len(csig)
    csig_q = [(quant_pos(c[0]), quant_w(c[1])) for c in csig]
    cpos = np.array([np.sort(c[0]) for c in csig])
    # random split of every mixture point's mass among the K bases
    r = rng.dirichlet(np.ones(K), size=(M, ND))                      # (M, ND, K)
    cw = np.array([c[1] / c[1].sum() for c in csig])                  # (M, ND)
    M_ij = np.transpose(r * cw[:, :, None], (0, 2, 1))                # (M, K, ND)
    a = M_ij.sum(axis=2)
    total = None
    for it in range(iters):
        B = average(cpos, M_ij, a) if (it or B0 is None) else B0
        counts, plans, total = separate(B, csig_q)
        M_ij = plans.astype(float); a = counts / ASTEP
        if trace is not None: trace.append((it, total, counts / ASTEP))
    return B, counts, total


def w2sq_float(pa, wa, pb, wb):
    """squared 1-D W2 between two discrete measures (positions sorted, weights adding to 1) by the quantile form"""
    u = np.unique(np.concatenate([np.cumsum(wa), np.cumsum(wb)])); u = u[u > 0]
    lo = np.concatenate([[0.0], u[:-1]]); mid = (lo + u) / 2
    return float(((quantiles(pa, wa, mid) - quantiles(pb, wb, mid)) ** 2 * (u - lo)).sum())


def best_perm(B, true_sigs):
    """which true basis each found basis is (K = 3: all 6 orders), by the sum of squared W2 distances"""
    import itertools
    K = len(B); best = None
    for perm in itertools.permutations(range(K)):
        d = sum(w2sq_float(B[i][0], B[i][1], true_sigs[perm[i]][0], true_sigs[perm[i]][1] / true_sigs[perm[i]][1].sum()) for i in range(K))
        if best is None or d < best[0]: best = (d, perm)
    return best


def spread_start(csig, K, rng):
    """K mixtures picked far apart (farthest-point rule, random first pick): their signatures are the first bases"""
    n = len(csig)
    sig = [(np.sort(c[0]), c[1][np.argsort(c[0])] / c[1].sum()) for c in csig]
    pick = [int(rng.integers(n))]
    d = np.array([w2sq_float(*sig[pick[0]], *sig[j]) for j in range(n)])
    while len(pick) < K:
        nxt = int(np.argmax(d)); pick.append(nxt)
        d = np.minimum(d, np.array([w2sq_float(*sig[nxt], *sig[j]) for j in range(n)]))
    return [sig[j] for j in pick]


def one_set(seed, M, iters, starts, preset, K=3, from_truth=False, init="random"):
    rng = np.random.default_rng(seed)
    grid, bd, mixes, A = U.make_dataset(rng, K, M, 4, preset, 256)
    tsig = [U.signature(grid, bd[i], ND) for i in range(K)]
    csig = [U.signature(grid, mixes[j], ND) for j in range(M)]
    # reference line: the same separation with the TRUE bases (the known-basis case the card ran before)
    Bt = [(t[0], t[1] / t[1].sum()) for t in tsig]
    cq = [(quant_pos(c[0]), quant_w(c[1])) for c in csig]
    cnt_known, _, tot_known = separate(Bt, cq)
    err_known = np.abs(cnt_known / ASTEP - A).mean() * 100
    res = []
    if from_truth:
        tr = []
        B, cnt, tot = blind(csig, K, iters, np.random.default_rng(1), B0=Bt, trace=tr)
        print('  from truth: iteration -> cost, error (points): ' + ', '.join('%d: %d, %.2f' % (i, c, np.abs(ab - A).mean() * 100) for i, c, ab in tr if i % 5 == 0 or i == iters - 1))
        starts_list = []
    else:
        starts_list = range(starts)
    for s in starts_list:
        r_ = np.random.default_rng(seed * 100 + s)
        B, cnt, tot = blind(csig, K, iters, r_, B0=spread_start(csig, K, r_) if init == 'spread' else None)
        d, perm = best_perm(B, tsig)
        At = np.zeros_like(A); At[:, list(perm)] = cnt / ASTEP        # found basis i is true basis perm[i]
        res.append((tot, np.abs(At - A).mean() * 100, d))
    if from_truth:
        d, perm = best_perm(B, tsig)
        At = np.zeros_like(A); At[:, list(perm)] = cnt / ASTEP
        res.append((tot, np.abs(At - A).mean() * 100, d))
    res.sort()
    return err_known, tot_known, res


def main():
    ap = argparse.ArgumentParser(description=__doc__.split('\n')[0] + '  (offline, no card)')
    ap.add_argument('--M', type=int, default=100); ap.add_argument('--iters', type=int, default=20)
    ap.add_argument('--starts', type=int, default=3); ap.add_argument('--preset', default='medium', choices=sorted(U.PRESETS))
    ap.add_argument('--from-truth', action='store_true'); ap.add_argument('--init', default='random', choices=['random', 'spread']); ap.add_argument('--sets', type=int, default=3); ap.add_argument('--seed', type=int, default=1)
    a = ap.parse_args()
    print('blind unmixing, offline: M=%d mixtures of %d points, K=3, %d iterations, %d random starts, preset %s' % (a.M, ND, a.iters, a.starts, a.preset))
    ek = []; eb = []; db = []
    for k in range(a.sets):
        t = time.time(); err_known, tot_known, res = one_set(a.seed + k, a.M, a.iters, a.starts, a.preset, from_truth=a.from_truth, init=a.init)
        tot, err, d = res[0]
        print('set %d: known basis error %.2f points (cost %d) | blind best start: error %.2f points, cost %d, basis distance^2 %.5f | all starts: %s | %.0fs'
              % (a.seed + k, err_known, tot_known, err, tot, d, ['%.2f' % r[1] for r in res], time.time() - t), flush=True)
        ek.append(err_known); eb.append(err); db.append(d)
    print('mean over %d sets: known basis %.2f points, blind %.2f points' % (a.sets, np.mean(ek), np.mean(eb)))


if __name__ == '__main__':
    main()
