#!/usr/bin/env python3
"""many_exp_v1.py - many 16-node programs on ONE grid, loaded one after another (model only; ledger #1958).

Each program is an XOR tree of 8 sources, 7 compute cells and a sink (15 headers), sources and sink pinned to free cells inside a radius-12 window
(grid already holds the earlier programs' locked paths); the loader chooses the compute cells and header order with a budget of 100 dry runs per program:
whole-short (all at once, shortest first) or bt-4-short (the back-tracking chunker of sweep_exp_v2.py, 4 compute cells at a time). Sources pair by
nearest neighbour. After all programs are loaded every one is streamed and its sink checked.
Grids: 63 x 63 one layer; 41 x 41 two layers (about the same estimated Kintex LUT, #1953); 63 x 63 two layers (twice the area, for reference).
Usage: python3 many_exp_v1.py --grid 63 --layers 1 [--k 30] [--seeds 3] [--tag X]"""
import argparse, os, random, time
from wirefab_v8 import SourceNode, SinkNode
from ratio_exp_v3 import bits, val, NB
from flow_exp_v1 import LFab, free
import sweep_exp_v1 as V
from sweep_exp_v2 import attempt2, undo
here = os.path.dirname(os.path.abspath(__file__)); S_ = 8; RAD = 12

def pins_free(fab, rnd, W, s):
    for _ in range(400):
        cq, cr = rnd.randrange(W), rnd.randrange(W)
        cand = [(q, r) for q in range(max(1, cq - RAD), min(W, cq + RAD + 1)) for r in range(max(0, cr - RAD), min(W, cr + RAD + 1))
                if fab.g.dist(fab.g.cell(q, r), fab.g.cell(cq, cr)) <= RAD and free(fab, fab.g.cell(q, r))]
        if len(cand) < 40: continue
        a = rnd.sample(cand, s + 1); S = a[-1]
        if (S[0] - 1, S[1]) not in a and free(fab, fab.g.cell(S[0] - 1, S[1])): return a[:-1], S
    return None

def load_program(fab, tag, W, rnd, method, B):
    got = pins_free(fab, rnd, W, S_)
    if got is None: return None, 0
    P, S = got; names = ['%s_s%d' % (tag, i) for i in range(S_)]; pos = {nm: P[i] for i, nm in enumerate(names)}; pos['S'] = S
    comps, edges = V.program_near(names, pos)
    ren = lambda x: x if x in names or x == 'S' else '%s_%s' % (tag, x)
    comps = [(ren(f), ren(a), ren(b)) for f, a, b in comps]; edges = [(ren(a), ren(b), p) for a, b, p in edges]; V.set_root(comps[-1])
    nodes = {}
    for nm in names: nodes[nm] = fab.add_node(SourceNode(fab.g.cell(*pos[nm]), [0], nm))
    nodes['S'] = fab.add_node(SinkNode(fab.g.cell(*S), 'S')); nodes['S'].port_face = {'a': 3}
    base = set(pos.values()) | {(S[0] - 1, S[1])}; dry = 0; ok = False
    if method == 'whole-short':
        for t in range(B):
            p2 = dict(pos); taken = set(base); dry += 1
            if not V.place(fab, rnd, comps, p2, taken, S): continue
            order = sorted(range(len(edges)), key=lambda i: fab.g.dist(fab.g.cell(*p2[edges[i][0]]), fab.g.cell(*p2[edges[i][1]])))
            good, nh, rq, mk = attempt2(fab, nodes, [(f, fab.g.cell(*p2[f])) for f, _, _ in comps], edges, order, '%s_w%d' % (tag, t))
            if good: ok = True; break
    else:
        k = 4; chunks = [comps[i:i + k] for i in range(0, len(comps), k)]; cedges = []
        for ch in chunks:
            nm = {f for f, _, _ in ch}; cedges.append([i for i, e in enumerate(edges) if e[1] in nm or (e[1] == 'S' and e[0] in nm)])
        stack = []; i = 0
        while i < len(chunks) and dry < B:
            pos0, taken0 = (stack[-1]['pos'], stack[-1]['taken']) if stack else (pos, set(base)); got_c = False
            for t in range(8):
                if dry >= B: break
                p2 = dict(pos0); tk = set(taken0); dry += 1
                if not V.place(fab, rnd, chunks[i], p2, tk, S): continue
                order = sorted(cedges[i], key=lambda j: fab.g.dist(fab.g.cell(*p2[edges[j][0]]), fab.g.cell(*p2[edges[j][1]])))
                good, nh, rq, mk = attempt2(fab, nodes, [(f, fab.g.cell(*p2[f])) for f, _, _ in chunks[i]], edges, order, '%s_c%d_%d' % (tag, i, dry))
                if good: stack.append(dict(pos=p2, taken=tk, reqs=rq, made=mk)); got_c = True; break
            if got_c: i += 1
            elif not stack: break
            else: e = stack.pop(); undo(fab, nodes, e['reqs'], e['made']); i -= 1
        ok = i == len(chunks)
    if not ok:                                        # take the program's pinned nodes out again
        for nm in list(nodes):
            n = nodes.pop(nm); fab.is_node[n.cell] = False; fab.node_at.pop(n.cell, None); fab.nodes.remove(n)
        return None, dry
    return (nodes, names), dry

