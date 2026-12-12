#!/usr/bin/env python3
"""ratio_exp_v2.py - wires versus compute, using the layout that ran on the Tang as a template (wirefab_v2 model).

ratio_exp_v1.py placed nodes at random and mostly failed for a reason that is not about wire count: a compute cell
takes operand a on face 3 and b on face 4 (two stacked cells on its west side), so a path coming from the wrong side
crosses the other port's cell and the circuit blocks itself. Here the template is the hardware test's layout
(A(1,2) B(1,5) C(5,6) ADD(4,3) XOR(7,3) OUT(10,3)); k copies are tiled on a bigger grid with spacing (DX, DY), and
the copies' paths are requested one after another (STAGGER ticks apart). Run: python3 ratio_exp_v2.py"""
import random, statistics
from wirefab_v2 import Fabric, SourceNode, SinkNode, FuncNode
from ratio_exp_v1 import add_f, xor_f, bits, val, STAGGER, NB

TEMPLATE = dict(A=(1, 2), B=(1, 5), C=(5, 6), ADD=(4, 3), XOR=(7, 3), OUT=(10, 3))

def run(W, H, copies, seed):
    rng = random.Random(seed); fab = Fabric(W, H, seed=seed, detect='quiet', max_attempts=400); g = fab.g
    circ = []
    for (ox, oy) in copies:
        c = {k: g.cell(ox + q, oy + r) for k, (q, r) in TEMPLATE.items()}
        A, B, C = (rng.getrandbits(NB) for _ in range(3))
        nodes = dict(A=SourceNode(c['A'], bits(A, NB + 1), 'A'), B=SourceNode(c['B'], bits(B, NB + 1), 'B'),
                     C=SourceNode(c['C'], bits(C, NB + 1), 'C'), ADD=FuncNode(c['ADD'], add_f, 'ADD'),
                     XOR=FuncNode(c['XOR'], xor_f, 'XOR'), OUT=SinkNode(c['OUT'], 'OUT'))
        for n in nodes.values(): fab.add_node(n)
        circ.append((nodes, (A + B) ^ C))
    i = 0
    for nodes, _ in circ:
        for s, d, p in (('A', 'ADD', 'a'), ('B', 'ADD', 'b'), ('ADD', 'XOR', 'a'), ('C', 'XOR', 'b'), ('XOR', 'OUT', 'a')):
            fab.add_edge(nodes[s], nodes[d], p, start=i * STAGGER, group='all'); i += 1
    fab.run(max_ticks=60000)
    done = all(r.state == 'done' for r in fab.reqs)
    ok = done and all(val(n['OUT'].recv) == e & ((1 << (NB + 1)) - 1) for n, e in circ)
    if not ok: return None
    return dict(wires=sum(len(r.path) for r in fab.reqs), setup=max(r.t_locked for r in fab.reqs) - min(r.t_begin0 for r in fab.reqs) + 1,
                attempts=sum(r.attempt for r in fab.reqs) / len(fab.reqs))

def tile(cols, rows, dx, dy): return [(c * dx, r * dy) for r in range(rows) for c in range(cols)]

def main(NS=10):
    out = ["template = hardware test layout (3 sources, 2 compute cells, 1 sink, 10 x 5 cells); %d-bit words; %d seeds per row" % (NB, NS),
           "%-7s %-10s %3s %9s | %5s %9s %9s %9s %9s" % ("grid", "tiles", "k", "compute%", "ok", "wires/ck", "wire%grid", "setup", "attempts")]
    cfgs = []
    for cols in (1, 2):
        for rows in (1, 2, 4):
            for (dx, dy) in ((12, 8), (12, 6), (12, 5), (11, 5), (10, 5), (12, 4), (10, 4)):
                if cols * rows > 1 or (dx, dy) == (12, 8): cfgs.append((cols, rows, dx, dy))
    for (cols, rows, dx, dy) in cfgs:
        W = (cols - 1) * dx + 11; H = (rows - 1) * dy + 7
        cp = tile(cols, rows, dx, dy); k = len(cp)
        try: res = [run(W, H, cp, s) for s in range(NS)]
        except AssertionError: res = [None] * NS                      # two nodes on one cell: layout overlaps
        good = [r for r in res if r]
        row = "%-7s %-10s %3d %8.1f%% | %2d/%-2d " % ("%dx%d" % (W, H), "%dx%d@%d,%d" % (cols, rows, dx, dy), k, 100.0 * 2 * k / (W * H), len(good), NS)
        if good:
            m = lambda key: statistics.mean(r[key] for r in good)
            row += "%9.1f %8.1f%% %9.0f %9.1f" % (m('wires') / k, 100.0 * m('wires') / (W * H), m('setup'), m('attempts'))
        out.append(row)
    txt = "\n".join(out); print(txt); open("ratio_results_v2.txt", "w").write(txt + "\n")

if __name__ == "__main__": main()
