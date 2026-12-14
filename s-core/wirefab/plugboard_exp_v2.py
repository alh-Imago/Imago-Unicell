#!/usr/bin/env python3
"""plugboard_exp_v2.py (ledger #2003, MODEL ONLY): the plugboard as Alan described it (14 Dec 2026, 21:55): N inputs on one side of the grid, the same number of outputs on the opposite side.
  test A  every input to every output on its own, on an empty grid (input 1 to output 1, 2, ... N, then input 2, ...): which routes exist, how many clocks to set up, how long the path is
  test B  several connections at once: m random inputs to m different outputs (m = 2 .. N, N = a full permutation), set up in random order and held, one try each: how many are refused by the fabric
  test C  addressing with a USAGE MONITOR: requests "input i now needs output k" arrive over time (an input that is already connected is re-addressed: its old route is released first). The monitor keeps one busy flag per output and per input; a request whose target is occupied is refused WITHOUT trying the fabric and queued; a request the fabric cannot route (blocked) is queued too; every release retries the queue in order. Reported: served first time, served after waiting, refusals by reason, waits.
Model wirefab_v8 (two path layers = the two banks of the card cell, assumed), a sink accepts any face, one try per header. Usage: python3 plugboard_exp_v2.py [--n 8] [--h 10] [--layers 2] [--seeds 40] [--ticks 300]"""
import argparse, random, statistics
from collections import deque
from plugboard_exp_v1 import LFab
from wirefab_v8 import SourceNode, SinkNode

class Board:
    def __init__(self, n, H, layers, seed, W=None, reserve=False):
        self.n, self.H = n, H; self.W = W or 2 * n; self.fab = LFab(self.W, H, seed, layers); self.conn = {}   # input index -> (output index, request, source node, sink node)
        self.ins = [(2 * i, 0) for i in range(n)]; self.outs = [(2 * j + 1, H - 1) for j in range(n)]    # opposite sides, outputs shifted by one cell
        self.reserve = reserve; self.sn = {}; self.dn = {}
        if reserve:      # every pin is a standing source / sink cell from the start: held paths cannot run through a pin cell
            for i, a in enumerate(self.ins): self.sn[i] = self.fab.add_node(SourceNode(self.fab.g.cell(*a), [0], 'i%d' % i))
            for j, b in enumerate(self.outs): self.dn[j] = self.fab.add_node(SinkNode(self.fab.g.cell(*b), 'o%d' % j))
    def pin_busy(self, pin):
        c = self.fab.g.cell(*pin); return self.fab.lock[c] != -1 or self.fab.is_node[c]
    def connect(self, i, j):
        """one try on the fabric; returns (ok, clocks, path length, why). why: 'pin' = a pin cell is in use by a held path, 'blocked' = no route"""
        a, b = self.ins[i], self.outs[j]
        f = self.fab
        if self.reserve: s, d = self.sn[i], self.dn[j]
        else:
            if self.pin_busy(a) or self.pin_busy(b): return False, 0, 0, 'pin'
            s = f.add_node(SourceNode(f.g.cell(*a), [0], 'i%d' % i)); d = f.add_node(SinkNode(f.g.cell(*b), 'o%d' % j))
        t0 = f.t; r = f.add_edge(s, d, 'a', start=f.t, group='c'); f.active.append(r)
        while r.state not in ('ready', 'gaveup') or r.clear: f.step()
        if r.state == 'ready': self.conn[i] = (j, r, s, d); return True, f.t - t0, len(r.path), ''
        while f.active: f.step()
        if not self.reserve:
            for n in (s, d): f.is_node[n.cell] = False; f.node_at.pop(n.cell, None); f.nodes.remove(n)
        return False, f.t - t0, 0, 'blocked'
    def release(self, i):
        j, r, s, d = self.conn.pop(i); f = self.fab
        for v in r.path: f._release(v)
        r.state = 'gaveup'
        while f.active: f.step()
        if not self.reserve:
            for n in (s, d): f.is_node[n.cell] = False; f.node_at.pop(n.cell, None); f.nodes.remove(n)

def test_a(n, H, layers, reserve=False):
    ok = 0; clk = []; ln = []; fails = []
    print("test A: input i to output j on an empty %d x %d grid (%d inputs on the top row, %d outputs on the bottom row), setup clocks / path cells:" % (2 * n, H, n, n))
    for i in range(n):
        row = []
        for j in range(n):
            b = Board(n, H, layers, 1, reserve=reserve); r = b.connect(i, j)
            if r[0]: ok += 1; clk.append(r[1]); ln.append(r[2]); row.append("%d/%d" % (r[1], r[2]))
            else: fails.append((i + 1, j + 1, r[3])); row.append("--")
        print("  in %d: " % (i + 1) + " ".join("%6s" % x for x in row))
    print("  %d of %d routes exist; setup clocks %d to %d (mean %.0f); path %d to %d cells; refused: %s" % (ok, n * n, min(clk), max(clk), statistics.mean(clk), min(ln), max(ln), fails or "none"))