def run(W, layers, method, seed, K, B=100):
    rnd = random.Random(seed); fab = LFab(W, W, seed, layers); progs = []; dry = 0; t0 = time.time(); asked = 0
    for i in range(K):
        p, d = load_program(fab, 'p%d' % i, W, rnd, method, B); dry += d; asked += 1
        if p: progs.append(p)
    locked = fab.nlock; vals = []
    for nodes, names in progs:
        v = [rnd.getrandbits(NB) for _ in names]; vals.append(v)
        for nm, x in zip(names, v): nodes[nm].bits = bits(x, NB + 1); nodes[nm].i = 0
    fab.hold = False; fab.run(max_ticks=fab.t + 40000); good = 0
    for (nodes, names), v in zip(progs, vals):
        x = 0
        for y in v: x ^= y
        good += val(nodes['S'].recv) == x
    return dict(loaded=len(progs), asked=asked, correct=good, dry=dry, locked=locked, wall=time.time() - t0)

def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--grid", type=int, default=63); ap.add_argument("--layers", type=int, default=1); ap.add_argument("--k", type=int, default=30)
    ap.add_argument("--seeds", type=int, default=3); ap.add_argument("--tag", default=""); ap.add_argument("--methods", nargs="*", default=['whole-short', 'bt-4-short']); x = ap.parse_args()
    out = ["many 16-node programs on one %d x %d grid, %d layer(s), %d asked per run, %d seeds, 100 dry runs per program; model only" % (x.grid, x.grid, x.layers, x.k, x.seeds),
           "%-12s | programs loaded (of asked) | streamed correct | dry runs per program | cells locked (virtual) | wall s per run" % "method"]
    for m in x.methods:
        rs = [run(x.grid, x.layers, m, s, x.k) for s in range(x.seeds)]; A = sum(r['asked'] for r in rs); L = sum(r['loaded'] for r in rs)
        out.append("%-12s | %3d of %3d (%4.1f%%)        | %3d              | %6.1f               | %6d                 | %6.0f" % (m, L, A, 100.0 * L / A, sum(r['correct'] for r in rs), sum(r['dry'] for r in rs) / A, sum(r['locked'] for r in rs) // len(rs), sum(r['wall'] for r in rs) / len(rs)))
        print(out[-1], flush=True)
    open(os.path.join(here, "many_results_v1_%d_L%d%s.txt" % (x.grid, x.layers, x.tag)), "w").write("\n".join(out) + "\n")
if __name__ == "__main__": main()
