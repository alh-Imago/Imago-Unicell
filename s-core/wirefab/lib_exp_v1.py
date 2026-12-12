#!/usr/bin/env python3
"""lib_exp_v1.py - does a library that GROWS from its own successes help when circuit shapes recur? (model only; ledger #1957)

Circuits (A+B)^C arrive one by one on a 40 x 40 single-layer grid (as flow_exp_v1.py). Their pinned nodes A, B, C, S come from a FAMILY of M
distinct pin shapes (offsets between the four pins), each placed at a random free spot; M = 1, 5, 20, or "new" (every circuit a fresh random shape).
search : the pre-loader tries up to 40 candidates (F1, F2, order) as dry runs
lib    : the library starts EMPTY; every success is stored (pin shape, where F1 and F2 went relative to A, the order that worked). For a new circuit
         the stored shapes are ranked by Aether's web_score over the pair features of the four pinned nodes; the top three are tried (moved so A
         coincides, their stored order), then plain search. This is the "more entries, better answer" effect: the longer it runs the more it has.
Reported: circuits loaded, dry runs per circuit, how often the library's first try succeeded, dry runs in the first and last third of the circuits.
Not tested: rotated or mirrored recurrences. Usage: python3 lib_exp_v1.py [--k 60] [--seeds 3]"""
import argparse, os, random
from flow_exp_v1 import LFab, try_circuit, near_free, free, sink_ok, ok_nodes, ORD
from solution_library_v1 import features, key, web_score
from compare_model_v2 import EDGES
here = os.path.dirname(os.path.abspath(__file__)); W = 40

def rel_shape(rnd):
    while True:
        cand = [(dq, dr) for dq in range(-8, 9) for dr in range(-8, 9) if max(abs(dq), abs(dr), abs(dq + dr)) <= 8]
        a = rnd.sample(cand, 4)
        if (a[3][0] - 1, a[3][1]) not in a: return a

def place_shape(fab, rnd, shape):
    for _ in range(300):
        q0, r0 = rnd.randrange(W), rnd.randrange(W); P = [(q0 + dq, r0 + dr) for dq, dr in shape]
        if all(0 <= q < W and 0 <= r < W and free(fab, fab.g.cell(q, r)) for q, r in P) and sink_ok(fab, P[3]): return dict(zip('ABCS', P))
    return None

def feats4(pins):
    return [key(f) for f in features({**pins, 'F1': pins['A'], 'F2': pins['A']}) if all(n in 'ABCS' for n in f[0].split('>'))]

def rank(lib, pins):
    q = feats4(pins); res = []
    for e in lib:
        web = {k: [1, 0] for k in e['feats']}; res.append((web_score(web, q, 24), e))
    res.sort(key=lambda x: -x[0]); return [e for _, e in res]

def load(fab, pins, method, rnd, lib, tag, T=40):
    trials = 0; first_hit = None; taken = set(pins.values()) | {(pins['S'][0] - 1, pins['S'][1])}
    mid = [sum(pins[k][i] for k in 'ABCS') / 4.0 for i in (0, 1)]
    def attempt(F1, F2, order, from_lib):
        nonlocal trials, first_hit
        if F1 is None or F2 is None or F1 == F2: return None
        cells = [pins[k] for k in 'ABCS'] + [F1, F2]
        if not ok_nodes(fab, cells): return None
        P = {**pins, 'F1': F1, 'F2': F2}
        if any(fab.g.cell(*P[b]) in fab.g.nb[fab.g.cell(*P[a])] for a, b in ((EDGES[i][0], EDGES[i][1]) for i in range(5))): return None
        trials += 1
        ok, circ = try_circuit(fab, P, order, '%s_%d' % (tag, trials))
        if from_lib and first_hit is None: first_hit = ok
        return P if ok else None
    if method == 'lib':
        for e in rank(lib, pins)[:3]:
            dq, dr = pins['A'][0] - e['A'][0], pins['A'][1] - e['A'][1]
            P = attempt((e['F1'][0] + dq, e['F1'][1] + dr), (e['F2'][0] + dq, e['F2'][1] + dr), e['order'], True)
            if P: break
        else: P = None
    else: P = None
    while P is None and trials < T:
        F1 = near_free(fab, (mid[0] + rnd.randint(-3, 3), mid[1] + rnd.randint(-3, 3)), taken, 4)
        F2 = near_free(fab, (mid[0] + rnd.randint(-3, 3), mid[1] + rnd.randint(-3, 3)), taken | ({F1} if F1 else set()), 4)
        o = rnd.choice(ORD); P = attempt(F1, F2, o, False)
        if F1 is None or F2 is None: trials += 1
    if P and method == 'lib':
        order = None
    return P, trials, first_hit

