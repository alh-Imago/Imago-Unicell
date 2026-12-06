"""examples_v11.py (ledger #1872): the Python answer for programs/unmix_pat.s, written from the program's own description (not from unmix_ref_v1): inputs are 179 words
xs[48] | ws[48] | ow[48] | cx[16] | cw[16] | start counts[3]; arg = first step + 256 * cap (most sweeps, 0 = no limit); output = [c0, c1, c2, best cost, number of cost sweeps] (5 words)."""
M32 = 0xFFFFFFFF
NB, ND = 48, 16
N_IN = 3 * NB + 2 * ND + 3          # 179


def cost(xs, ws, ow, cx, cw, counts):
    """one merge sweep, exactly as the program does it (all unsigned 32-bit, wrapping)."""
    i = j = 0
    ra = (ws[0] * counts[ow[0] // 4]) & M32
    rb = cw[0]
    c = 0
    while True:
        m = ra if ra < rb else rb
        d = abs(xs[i] - cx[j])
        c = (c + m * (d * d & M32)) & M32
        ra = (ra - m) & M32
        rb = (rb - m) & M32
        if ra == 0:
            i += 1
            if i == NB:
                break
            ra = (ws[i] * counts[ow[i] // 4]) & M32
        if rb == 0:
            j += 1
            if j == ND:
                break
            rb = cw[j]
    return c


def unmix_pat_ref(inputs, arg, out_len):
    if len(inputs) < N_IN:
        return [] if arg == 0 else None
    if out_len < 270:
        return None
    xs, ws, ow = inputs[0:NB], inputs[NB:2 * NB], inputs[2 * NB:3 * NB]
    cx, cw = inputs[3 * NB:3 * NB + ND], inputs[3 * NB + ND:3 * NB + 2 * ND]
    cur = list(inputs[3 * NB + 2 * ND:N_IN])
    best = cost(xs, ws, ow, cx, cw, cur)
    evals = 1
    step, cap, last = arg & 255, arg >> 8, None
    while step:
        improved = False
        for i in range(3):
            for j in range(3):
                if i == j or cur[i] < step or last == (j, i):
                    continue
                if cap and evals >= cap:
                    return cur + [best, evals]
                t = list(cur)
                t[i] -= step
                t[j] += step
                v = cost(xs, ws, ow, cx, cw, t)
                evals += 1
                if v < best:
                    best, cur, improved, last = v, t, True, (i, j)
        if not improved:
            step >>= 1
            last = None
    return cur + [best, evals]


def pack_inputs(bsig, csig, astep, start=None):
    """bsig: 3 lists of (position 0..255, weight) pairs of 16 points, csig: 16 (position, weight) pairs.
    Basis weights should total 512 a pattern, mixture weights 512 (this scales them by astep)."""
    pts = sorted(((x, w, 4 * k) for k, b in enumerate(bsig) for (x, w) in b), key=lambda p: p[0])   # stable: ties keep pattern order
    cs = sorted(csig, key=lambda p: p[0])
    if start is None:
        a = astep // 3
        start = [a, a, astep - 2 * a]
    return [p[0] for p in pts] + [p[1] for p in pts] + [p[2] for p in pts] + [c[0] for c in cs] + [c[1] * astep for c in cs] + list(start)
