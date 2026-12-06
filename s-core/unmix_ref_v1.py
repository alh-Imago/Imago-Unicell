#!/usr/bin/env python3
"""unmix_ref_v1 -- plain-Python reference for the optimal-transport unmixing idea
(D. Mirauta, PhD thesis, Liverpool, Feb 2025, sections 5.3.2 and 7.1), at toy size.

OFFLINE ONLY.  Nothing here touches the card.  Purpose: find out whether the
method recovers the true mixing proportions at a size the card could run, and
whether a fixed-point (integer) version of the same sum gives the same answer.

What is implemented (my reading of the thesis; the 1-D transport chapter 3 was not read):
  * data   : random Gaussian-mixture basis patterns, recipe of thesis eq 7.5-7.9
             (peak intensity |N(1,0.25)|, position U(0.2,0.8), width 0.02*2^N(0,0.5));
             each mixture gets its own varied copy of every basis (position shift
             N(0,s_mu), width factor 2^N(0,s_p)), then c = sum h_i * varied_i,
             h drawn uniformly on the simplex.  Presets low/medium/high = table 7.1.
  * signature: a density on a grid of NGRID cells is cut into ND consecutive groups
             of equal cell count; each group becomes one point (mass-weighted
             position, summed weight).  This grouping is MY choice (thesis says only
             "discretised with N_delta Diracs").
  * cost   : squared 1-D Wasserstein distance between the abundance-weighted
             concatenation of the K basis signatures and the mixture signature,
             computed by one merge sweep over the sorted points (thesis listing 6.3).
  * search : (a) Nelder-Mead from scipy (his choice), (b) a plain grid over the
             simplex (what a card could do with no optimiser), (c) integer sweep.
  * baseline: non-negative least squares on the binned densities (a reconstruction
             method, i.e. the kind his method is compared against).
Known-basis (non-blind) separation only; the basis used by the solver is the UNVARIED
one, so the method has to cope with the variation, as in the thesis.
"""
import argparse
import itertools
import time

import numpy as np
from scipy.optimize import minimize, nnls

PRESETS = {'low': (0.015, 0.15), 'medium': (0.025, 0.3), 'high': (0.035, 0.5)}


# ------------------------------------------------------------------ data
def make_basis(rng, K, npeaks):
    """K basis patterns, each npeaks Gaussians: (I, mu, sigma) arrays."""
    out = []
    for _ in range(K):
        I = np.abs(rng.normal(1.0, 0.25, npeaks))
        I /= I.sum()
        mu = rng.uniform(0.2, 0.8, npeaks)
        sg = 0.02 * 2.0 ** rng.normal(0.0, 0.5, npeaks)
        out.append((I, mu, sg))
    return out


def density(I, mu, sg, grid):
    d = np.zeros_like(grid)
    for i, m, s in zip(I, mu, sg):
        d += i * np.exp(-0.5 * ((grid - m) / s) ** 2) / (s * np.sqrt(2 * np.pi))
    return d


def vary(rng, basis_i, s_mu, s_p):
    I, mu, sg = basis_i
    return I, mu + rng.normal(0, s_mu, len(mu)), sg * 2.0 ** rng.normal(0, s_p, len(mu))


def make_dataset(rng, K, M, npeaks, preset, ngrid):
    s_mu, s_p = PRESETS[preset]
    grid = (np.arange(ngrid) + 0.5) / ngrid
    basis = make_basis(rng, K, npeaks)
    bd = np.array([density(*b, grid) for b in basis])
    bd /= bd.sum(axis=1, keepdims=True)          # each basis sums to 1 on the grid
    A = rng.dirichlet(np.ones(K), size=M)        # true abundances, uniform on the simplex
    mixes = np.zeros((M, ngrid))
    for j in range(M):
        for i in range(K):
            v = density(*vary(rng, basis[i], s_mu, s_p), grid)
            v /= v.sum()
            mixes[j] += A[j, i] * v
    return grid, bd, mixes, A


# ------------------------------------------------------------------ signatures
def signature(grid, dens, nd):
    """cut the grid into nd equal-count groups -> (positions, weights)."""
    n = len(grid)
    edges = np.linspace(0, n, nd + 1).astype(int)
    pos = np.empty(nd)
    w = np.empty(nd)
    for k in range(nd):
        g = slice(edges[k], edges[k + 1])
        m = dens[g].sum()
        w[k] = m
        pos[k] = (grid[g] * dens[g]).sum() / m if m > 0 else grid[g].mean()
    return pos, w