def test_b(n, H, layers, seeds, reserve=False):
    print("test B: m connections at once (random distinct inputs to distinct outputs, random order, held, one try), %d seeds:" % seeds)
    for m in range(2, n + 1):
        got = []; why = {'pin': 0, 'blocked': 0}
        for s in range(seeds):
            rnd = random.Random(500 + s); b = Board(n, H, layers, s, reserve=reserve); ins = rnd.sample(range(n), m); outs = rnd.sample(range(n), m); k = 0
            for i, j in zip(ins, outs):
                r = b.connect(i, j)
                if r[0]: k += 1
                else: why[r[3]] += 1
            got.append(k)
        print("  m = %d: %.2f of %d held (min %d); refused by the fabric: %d blocked path, %d pin cell in use" % (m, statistics.mean(got), m, min(got), why['blocked'], why['pin']))

def test_c(n, H, layers, seeds, ticks, reserve=False):
    tot = dict(req=0, first=0, later=0, mon=0, blocked=0, pin=0, left=0); waits = []; setup = []; maxc = 0
    for s in range(seeds):
        rnd = random.Random(900 + s); b = Board(n, H, layers, s, reserve=reserve); queue = deque(); out_busy = {}; life = {}   # output -> input holding it; input -> release tick
        def try_serve(i, j, t, first):
            if j in out_busy: tot['mon'] += 1; return False          # monitor: target occupied, refused without trying the fabric
            if i in b.conn: b.release(i); out_busy = {k: v for k, v in out_busy.items() if v != i} if False else None
            return None
        # state kept simply: out_busy maps output -> input
        out_busy = {}
        def free_input(i):
            j = b.conn[i][0]; b.release(i); out_busy.pop(j, None); life.pop(i, None)
        def serve(i, j, t, req_t, first):
            """returns True when served, False when refused (the caller queues it)"""
            if j in out_busy and out_busy[j] != i: tot['mon'] += 1; return False
            if i in b.conn:
                if b.conn[i][0] == j: return True                    # already connected there
                free_input(i)                                          # re-address: the old route goes first
            r = b.connect(i, j)
            if not r[0]: tot[r[3]] += 1; return False
            out_busy[j] = i; life[i] = t + rnd.randint(3, 10); setup.append(r[1]); waits.append(t - req_t); tot['first' if first else 'later'] += 1; return True
        for t in range(ticks):
            for i in [i for i, e in list(life.items()) if e <= t]:      # connections end by themselves
                free_input(i)
            q2 = deque()
            while queue:                                                # retry what is waiting, in order
                i, j, rt = queue.popleft()
                if not serve(i, j, t, rt, False): q2.append((i, j, rt))
            queue = q2
            if rnd.random() < 0.7:                                      # a new request: input i now needs output j (an input already connected is re-addressed)
                i, j = rnd.randrange(n), rnd.randrange(n); tot['req'] += 1
                if any(x[0] == i for x in queue): continue              # that input is already waiting
                if not serve(i, j, t, t, True): queue.append((i, j, t))
            maxc = max(maxc, len(b.conn))
        tot['left'] += len(queue)
    print("test C: usage monitor with queue and retry, %d seeds x %d ticks, a connection lasts 3 to 10 ticks, new request in 7 of 10 ticks:" % (seeds, ticks))
    print("  requests %d: served at once %d, served after waiting %d, still waiting at the end %d" % (tot['req'], tot['first'], tot['later'], tot['left']))
    print("  refusals (counted every time a request was turned away): by the monitor, target occupied %d; fabric, no route %d; fabric, pin cell in use %d" % (tot['mon'], tot['blocked'], tot['pin']))
    print("  wait before being served: mean %.2f ticks, max %d; setup %.0f clocks mean; most connections held at once %d" % (statistics.mean(waits), max(waits), statistics.mean(setup), maxc))

if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument('--n', type=int, default=8); ap.add_argument('--h', type=int, default=10); ap.add_argument('--layers', type=int, default=2)
    ap.add_argument('--seeds', type=int, default=40); ap.add_argument('--ticks', type=int, default=300); ap.add_argument('--reserve', type=int, default=0, help='1 = every pin is a standing source/sink cell, so held paths cannot run through it'); a = ap.parse_args()
    print("pins reserved as standing source/sink cells: %s" % bool(a.reserve)); test_a(a.n, a.h, a.layers, bool(a.reserve)); test_b(a.n, a.h, a.layers, a.seeds, bool(a.reserve)); test_c(a.n, a.h, a.layers, max(5, a.seeds // 4), a.ticks, bool(a.reserve))
