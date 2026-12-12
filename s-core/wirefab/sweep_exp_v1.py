#!/usr/bin/env python3
"""sweep_exp_v1.py - how big can a program be before whole-program search fails and chunking has to take over? (model only; ledger #1955)

A program is an XOR reduction tree: s sources, s-1 two-input compute cells (bottom-up pairs), one sink; n = 2 s nodes, n - 1 headers
(s = 2, 4, 8, 16, 32 gives n = 4, 8, 16, 32, 64; the 6-node (A+B)^C of the earlier runs is the same kind of thing). Sources and sink are PINNED
to free cells inside a window whose radius grows with the program (3 * sqrt(n)); the loader must choose the compute cells and the header order.
One program alone on an empty 63 x 63 single-layer grid, RTL rules (one try per header, sink on face 3), touching connected nodes skipped.
Methods: whole-random   all compute cells placed at once near their inputs, headers in random order, up to T dry runs
         whole-short    same placement, headers shortest first
         chunk-k        the program is taken apart: k compute cells (with the headers into them) at a time; each chunk gets up to 20 dry runs
                        (random placement near its inputs, random order inside the chunk) and is fixed before the next one starts; a failed chunk fails the program
Usage: python3 sweep_exp_v1.py [--seeds 12] [--sizes 2 4 8 16 32] [--T 40]"""
import argparse, math, os, random, time
from wirefab_v8 import SourceNode, SinkNode, FuncNode
from ratio_exp_v3 import xor_f, bits, val, NB
from flow_exp_v1 import LFab, free, near_free
here = os.path.dirname(os.path.abspath(__file__)); G = 63

def program(s):
    names = ['s%d' % i for i in range(s)]; edges = []; comps = []; cur = list(names); k = 0
    while len(cur) > 1:
        nxt = []
        for i in range(0, len(cur), 2):
            f = 'f%d' % k; k += 1; comps.append((f, cur[i], cur[i + 1])); edges += [(cur[i], f, 'a'), (cur[i + 1], f, 'b')]; nxt.append(f)
        cur = nxt
    edges.append((cur[0], 'S', 'a')); return names, comps, edges

comps_root = None
def set_root(c):
    global comps_root; comps_root = c

def program_near(names, pos):
    """Same XOR reduction, but the pairs are chosen by geometry: repeatedly pair the two closest items (a compute cell is represented by the middle of its two inputs)."""
    items = [(nm, pos[nm]) for nm in names]; comps = []; edges = []; k = 0
    def d(a, b):
        dq, dr = a[1][0] - b[1][0], a[1][1] - b[1][1]; return max(abs(dq), abs(dr), abs(dq + dr))
    while len(items) > 1:
        nxt = []; pool = list(items)
        while len(pool) > 1:
            a, b = min(((x, y) for i, x in enumerate(pool) for y in pool[i + 1:]), key=lambda p: d(*p)); pool.remove(a); pool.remove(b)
            f = 'f%d' % k; k += 1; comps.append((f, a[0], b[0])); edges += [(a[0], f, 'a'), (b[0], f, 'b')]
            nxt.append((f, ((a[1][0] + b[1][0]) / 2.0, (a[1][1] + b[1][1]) / 2.0)))
        items = nxt + pool
    edges.append((items[0][0], 'S', 'a')); return comps, edges

def pins(fab, rnd, s, R):
    for _ in range(200):
        cq, cr = rnd.randrange(R, G - R), rnd.randrange(R, G - R)
        cand = [(q, r) for q in range(cq - R, cq + R + 1) for r in range(cr - R, cr + R + 1) if fab.g.dist(fab.g.cell(q, r), fab.g.cell(cq, cr)) <= R and q >= 1]
        a = rnd.sample(cand, s + 1); S = a[-1]
        if (S[0] - 1, S[1]) not in a: return a[:-1], S
    raise RuntimeError

def place(fab, rnd, comps, pos, taken, S, upto=None):
    """Position every compute cell of `comps` near the middle of its inputs (the root also looks at S). pos is updated in place; None if a cell finds no room."""
    for f, a, b in comps:
        pts = [pos[a], pos[b]] + ([S] if f == comps_root[0] else [])
        c = (sum(p[0] for p in pts) / len(pts) + rnd.randint(-2, 2), sum(p[1] for p in pts) / len(pts) + rnd.randint(-2, 2))
        p = near_free(fab, c, taken, 5)
        if p is None: return False
        pos[f] = p; taken.add(p)
    return True

def attempt(fab, nodes, newc, edges, order, tag):
    """One dry run: add the new compute cells, set up the headers in `order`. Success keeps; failure undoes. Returns (ok, headers attempted)."""
    for name, cell in newc:
        if any(cell == nodes[x].cell for x in nodes): return False, 0
    made = []
    for name, cell in newc: nodes[name] = fab.add_node(FuncNode(cell, xor_f, name)); made.append(name)
    reqs = []; ok = True; nh = 0
    for i in order:
        s, d, p = edges[i]
        if nodes[d].cell in fab.g.nb[nodes[s].cell]: ok = False; break
        r = fab.add_edge(nodes[s], nodes[d], p, start=fab.t, group=tag); fab.active.append(r); reqs.append(r); nh += 1
        while r.state not in ('ready', 'gaveup') or r.clear: fab.step()
        if r.state == 'gaveup': ok = False; break
    if ok: return True, nh
    for r in reqs:
        if r.state == 'ready':
            for v in r.path: fab._release(v)
        r.state = 'gaveup'
    while fab.active or any(r.clear for r in reqs): fab.step()
    for name in made:
        n = nodes.pop(name); fab.is_node[n.cell] = False; fab.node_at.pop(n.cell, None); fab.nodes.remove(n)
    return False, nh

