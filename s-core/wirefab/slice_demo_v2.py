#!/usr/bin/env python3
"""
slice_demo_v2.py - what a small slice of the wire-by-data fabric can compute.

A "slice" here is a small patch of hex cells (20 x 12). We place a few compute
cells and I/O pins, ask for the wires between them, let the fabric find and lock
the paths, stream bit-serial numbers through, and check every answer against
plain Python integer arithmetic. Run: python3 slice_demo_v2.py
"""
import random
import math
import colorsys
from wirefab_v2 import Fabric, SourceNode, SinkNode, FuncNode

W, H = 20, 12


def xor_f(a, b, s): return a ^ b, 0
def and_f(a, b, s): return a & b, 0
def add_f(a, b, s): return a ^ b ^ s, (a & b) | (a & s) | (b & s)   # state = carry
def oracc_f(a, b, s): o = s | a; return o, o                        # running OR


def to_bits(x, n): return [(x >> i) & 1 for i in range(n)]
def from_bits(b): return sum(v << i for i, v in enumerate(b))


STAGGER = 20   # ticks between successive path requests (see README: simultaneous requests detour)


def build(spec, seed=1, detect='quiet'):
    """spec: nodes {name: (kind, (q, r), args)}, edges [(src, dst, port)]"""
    fab = Fabric(W, H, seed=seed, detect=detect, max_attempts=400)
    nodes = {}
    for name, (kind, (q, r), a) in spec['nodes'].items():
        c = fab.g.cell(q, r)
        if kind == 'src':
            nodes[name] = SourceNode(c, a, name)
        elif kind == 'sink':
            nodes[name] = SinkNode(c, name)
        else:
            nodes[name] = FuncNode(c, a['fn'], name, state0=0, unary=a.get('unary', False))
        fab.add_node(nodes[name])
    for i, (s, d, p) in enumerate(spec['edges']):
        fab.add_edge(nodes[s], nodes[d], p, start=i * STAGGER, group='all')
    return fab, nodes


def stats(fab, nodes, sink):
    funcs = [n for n in nodes.values() if isinstance(n, FuncNode)]
    t0 = min(r.t_begin0 for r in fab.reqs)
    setup = max(r.t_locked for r in fab.reqs) - t0 + 1
    wires = sum(len(r.path) for r in fab.reqs)
    return dict(wires=wires, funcs=len(funcs), setup=setup,
                first=nodes[sink].t_first - t0, last=nodes[sink].t_last - t0,
                attempts=sum(r.attempt for r in fab.reqs), edges=len(fab.reqs))


# --- demo 1: one gate ------------------------------------------------------------
def demo_xor(n=32, seed=3):
    rng = random.Random(seed)
    A, B = rng.getrandbits(n), rng.getrandbits(n)
    spec = dict(nodes={'A': ('src', (1, 3), to_bits(A, n)), 'B': ('src', (1, 7), to_bits(B, n)),
                       'XOR': ('func', (8, 5), dict(fn=xor_f)), 'OUT': ('sink', (16, 5), None)},
                edges=[('A', 'XOR', 'a'), ('B', 'XOR', 'b'), ('XOR', 'OUT', 'a')])
    fab, nodes = build(spec, seed)
    fab.run(); fab.check_clean()
    got = from_bits(nodes['OUT'].recv)
    assert got == A ^ B
    return fab, nodes, stats(fab, nodes, 'OUT')


# --- demo 2: serial adder, any width --------------------------------------------------
def demo_add(n, seed=5):
    rng = random.Random(seed + n)
    A, B = rng.getrandbits(n), rng.getrandbits(n)
    spec = dict(nodes={'A': ('src', (1, 3), to_bits(A, n + 1)), 'B': ('src', (1, 7), to_bits(B, n + 1)),
                       'ADD': ('func', (8, 5), dict(fn=add_f)), 'SUM': ('sink', (16, 5), None)},
                edges=[('A', 'ADD', 'a'), ('B', 'ADD', 'b'), ('ADD', 'SUM', 'a')])
    fab, nodes = build(spec, seed)
    fab.run(); fab.check_clean()
    assert from_bits(nodes['SUM'].recv) == A + B, 'add wrong at width %d' % n
    return fab, nodes, stats(fab, nodes, 'SUM')


