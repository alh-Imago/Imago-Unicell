#!/usr/bin/env python3
"""ratio_exp_v3.py (v1 rerun on wirefab_v3: operand ports accept any face) - wires versus compute in the wire-by-data fabric (Python model, wirefab_v3).

k copies of the circuit (A + B) xor C (3 sources, 2 compute cells, 1 sink) are placed on one W x H grid; the nodes of
one circuit are put at random inside a window of hex-radius L, so small L = tight placement. Paths are requested one
after another (STAGGER ticks apart, as a single loader would). Per run: did every circuit finish with the right
answer, how many wire cells were locked in total, how many ticks setup and the whole run took.
Run: python3 ratio_exp_v1.py [W H] ; results in ratio_results_v3b.txt"""
import random, sys, statistics
from wirefab_v3 import Fabric, SourceNode, SinkNode, FuncNode

STAGGER = 20; NB = 16; NS = 12

def add_f(a, b, s): return a ^ b ^ s, (a & b) | (a & s) | (b & s)
def xor_f(a, b, s): return a ^ b, 0
def bits(x, n): return [(x >> i) & 1 for i in range(n)]
def val(b): return sum(v << i for i, v in enumerate(b))

def one_run(W, H, k, L, seed, oriented=False):
    rng = random.Random(seed)
    fab = Fabric(W, H, seed=seed, detect='quiet', max_attempts=400)
    g = fab.g; used = set(); circuits = []
    for _ in range(k):
        for _try in range(200):                       # find a window with 6 free cells
            centre = rng.randrange(g.n)
            cand = [c for c in range(g.n) if c not in used and g.dist(c, centre) <= L]
            if len(cand) >= 6: break
        else:
            return None                               # no room: counts as a placement failure
        cells = rng.sample(cand, 6); used.update(cells)
        if oriented:     # port-aware: the a-input comes from the north-west, the b-input from the south-west of its compute cell
            for _p in range(5000):
                rng.shuffle(cells); (qa, ra), (qb, rb), (qc, rc), (qd, rd), (qx, rx), (qo, ro) = [g.qr(c) for c in cells]
                if max(qa, qb) < qd < qx < qo and qc < qx and ra <= rd < rb and rd <= rx < rc:
                    break
            else:
                return None
        A, B, C = (rng.getrandbits(NB) for _ in range(3))
        nA = SourceNode(cells[0], bits(A, NB + 1), 'A'); nB = SourceNode(cells[1], bits(B, NB + 1), 'B')
        nC = SourceNode(cells[2], bits(C, NB + 1), 'C')
        nAdd = FuncNode(cells[3], add_f, 'ADD'); nX = FuncNode(cells[4], xor_f, 'XOR'); nO = SinkNode(cells[5], 'OUT')
        for n in (nA, nB, nC, nAdd, nX, nO): fab.add_node(n)
        circuits.append((nA, nB, nC, nAdd, nX, nO, ((A + B) ^ C)))
    i = 0
    for ci, (nA, nB, nC, nAdd, nX, nO, _) in enumerate(circuits):       # one setup group per circuit (a global group rolled every circuit back
        for s, d, p in ((nA, nAdd, 'a'), (nB, nAdd, 'b'), (nAdd, nX, 'a'), (nC, nX, 'b'), (nX, nO, 'a')):   # when any one was blocked: first sweep, #1940)
            fab.add_edge(s, d, p, start=i * STAGGER, group='c%d' % ci); i += 1
    fab.run(max_ticks=30000)
    done = all(r.state == 'done' for r in fab.reqs)
    ok = done and all(val(c[5].recv) == c[6] & ((1 << (NB + 1)) - 1) for c in circuits)
    wires = sum(len(r.path) for r in fab.reqs) if done else None
    setup = (max(r.t_locked for r in fab.reqs) - min(r.t_begin0 for r in fab.reqs) + 1) if done else None
    return dict(ok=ok, wires=wires, setup=setup, ticks=fab.t, attempts=sum(r.attempt for r in fab.reqs), edges=len(fab.reqs))

def main():
    out = []
    out.append("wirefab_v3 (operands may arrive on any face); circuit (A+B)^C = 3 sources, 2 compute cells, 1 sink, 5 paths; %d-bit words; %d seeds per row; random node placement inside a window of hex-radius L (all = anywhere)" % (NB, NS))
    out.append("noroom = the placement generator found no free window; failed = placed but the fabric did not finish correctly in 30,000 ticks")
    out.append("%-6s %3s %4s | %8s %7s %6s | %9s %9s %9s %9s %9s" % ("grid", "k", "L", "compute%", "ok", "failed", "wires/ck", "wires/cmp", "wire%grid", "setup", "attempts"))
    for (W, H) in ((12, 8), (24, 16)):
        N = W * H
        for L in (4, 6, 99):
            for k in (1, 2, 3, 4, 6, 8, 12, 16):
                if 6 * k > N * 0.6: continue
                res = [one_run(W, H, k, L, s) for s in range(NS)]
                noroom = sum(r is None for r in res); placed = [r for r in res if r]; good = [r for r in placed if r['ok']]
                row = "%-6s %3d %4s | %7.1f%% %3d/%-3d %6d |" % ("%dx%d" % (W, H), k, "all" if L == 99 else L, 100.0 * 2 * k / N, len(good), NS, len(placed) - len(good))
                if noroom: row += " (noroom %d)" % noroom
                if good:
                    m = lambda key: statistics.mean(r[key] for r in good)
                    row += " %9.1f %9.1f %8.1f%% %9.0f %9.1f" % (m('wires') / k, m('wires') / (2 * k), 100.0 * m('wires') / N, m('setup'), m('attempts') / m('edges'))
                out.append(row)
    txt = "\n".join(out); print(txt); open("ratio_results_v3b.txt", "w").write(txt + "\n")

if __name__ == "__main__": main()