# ------------------------------------------------------------------ cost
def w2sq_sorted(xa, wa, xb, wb):
    """squared W2 between two weighted point sets, both sorted by position,
    both with total weight 1: one merge sweep (thesis listing 6.3)."""
    i = j = 0
    ra, rb = wa[0], wb[0]
    cost = 0.0
    na, nb = len(xa), len(xb)
    while True:
        m = ra if ra < rb else rb
        d = xa[i] - xb[j]
        cost += m * d * d
        ra -= m
        rb -= m
        if ra <= 1e-15:
            i += 1
            if i >= na:
                break
            ra = wa[i]
        if rb <= 1e-15:
            j += 1
            if j >= nb:
                break
            rb = wb[j]
    return cost


class Problem:
    def __init__(self, bsig, csig):
        # bsig: list of (pos, w) per basis, csig: (pos, w)
        self.bsig = bsig
        self.cx, self.cw = csig
        self.K = len(bsig)
        self.xs = np.concatenate([b[0] for b in bsig])
        self.ws = np.concatenate([b[1] for b in bsig])
        self.owner = np.repeat(np.arange(self.K), len(bsig[0][0]))
        order = np.argsort(self.xs, kind='stable')
        self.xs, self.ws, self.owner = self.xs[order], self.ws[order], self.owner[order]
        self.evals = 0

    def cost(self, a):
        self.evals += 1
        a = np.asarray(a, float)
        return w2sq_sorted(self.xs, self.ws * a[self.owner], self.cx, self.cw)


def to_simplex(z):
    """K-1 free numbers -> K proportions (softmax with a fixed last logit of 0)."""
    e = np.exp(np.append(np.asarray(z, float), 0.0))
    return e / e.sum()


def solve_nm(prob):
    K = prob.K
    f = lambda z: prob.cost(to_simplex(z))
    r = minimize(f, np.zeros(K - 1), method='Nelder-Mead',
                 options={'xatol': 1e-4, 'fatol': 1e-12, 'maxiter': 400})
    return to_simplex(r.x)


def simplex_grid(K, steps):
    """all K-vectors of multiples of 1/steps summing to 1."""
    for c in itertools.product(range(steps + 1), repeat=K - 1):
        s = sum(c)
        if s <= steps:
            yield np.array(list(c) + [steps - s], float) / steps


def solve_grid(prob, coarse=10, fine=8):
    """two-level grid: coarse over the whole simplex, then a fine grid around the best."""
    best, bc = None, 1e99
    for a in simplex_grid(prob.K, coarse):
        c = prob.cost(a)
        if c < bc:
            best, bc = a, c
    span = 1.0 / coarse
    cands = []
    for d in itertools.product(range(-fine, fine + 1), repeat=prob.K - 1):
        v = best[:-1] + np.array(d) * span / fine
        if (v < 0).any() or v.sum() > 1:
            continue
        cands.append(np.append(v, 1 - v.sum()))
    for a in cands:
        c = prob.cost(a)
        if c < bc:
            best, bc = a, c
    return best


# ------------------------------------------------------------------ integer version
def w2sq_int(xa, wa, xb, wb):
    """same sweep in integers: positions and weights are ints, cost is an exact int.
    wa, wb must have equal integer totals."""
    i = j = 0
    ra, rb = int(wa[0]), int(wb[0])
    cost = 0
    na, nb = len(xa), len(xb)
    while True:
        m = ra if ra < rb else rb
        d = int(xa[i]) - int(xb[j])
        cost += m * d * d
        ra -= m
        rb -= m
        if ra == 0:
            i += 1
            if i >= na:
                break
            ra = int(wa[i])
        if rb == 0:
            j += 1
            if j >= nb:
                break
            rb = int(wb[j])
    return cost


class ProblemInt:
    """fixed point: positions -> 0..POS_MAX, weights -> integers summing to WTOT.
    The abundance a is a multiple of 1/ASTEP, so a*weight stays an integer when
    every basis weight is scaled by ASTEP first."""
    POS_MAX = 4095
    WTOT = 1 << 12

    def __init__(self, bsig, csig, astep):
        self.K = len(bsig)
        self.astep = astep
        q = lambda pos: np.rint(np.asarray(pos) * self.POS_MAX).astype(np.int64)
        qw = lambda w: self._intw(np.asarray(w))
        self.bx = [q(b[0]) for b in bsig]
        self.bw = [qw(b[1]) for b in bsig]
        self.cx = q(csig[0])
        self.cw = qw(csig[1]) * astep          # mixture scaled so totals match
        self.evals = 0

    def _intw(self, w):
        w = w / w.sum() * self.WTOT
        iw = np.floor(w).astype(np.int64)
        iw[np.argmax(w - iw)] += self.WTOT - iw.sum()   # exact total
        return iw

    def cost_counts(self, counts):
        """counts: K ints summing to astep."""
        self.evals += 1
        xs = np.concatenate(self.bx)
        ws = np.concatenate([self.bw[i] * counts[i] for i in range(self.K)])
        order = np.argsort(xs, kind='stable')
        return w2sq_int(xs[order], ws[order], self.cx, self.cw)


