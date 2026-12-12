#!/usr/bin/env python3
"""sweep_exp_v2.py - the chunker with BACK-TRACKING (model only; ledger #1956). Same programs, pins and rules as sweep_exp_v1.py.

chunk-k      (v1) k compute cells at a time, 20 dry runs each, no way back.
bt-k         the same, but when a chunk finds no route in 8 dry runs the PREVIOUS chunk is taken out again (its paths released, its cells freed) and
             placed anew, then the failed chunk is retried; depth first, total budget B dry runs (default 200) for the whole program.
bt-k-short   as bt-k, headers inside a chunk shortest first instead of random.
whole-short  (v1) all compute cells at once, shortest first; given the same budget B for a fair comparison.
Usage: python3 sweep_exp_v2.py [--seeds 12] [--sizes 8 16 32] [--B 200] [--pair near|rand] [--layers 1|2] [--tag X]"""
import argparse, math, os, random, time
from wirefab_v8 import SourceNode, SinkNode, FuncNode
from ratio_exp_v3 import xor_f, bits, val, NB
from flow_exp_v1 import LFab, near_free
import sweep_exp_v1 as V
here = os.path.dirname(os.path.abspath(__file__))

def attempt2(fab, nodes, newc, edges, order, tag):
    """As V.attempt, but a success returns what is needed to undo it later: (ok, headers attempted, reqs, names)."""
    for name, cell in newc:
        if any(cell == nodes[x].cell for x in nodes): return False, 0, [], []
    made = []
    for name, cell in newc: nodes[name] = fab.add_node(FuncNode(cell, xor_f, name)); made.append(name)
    reqs = []; ok = True; nh = 0
    for i in order:
        s, d, p = edges[i]
        if nodes[d].cell in fab.g.nb[nodes[s].cell]: ok = False; break
        r = fab.add_edge(nodes[s], nodes[d], p, start=fab.t, group=tag); fab.active.append(r); reqs.append(r); nh += 1
        while r.state not in ('ready', 'gaveup') or r.clear: fab.step()
        if r.state == 'gaveup': ok = False; break
    if ok: return True, nh, reqs, made
    undo(fab, nodes, reqs, made); return False, nh, [], []

def undo(fab, nodes, reqs, made):
    for r in reqs:
        if r.state == 'ready':
            for v in r.path: fab._release(v)
        r.state = 'gaveup'
    while fab.active or any(r.clear for r in reqs): fab.step()
    for name in made:
        n = nodes.pop(name); fab.is_node[n.cell] = False; fab.node_at.pop(n.cell, None); fab.nodes.remove(n)