def run(M, method, seed, K):
    rnd = random.Random(seed); fab = LFab(W, W, seed); fam = [rel_shape(rnd) for _ in range(M)] if M else None; lib = []; got = []; tr = []; hits = []
    for i in range(K):
        shape = rnd.choice(fam) if fam else rel_shape(rnd); pins = place_shape(fab, rnd, shape)
        if pins is None: continue
        # remember the order that worked: try_circuit takes it from us, so draw it here and let load() return it through the circuit cells
        P, n, fh = load2(fab, pins, method, rnd, lib, 'c%d' % i)
        tr.append(n); got.append(P is not None)
        if fh is not None: hits.append(fh)
    third = max(1, len(tr) // 3)
    return dict(loaded=sum(got), asked=len(tr), dry=sum(tr), dry_ok=sum(n for n, g in zip(tr, got) if g), first=sum(tr[:third]) / third, last=sum(tr[-third:]) / third, hits=sum(hits), hit_n=len(hits))

def load2(fab, pins, method, rnd, lib, tag, T=40):
    """load() plus storing the successful solution (shape features, F offsets, the order) into lib."""
    import flow_exp_v1 as F
    holder = {}
    orig = F.try_circuit
    # wrap the module-level try_circuit used by load(): record the order that succeeds
    def spy(fab_, P, order, tg):
        ok, circ = orig(fab_, P, order, tg)
        if ok: holder['order'] = order
        return ok, circ
    globals()['try_circuit'] = spy
    try: P, n, fh = load(fab, pins, method, rnd, lib, tag, T)
    finally: globals()['try_circuit'] = orig
    if P and method == 'lib':
        lib.append(dict(A=P['A'], F1=P['F1'], F2=P['F2'], order=holder['order'], feats=feats4(pins)))
    return P, n, fh

def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--k", type=int, default=60); ap.add_argument("--seeds", type=int, default=3); x = ap.parse_args()
    out = ["recurring shapes, library grown online; 40 x 40 one layer, %d circuits asked per run, %d seeds, search up to 40 dry runs; model only" % (x.k, x.seeds),
           "%-9s %-6s | loaded (of asked) | dry runs per circuit (loaded ones only) | first third -> last third | library first try succeeded" % ("shapes M", "method")]
    for M in (1, 5, 20, 0):
        for m in ('search', 'lib'):
            rs = [run(M, m, s, x.k) for s in range(x.seeds)]; A = sum(r['asked'] for r in rs); L = sum(r['loaded'] for r in rs)
            out.append("%-9s %-6s | %3d of %3d (%4.1f%%) | %6.1f               | %5.1f -> %5.1f             | %s" % (
                "new" if M == 0 else M, m, L, A, 100.0 * L / A, sum(r['dry_ok'] for r in rs) / max(1, L), sum(r['first'] for r in rs) / len(rs), sum(r['last'] for r in rs) / len(rs),
                "%d of %d" % (sum(r['hits'] for r in rs), sum(r['hit_n'] for r in rs)) if m == 'lib' else "-"))
            print(out[-1], flush=True)
    open(os.path.join(here, "lib_results_v1_k%d.txt" % x.k), "w").write("\n".join(out) + "\n")
if __name__ == "__main__": main()