def solve_int_grid(pi, coarse=10, fine=8):
    """integer search: astep = coarse*fine; coarse grid then fine grid, ints only."""
    K = pi.K
    st = pi.astep
    assert st == coarse * fine
    best, bc = None, None
    for c in itertools.product(range(coarse + 1), repeat=K - 1):
        if sum(c) > coarse:
            continue
        counts = [x * fine for x in c] + [(coarse - sum(c)) * fine]
        v = pi.cost_counts(counts)
        if bc is None or v < bc:
            best, bc = counts, v
    cands = []
    for d in itertools.product(range(-fine, fine + 1), repeat=K - 1):
        v = [best[i] + d[i] for i in range(K - 1)]
        if min(v) < 0 or sum(v) > st:
            continue
        cands.append(v + [st - sum(v)])
    for counts in cands:
        v = pi.cost_counts(counts)
        if v < bc:
            best, bc = counts, v
    return np.array(best, float) / st


# ------------------------------------------------------------------ baseline
def solve_nnls(bd, c):
    a, _ = nnls(bd.T, c)
    return a / a.sum()


# ------------------------------------------------------------------ run
def aadpa(A, At):
    return 100.0 * np.abs(A - At).mean()


def main():
    ap = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    ap.add_argument('--K', type=int, default=3)
    ap.add_argument('--M', type=int, default=32, help='mixtures per dataset')
    ap.add_argument('--nd', type=int, default=16, help='points per signature')
    ap.add_argument('--ngrid', type=int, default=256)
    ap.add_argument('--peaks', type=int, default=4)
    ap.add_argument('--preset', default='medium', choices=sorted(PRESETS))
    ap.add_argument('--sets', type=int, default=10, help='random datasets to average')
    ap.add_argument('--seed', type=int, default=1)
    a = ap.parse_args()

    res = {k: [] for k in ('nnls', 'nm', 'grid', 'int')}
    evals = {'nm': [], 'grid': [], 'int': []}
    t0 = time.time()
    for s in range(a.sets):
        rng = np.random.default_rng(a.seed + s)
        grid, bd, mixes, A = make_dataset(rng, a.K, a.M, a.peaks, a.preset, a.ngrid)
        bsig = [signature(grid, bd[i], a.nd) for i in range(a.K)]
        out = {k: np.zeros_like(A) for k in res}
        ev = {k: 0 for k in evals}
        for j in range(a.M):
            csig = signature(grid, mixes[j], a.nd)
            out['nnls'][j] = solve_nnls(bd, mixes[j])
            p = Problem(bsig, csig)
            out['nm'][j] = solve_nm(p)
            ev['nm'] += p.evals
            p = Problem(bsig, csig)
            out['grid'][j] = solve_grid(p)
            ev['grid'] += p.evals
            pi = ProblemInt(bsig, csig, 80)
            out['int'][j] = solve_int_grid(pi)
            ev['int'] += pi.evals
        for k in res:
            res[k].append(aadpa(A, out[k]))
        for k in evals:
            evals[k].append(ev[k] / a.M)
    print(f"K={a.K} M={a.M} points/signature={a.nd} preset={a.preset} "
          f"datasets={a.sets} ({time.time() - t0:.1f} s on this machine)")
    print("mean abs error of the abundances, in percentage points (AADPA, thesis eq 7.4):")
    for k, label in (('nnls', 'least squares on densities (baseline)'),
                     ('nm', 'transport cost, Nelder-Mead'),
                     ('grid', 'transport cost, grid search (float)'),
                     ('int', 'transport cost, grid search (integers)')):
        v = np.array(res[k])
        print(f"  {label:40s} {v.mean():6.3f}  +/- {v.std():5.3f}")
    print("cost evaluations per mixture (one evaluation = one merge sweep):")
    for k in evals:
        print(f"  {k:6s} {np.mean(evals[k]):8.1f}")


if __name__ == '__main__':
    main()