def one(s, method, seed, B, pair, layers):
    rnd = random.Random(seed * 1000 + s); n = 2 * s; R = max(4, int(round(3 * math.sqrt(n))))
    fab = LFab(V.G, V.G, seed, layers); names, comps, edges = V.program(s)
    P, S = V.pins(fab, rnd, s, R); pos = {nm: P[i] for i, nm in enumerate(names)}; pos['S'] = S; nodes = {}
    if pair == 'near': comps, edges = V.program_near(names, pos)
    V.set_root(comps[-1])
    for nm in names: nodes[nm] = fab.add_node(SourceNode(fab.g.cell(*pos[nm]), [0], nm))
    nodes['S'] = fab.add_node(SinkNode(fab.g.cell(*S), 'S')); nodes['S'].port_face = {'a': 3}
    base = set(pos.values()) | {(S[0] - 1, S[1])}; t0 = time.time(); dry = hdr = 0; ok = False; pops = 0
    if method == 'whole-short':
        for t in range(B):
            p2 = dict(pos); taken = set(base)
            if not V.place(fab, rnd, comps, p2, taken, S): dry += 1; continue
            order = sorted(range(len(edges)), key=lambda i: fab.g.dist(fab.g.cell(*p2[edges[i][0]]), fab.g.cell(*p2[edges[i][1]]))); dry += 1
            good, nh, rq, mk = attempt2(fab, nodes, [(f, fab.g.cell(*p2[f])) for f, _, _ in comps], edges, order, 'w%d' % t); hdr += nh
            if good: ok = True; break
    else:
        k = int(method.split('-')[1]); short = method.endswith('short'); chunks = [comps[i:i + k] for i in range(0, len(comps), k)]; cedges = []
        for ch in chunks:
            nm = {f for f, _, _ in ch}; cedges.append([i for i, e in enumerate(edges) if e[1] in nm or (e[1] == 'S' and e[0] in nm)])
        stack = []; i = 0
        while i < len(chunks) and dry < B:
            pos0, taken0 = (stack[-1]['pos'], stack[-1]['taken']) if stack else (pos, set(base)); got = False
            for t in range(20 if method.startswith('chunk') else 8):
                if dry >= B: break
                p2 = dict(pos0); tk = set(taken0); dry += 1
                if not V.place(fab, rnd, chunks[i], p2, tk, S): continue
                order = list(cedges[i])
                if short: order.sort(key=lambda j: fab.g.dist(fab.g.cell(*p2[edges[j][0]]), fab.g.cell(*p2[edges[j][1]])))
                else: rnd.shuffle(order)
                good, nh, rq, mk = attempt2(fab, nodes, [(f, fab.g.cell(*p2[f])) for f, _, _ in chunks[i]], edges, order, 'c%d_%d' % (i, dry)); hdr += nh
                if good: stack.append(dict(pos=p2, taken=tk, reqs=rq, made=mk)); got = True; break
            if got: i += 1
            elif method.startswith('chunk') or not stack: break
            else: e = stack.pop(); undo(fab, nodes, e['reqs'], e['made']); i -= 1; pops += 1
        ok = i == len(chunks)
    correct = None
    if ok:
        vals = [rnd.getrandbits(NB) for _ in names]
        for nm, v in zip(names, vals): nodes[nm].bits = bits(v, NB + 1); nodes[nm].i = 0
        fab.hold = False; fab.run(max_ticks=fab.t + 30000); x = 0
        for v in vals: x ^= v
        correct = val(nodes['S'].recv) == x
    return dict(ok=ok, dry=dry, hdr=hdr, pops=pops, wall=time.time() - t0, correct=correct)

def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--seeds", type=int, default=12); ap.add_argument("--sizes", type=int, nargs="*", default=[8, 16, 32]); ap.add_argument("--B", type=int, default=200)
    ap.add_argument("--pair", default="near"); ap.add_argument("--layers", type=int, default=1); ap.add_argument("--tag", default="")
    ap.add_argument("--methods", nargs="*", default=['whole-short', 'chunk-2', 'bt-2', 'bt-2-short', 'bt-4', 'bt-4-short']); x = ap.parse_args()
    out = ["backtracking chunker: XOR tree, pins within radius 3*sqrt(n), 63 x 63, %d layer(s), pairing %s, one program alone, %d seeds, whole-program / backtracking budget %d dry runs, chunk-k (no way back) 20 per chunk; model only" % (x.layers, x.pair, x.seeds, x.B),
           "%-12s %-5s | programs loaded | streamed correct | dry runs | chunk take-outs | wall s" % ("method", "nodes")]
    for s in x.sizes:
        for m in x.methods:
            rs = [one(s, m, sd, x.B, x.pair, x.layers) for sd in range(x.seeds)]; n = len(rs)
            out.append("%-12s %-5d | %2d of %2d (%3.0f%%) | %2d              | %6.1f   | %6.1f          | %5.1f" % (
                m, 2 * s, sum(r['ok'] for r in rs), n, 100.0 * sum(r['ok'] for r in rs) / n, sum(1 for r in rs if r['correct']), sum(r['dry'] for r in rs) / n, sum(r['pops'] for r in rs) / n, sum(r['wall'] for r in rs) / n))
            print(out[-1], flush=True)
    open(os.path.join(here, "sweep_results_v2%s.txt" % x.tag), "w").write("\n".join(out) + "\n")
if __name__ == "__main__": main()