def one(s, method, seed, T, pair='rand', layers=1):
    rnd = random.Random(seed * 1000 + s); n = 2 * s; R = max(4, int(round(3 * math.sqrt(n))))
    fab = LFab(G, G, seed, layers); names, comps, edges = program(s)
    P, S = pins(fab, rnd, s, R); pos = {nm: P[i] for i, nm in enumerate(names)}; pos['S'] = S; nodes = {}
    if pair == 'near': comps, edges = program_near(names, pos)
    set_root(comps[-1])
    for nm in names: nodes[nm] = fab.add_node(SourceNode(fab.g.cell(*pos[nm]), [0], nm))
    nodes['S'] = fab.add_node(SinkNode(fab.g.cell(*S), 'S')); nodes['S'].port_face = {'a': 3}
    base = set(pos.values()) | {(S[0] - 1, S[1])}; t0 = time.time(); dry = hdr = 0; ok = True
    if method.startswith('whole'):
        ok = False
        for t in range(T):
            p2 = dict(pos); taken = set(base)
            if not place(fab, rnd, comps, p2, taken, S): dry += 1; continue
            order = list(range(len(edges)))
            if method == 'whole-random': rnd.shuffle(order)
            else: order.sort(key=lambda i: fab.g.dist(fab.g.cell(*p2[edges[i][0]]), fab.g.cell(*p2[edges[i][1]])))
            dry += 1; good, nh = attempt(fab, nodes, [(f, fab.g.cell(*p2[f])) for f, _, _ in comps], edges, order, 'w%d' % t); hdr += nh
            if good: ok = True; pos = p2; break
    else:
        k = int(method.split('-')[1]); taken = set(base)
        for ci in range(0, len(comps), k):
            ch = comps[ci:ci + k]; names_c = {f for f, _, _ in ch}; ce = [i for i, e in enumerate(edges) if e[1] in names_c or (e[1] == 'S' and e[0] in names_c)]
            good_c = False
            for t in range(20):
                p2 = dict(pos); tk = set(taken)
                if not place(fab, rnd, ch, p2, tk, S): dry += 1; continue
                order = list(ce); rnd.shuffle(order); dry += 1
                good, nh = attempt(fab, nodes, [(f, fab.g.cell(*p2[f])) for f, _, _ in ch], edges, order, 'c%d_%d' % (ci, t)); hdr += nh
                if good: good_c = True; pos = p2; taken = tk; break
            if not good_c: ok = False; break
    correct = None
    if ok:
        vals = [rnd.getrandbits(NB) for _ in names]
        for nm, v in zip(names, vals): nodes[nm].bits = bits(v, NB + 1); nodes[nm].i = 0
        fab.hold = False; fab.run(max_ticks=fab.t + 30000); x = 0
        for v in vals: x ^= v
        correct = val(nodes['S'].recv) == x
    return dict(ok=ok, dry=dry, hdr=hdr, wall=time.time() - t0, correct=correct)

def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--seeds", type=int, default=12); ap.add_argument("--sizes", type=int, nargs="*", default=[2, 4, 8, 16, 32]); ap.add_argument("--T", type=int, default=40); ap.add_argument("--pair", default="rand"); ap.add_argument("--layers", type=int, default=1); ap.add_argument("--tag", default="")
    ap.add_argument("--methods", nargs="*", default=['whole-random', 'whole-short', 'chunk-2', 'chunk-4']); x = ap.parse_args()
    out = ["program size sweep: XOR tree, pins within radius 3*sqrt(n), 63 x 63, %d layer(s), tree pairing %s, one program alone, %d seeds, whole-program up to %d dry runs, chunks up to 20 each; model only" % (x.layers, x.pair, x.seeds, x.T),
           "%-13s %-5s %-8s | programs loaded | streamed correct | dry runs per program | headers attempted | wall s" % ("method", "nodes", "headers")]
    for s in x.sizes:
        for m in x.methods:
            rs = [one(s, m, sd, x.T, x.pair, x.layers) for sd in range(x.seeds)]; n = len(rs)
            out.append("%-13s %-5d %-8d | %2d of %2d (%3.0f%%) | %2d              | %6.1f               | %7.0f           | %5.1f" % (
                m, 2 * s, 2 * s - 1, sum(r['ok'] for r in rs), n, 100.0 * sum(r['ok'] for r in rs) / n, sum(1 for r in rs if r['correct']), sum(r['dry'] for r in rs) / n, sum(r['hdr'] for r in rs) / n, sum(r['wall'] for r in rs) / n))
            print(out[-1], flush=True)
    open(os.path.join(here, "sweep_results_v1%s.txt" % x.tag), "w").write("\n".join(out) + "\n")
if __name__ == "__main__": main()
