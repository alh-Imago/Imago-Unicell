#!/usr/bin/env python3
"""ratio_exp_v1.py - wires versus compute in the wire-by-data fabric (Python model, wirefab_v2).

k copies of the circuit (A + B) xor C (3 sources, 2 compute cells, 1 sink) are placed on one W x H grid; the nodes of
one circuit are put at random inside a window of hex-radius L, so small L = tight placement. Paths are requested one
after another (STAGGER ticks apart, as a single loader would). Per run: did every circuit finish with the right
answer, how many wire cells were locked in total, how many ticks setup and the whole run took.
Run: python3 ratio_exp_v1.py [W H] ; results in ratio_results_v1.txt"""
import random, sys, statistics
from wirefab_v2 import Fabric, SourceNode, SinkNode, FuncNode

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
    for nA, nB, nC, nAdd, nX, nO, _ in circuits:
        for s, d, p in ((nA, nAdd, 'a'), (nB, nAdd, 'b'), (nAdd, nX, 'a'), (nC, nX, 'b'), (nX, nO, 'a')):
            fab.add_edge(s, d, p, start=i * STAGGER, group='all'); i += 1
    fab.run(max_ticks=60000)
    done = all(r.state == 'done' for r in fab.reqs)
    ok = done and all(val(c[5].recv) == c[6] & ((1 << (NB + 1)) - 1) for c in circuits)
    wires = sum(len(r.path) for r in fab.reqs) if done else None
    setup = (max(r.t_locked for r in fab.reqs) - min(r.t_begin0 for r in fab.reqs) + 1) if done else None
    return dict(ok=ok, wires=wires, setup=setup, ticks=fab.t, attempts=sum(r.attempt for r in fab.reqs), edges=len(fab.reqs))

def main():
    W, H = (int(sys.argv[1]), int(sys.argv[2])) if len(sys.argv) > 2 else (12, 8)
    N = W * H; out = []
    out.append("grid %dx%d = %d cells; circuit = (A+B)^C: 3 sources, 2 compute cells, 1 sink, 5 paths; %d-bit words; %d seeds per row" % (W, H, N, NB, NS))
    out.append("%3s %4s | %7s %9s | %8s %9s %9s %9s %8s" % ("k", "L", "ok", "compute%", "wires/ck", "wire%grid", "wires/cmp", "setup", "attempts"))
    for mode in (False, True):
      out.append("placement: %s" % ("oriented (sources west, compute middle, sink east)" if mode else "random roles inside the window"))
      for L in ((99,) if not mode else (5, 8, 99)):
        for k in ((1, 2) if not mode else (1, 2, 3, 4, 6, 8)):
            if 6 * k > N: continue
            res = [one_run(W, H, k, L, s, mode) for s in range(NS)]
            good = [r for r in res if r and r['ok']]
            if not good:
                out.append("%3d %4s | %7s %8.1f%% | no successful run" % (k, "all" if L == 99 else L, "0/%d" % NS, 100.0 * 2 * k / N)); continue
            m = lambda key: statistics.mean(r[key] for r in good)
            out.append("%3d %4s | %5d/%d %8.1f%% | %8.1f %8.1f%% %9.1f %9.0f %8.1f" % (
                k, "all" if L == 99 else L, len(good), NS, 100.0 * 2 * k / N, m('wires') / k, 100.0 * m('wires') / N, m('wires') / (2 * k), m('setup'), m('attempts') / m('edges') ))
    txt = "\n".join(out); print(txt); open("ratio_results_v1.txt", "w").write(txt + "\n")

if __name__ == "__main__": main()