# --- demo 3: is (A + B) == C ?  three compute cells chained --------------------------------
def demo_equal(n, equal, seed=7):
    rng = random.Random(seed + n + equal)
    A, B = rng.getrandbits(n), rng.getrandbits(n)
    C = A + B
    if not equal:
        C ^= 1 << rng.randrange(n)
    m = n + 1
    spec = dict(nodes={'A': ('src', (1, 2), to_bits(A, m)), 'B': ('src', (1, 6), to_bits(B, m)),
                       'C': ('src', (7, 10), to_bits(C, m)),
                       'ADD': ('func', (5, 4), dict(fn=add_f)),
                       'XOR': ('func', (10, 6), dict(fn=xor_f)),
                       'ANY': ('func', (14, 6), dict(fn=oracc_f, unary=True)),
                       'FLAG': ('sink', (18, 6), None)},
                edges=[('A', 'ADD', 'a'), ('B', 'ADD', 'b'), ('ADD', 'XOR', 'a'),
                       ('C', 'XOR', 'b'), ('XOR', 'ANY', 'a'), ('ANY', 'FLAG', 'a')])
    fab, nodes = build(spec, seed)
    fab.run(); fab.check_clean()
    flag = nodes['FLAG'].recv[-1]            # running OR: last bit = "any difference"
    assert flag == (0 if equal else 1), 'equality check wrong'
    return fab, nodes, stats(fab, nodes, 'FLAG'), flag


# --- picture ---------------------------------------------------------------------------------
def draw(ax, fab, nodes, title):
    from matplotlib.patches import RegularPolygon
    lock, is_node, _ = fab.peak_snapshot
    for c in range(fab.g.n):
        q, r = fab.g.qr(c)
        x, y = math.sqrt(3) * (q + r / 2), 1.5 * r
        if lock[c] >= 0:
            col = colorsys.hsv_to_rgb((lock[c] * 0.381966) % 1.0, 0.6, 0.92)
        else:
            col = '#f4f4f4'
        if is_node[c]:
            col = '#222222'
        ax.add_patch(RegularPolygon((x, y), 6, radius=1.0, orientation=0, facecolor=col,
                                    edgecolor='#cccccc', lw=0.3))
    for nd in nodes.values():
        q, r = fab.g.qr(nd.cell)
        x, y = math.sqrt(3) * (q + r / 2), 1.5 * r
        ax.text(x, y, nd.name, color='white', fontsize=6.5, ha='center', va='center', weight='bold')
    ax.set_xlim(-1.5, math.sqrt(3) * (W + H / 2) + 1)
    ax.set_ylim(-1.5, 1.5 * H + 0.5)
    ax.set_aspect('equal'); ax.invert_yaxis(); ax.axis('off')
    ax.set_title(title, fontsize=9)


if __name__ == '__main__':
    out = []
    P = out.append
    P("Slice of compute: a %d x %d patch of hex cells (%d cells)\n" % (W, H, W * H))

    f1, n1, s1 = demo_xor()
    P("1. One XOR cell, 32-bit words: A xor B correct.")
    P("   cell config: output table %s" % FuncNode(0, xor_f).tables()[0])
    P("   used: %d wire cells + 1 compute cell; wires found and locked in %d ticks; "
      "answer complete %d ticks after the first request (%d placement attempts for 3 paths).\n" % (
          s1['wires'], s1['setup'], s1['last'], s1['attempts']))

    add = FuncNode(0, add_f)
    P("2. One serial-adder cell, any width. Config: sum table %s, carry table %s (16 bits)." % add.tables())
    P("   %6s %6s %6s %8s %8s %12s" % ('bits', 'wires', 'setup', '1st bit', 'done', 'ticks/bit streaming'))
    for n in (8, 32, 128, 256, 1024):
        f, nd, s = demo_add(n)
        P("   %6d %6d %6d %8d %8d %12.2f" % (n, s['wires'], s['setup'], s['first'], s['last'],
                                              (s['last'] - s['first']) / n))
    P("   Every sum checked against Python's integer addition. The adder cell and wires are the")
    P("   same at every width; only the stream is longer. Width is not a build parameter.\n")

    P("3. Is A + B == C ?  Three compute cells (adder, xor, running-OR) chained, 32-bit words.")
    for eq in (True, False):
        f3, n3, s3, flag = demo_equal(32, eq)
        P("   case %-9s flag=%d (correct). used %d wire cells + %d compute cells, %d paths; "
          "setup %d ticks, answer at tick %d; %d placement attempts for %d paths." % (
              'A+B==C' if eq else 'A+B!=C', flag, s3['wires'], s3['funcs'], s3['edges'],
              s3['setup'], s3['last'], s3['attempts'], s3['edges']))
    P("   Circuit assembled by the fabric from six requests, no netlist placed by hand beyond the")
    P("   positions of the compute cells and pins.")
    print('\n'.join(out))
    open('demo_results_v2.txt', 'w').write('\n'.join(out) + '\n')

    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    fa, na, _ = demo_add(32)
    fig, axs = plt.subplots(1, 3, figsize=(18, 5.2))
    draw(axs[0], f1, n1, 'XOR gate: two inputs, one output')
    draw(axs[1], fa, na, '32-bit serial adder (same cells add any width)')
    draw(axs[2], f3, n3, 'A+B == C ? adder -> xor -> running OR')
    fig.tight_layout(); fig.savefig('slice_demo_v2.png', dpi=100)
