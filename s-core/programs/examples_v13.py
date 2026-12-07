"""examples_v13.py (ledger #1881): the Python answer for programs/unmix_pat_v3.s, the 64-POINT resumable unmixing unit (v2, examples_v12, is left as it is: 64 points).  Same method, same state and the same units; only the sizes differ.
Inputs are 718 words: xs[192] | ws[192] | ow[192] | cx[64] | cw[64] | state[14]; arg = CAP (most sweeps this unit, 0 = no limit); output = the new state, 14 words.
State words: 0..2 counts, 3 best cost (0xFFFFFFFF = start not evaluated), 4 sweeps so far, 5 step (0 = finished), 6..8 trial counts, 9 improved, 10 i, 11 j, 12 sweep limit of the unit, 13 the move to skip (1 + 3*i + j)."""
M32 = 0xFFFFFFFF
NB, ND = 192, 64
N_IN = 3 * NB + 2 * ND + 14          # 718
OUT_MIN = 270


def cost(xs, ws, ow, cx, cw, counts):
    """one merge sweep, as the program does it (unsigned 32-bit, wrapping)."""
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


def fresh_state(start, step0):
    c = list(start)
    return c + [M32, 0, step0] + c + [0, 0, 0, 0, 0]


def unit(inputs, state, cap):
    """one unit: the new 14-word state.  Follows the program label by label."""
    xs, ws, ow = inputs[0:NB], inputs[NB:2 * NB], inputs[2 * NB:3 * NB]
    cx, cw = inputs[3 * NB:3 * NB + ND], inputs[3 * NB + ND:3 * NB + 2 * ND]
    S = [x & M32 for x in state]
    if S[5] == 0:
        return S
    S[12] = (S[4] + cap) & M32 if cap else 0
    if S[3] == M32:
        S[6:9] = S[0:3]
        S[3] = cost(xs, ws, ow, cx, cw, S[6:9])
        S[4] += 1
    pc = 'jloop'
    while True:
        if pc == 'loop':
            if S[5] == 0:
                return S
            S[9] = 0
            S[10] = 0
            pc = 'iloop'
        if pc == 'iloop':
            S[11] = 0
            pc = 'jloop'
        i, j = S[10], S[11]
        if i != j and 3 * i + j + 1 != S[13]:
            if S[12] != 0 and S[4] >= S[12]:
                return S
            if S[i] >= S[5]:
                t = S[0:3]
                S[6:9] = t
                S[6 + i] = (t[i] - S[5]) & M32
                S[6 + j] = (t[j] + S[5]) & M32
                v = cost(xs, ws, ow, cx, cw, S[6:9])
                S[4] += 1
                if v < S[3]:
                    S[3] = v
                    S[0:3] = S[6:9]
                    S[9] = 1
                    S[13] = 3 * j + i + 1
        S[11] += 1
        if S[11] < 3:
            pc = 'jloop'
            continue
        S[10] += 1
        if S[10] < 3:
            pc = 'iloop'
            continue
        if S[9] != 0:
            pc = 'loop'
            continue
        S[5] >>= 1
        S[13] = 0
        pc = 'loop'


def unmix_pat2_ref(inputs, arg, out_len):
    if len(inputs) < N_IN:
        return [] if arg == 0 else None
    if out_len < OUT_MIN:
        return None
    return unit(inputs, inputs[N_IN - 14:N_IN], arg & 255)


def run_to_end(inputs_static, state, cap, max_units=1000):
    """units until the step is 0 -> (final state, number of units); inputs_static = the first 704 words"""
    n = 0
    while state[5] != 0 and n < max_units:
        state = unit(list(inputs_static) + list(state), state, cap)
        n += 1
    return state, n


def pack_static(bsig, csig, astep):
    """bsig: 3 lists of (position 0..255, weight) pairs of 64 points, csig: 64 (position, weight) pairs -> the first 704 input words.
    Basis weights should total 512 a pattern, mixture weights 512 (they are multiplied by astep here)."""
    pts = sorted(((x, w, 4 * k) for k, b in enumerate(bsig) for (x, w) in b), key=lambda p: p[0])     # stable: ties keep pattern order
    cs = sorted(csig, key=lambda p: p[0])
    return [p[0] for p in pts] + [p[1] for p in pts] + [p[2] for p in pts] + [c[0] for c in cs] + [c[1] * astep for c in cs]
