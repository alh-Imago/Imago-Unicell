#!/usr/bin/env python3
"""
wirefab.py - cycle-level model of a "wire-by-data" 1-bit hex cell fabric.

Working name only. Models:
  * a hex grid of identical 1-bit cells, 6 faces each, no addresses
  * scout wave (race-logic / Lee expansion): first arrival claims a cell and
    records a back-pointer; ties resolved by request age (lower id wins)
  * backtrace: from the destination back to the source, locking each cell and
    writing its in-face / out-face
  * streaming: 1 bit per hop per tick, valid/ready backpressure, 1 data reg/cell
  * release: the last bit carries a TAIL flag; each cell unlocks as it passes
  * failure: wave timeout (or ideal quiescence detect), clear flood, backoff, retry

Per-cell state modelled (matches the ~22-bit budget discussed):
  lock(owner), in_face, out_face, back-pointer (mark_face), data reg + valid.
The wave 'mark' (owner + back-pointer) is a single slot per cell, so one wave
at a time can occupy a cell - this is what limits concurrency.
"""
import random

DIRS = [(1, 0), (1, -1), (0, -1), (-1, 0), (-1, 1), (0, 1)]  # 6 faces
SINK = -2


def opp(f):
    return (f + 3) % 6


class Grid:
    def __init__(self, W, H):
        self.W, self.H, self.n = W, H, W * H
        self.nb = [[-1] * 6 for _ in range(self.n)]
        for r in range(H):
            for q in range(W):
                c = r * W + q
                for f, (dq, dr) in enumerate(DIRS):
                    q2, r2 = q + dq, r + dr
                    if 0 <= q2 < W and 0 <= r2 < H:
                        self.nb[c][f] = r2 * W + q2

    def qr(self, c):
        return c % self.W, c // self.W

    def dist(self, a, b):
        qa, ra = self.qr(a)
        qb, rb = self.qr(b)
        dq, dr = qb - qa, rb - ra
        return max(abs(dq), abs(dr), abs(dq + dr))


class Req:
    def __init__(self, rid, src, dst, bits, start, rng):
        self.id, self.src, self.dst = rid, src, dst
        self.bits, self.start, self.rng = bits, start, rng
        self.state = 'wait'
        self.attempt = 0
        self.fails = 0
        self.frontier = []
        self.clear = []
        self.rev = []
        self.path = []
        self.cur = None
        self.child_face = SINK
        self.sent = 0
        self.recv = []
        self.t_begin0 = None    # first attempt wave start
        self.t_begin = None     # last attempt wave start
        self.t_locked = None
        self.t_first_recv = None
        self.t_done = None


class Fabric:
    def __init__(self, W=24, H=24, seed=0, timeout=None, detect='timeout',
                 accept_p=1.0, max_attempts=40):
        self.g = Grid(W, H)
        n = self.g.n
        self.rng = random.Random(seed)
        self.timeout = timeout if timeout is not None else 2 * W + 8
        self.detect = detect          # 'timeout' or 'quiet' (ideal dead-wave detect)
        self.accept_p = accept_p
        self.max_attempts = max_attempts
        self.lock = [-1] * n
        self.mark_id = [-1] * n
        self.mark_face = [-1] * n
        self.in_face = [-1] * n
        self.out_face = [-1] * n
        self.reg = [None] * n
        self.pin = [-1] * n
        self.reqs = []
        self.t = 0
        self.nlock = 0
        self.peak_lock = 0
        self.peak_snapshot = None
        self.peak_t = 0

    # ---- setup -------------------------------------------------------
    def add_request(self, src, dst, nbits, start=0):
        assert src != dst and self.pin[src] == -1 and self.pin[dst] == -1
        rid = len(self.reqs)
        self.pin[src] = self.pin[dst] = rid
        bits = [self.rng.getrandbits(1) for _ in range(nbits)]
        r = Req(rid, src, dst, bits, start, random.Random(self.rng.random()))
        self.reqs.append(r)
        return r

    # ---- helpers -----------------------------------------------------
    def _release(self, c):
        self.lock[c] = -1
        self.in_face[c] = self.out_face[c] = -1
        self.reg[c] = None
        self.nlock -= 1

    def _fail(self, r, t):
        r.fails += 1
        r.clear = [r.src]
        r.frontier = []
        if r.attempt >= self.max_attempts:
            r.state = 'gaveup'
            self.pin[r.src] = self.pin[r.dst] = -1
        else:
            r.state = 'wait'
            r.start = t + 1 + r.rng.randint(0, 4 << min(r.attempt - 1, 4))

    # ---- per-state steps ----------------------------------------------
    def _begin(self, r, t):
        r.attempt += 1
        r.t_begin = t
        if r.t_begin0 is None:
            r.t_begin0 = t
        self.mark_id[r.src] = r.id
        self.mark_face[r.src] = -1
        r.frontier = [r.src]
        r.state = 'scout'

    def _scout(self, r, t):
        new, reached = [], False
        for c in r.frontier:
            for f in range(6):
                n = self.g.nb[c][f]
                if n < 0 or self.lock[n] != -1 or self.mark_id[n] != -1:
                    continue
                p = self.pin[n]
                if p != -1 and not (p == r.id and n == r.dst):
                    continue
                self.mark_id[n] = r.id
                self.mark_face[n] = opp(f)
                if n == r.dst:
                    reached = True
                else:
                    new.append(n)
        r.frontier = new
        if reached:
            r.state = 'back'
            r.cur = r.dst
            r.child_face = SINK
            r.rev = []
        elif (self.detect == 'quiet' and not new) or t - r.t_begin >= self.timeout:
            self._fail(r, t)

    def _back(self, r, t):
        c = r.cur
        self.lock[c] = r.id
        self.nlock += 1
        self.in_face[c] = self.mark_face[c]
        self.out_face[c] = r.child_face
        r.rev.append(c)
        if c == r.src:
            r.path = r.rev[::-1]
            r.state = 'stream'
            r.t_locked = t
            r.clear = [r.src]
        else:
            f = self.mark_face[c]
            r.child_face = opp(f)
            r.cur = self.g.nb[c][f]

    def _stream(self, r, t):
        p = r.path
        last = p[-1]
        reg = self.reg
        # sink
        if reg[last] is not None and r.rng.random() < self.accept_p:
            bit, tail = reg[last]
            if r.t_first_recv is None:
                r.t_first_recv = t
            r.recv.append(bit)
            if tail:
                self._release(last)
                r.state = 'done'
                r.t_done = t
                self.pin[r.src] = self.pin[r.dst] = -1
                return
            reg[last] = None
        # hops, sink side first (ideal elastic hop: ready chain is combinational here)
        for i in range(len(p) - 2, -1, -1):
            c, d = p[i], p[i + 1]
            # cell-local rule: a cell only acts while it is locked to this path
            if self.lock[c] != r.id or self.lock[d] != r.id:
                continue
            if reg[c] is not None and reg[d] is None:
                reg[d] = reg[c]
                reg[c] = None
                if reg[d][1]:          # tail leaves -> cell released
                    self._release(c)
        # source injection
        s = p[0]
        if r.sent < len(r.bits) and reg[s] is None and self.lock[s] == r.id:
            reg[s] = (r.bits[r.sent], r.sent == len(r.bits) - 1)
            r.sent += 1

    def _clear(self, r):
        new = set()
        for c in r.clear:
            if self.mark_id[c] != r.id:
                continue
            self.mark_id[c] = -1
            self.mark_face[c] = -1
            for n in self.g.nb[c]:
                if n >= 0 and self.mark_id[n] == r.id:
                    new.add(n)
        r.clear = sorted(new)

    # ---- main loop -----------------------------------------------------
    def step(self):
        t = self.t
        for r in self.reqs:
            s = r.state
            if s == 'wait':
                if t >= r.start and not r.clear:
                    self._begin(r, t)
            elif s == 'scout':
                self._scout(r, t)
            elif s == 'back':
                self._back(r, t)
            elif s == 'stream':
                self._stream(r, t)
        for r in self.reqs:
            if r.clear:
                self._clear(r)
        if self.nlock > self.peak_lock:
            self.peak_lock, self.peak_t = self.nlock, t
            self.peak_snapshot = (list(self.lock), list(self.pin))
        self.t += 1

    def finished(self):
        return all(r.state in ('done', 'gaveup') and not r.clear for r in self.reqs)

    def run(self, max_ticks=50000):
        while self.t < max_ticks and not self.finished():
            self.step()
        return self.t

    # ---- checks ----------------------------------------------------------
    def check_clean(self):
        """No leaked locks, wave marks, data or pin reservations; bits intact."""
        assert self.nlock == 0 and all(x == -1 for x in self.lock), 'leaked lock'
        assert all(x == -1 for x in self.mark_id), 'leaked wave mark'
        assert all(x is None for x in self.reg), 'leaked data'
        assert all(x == -1 for x in self.pin), 'leaked pin'
        assert all(x == -1 for x in self.in_face) and all(x == -1 for x in self.out_face)
        for r in self.reqs:
            if r.state == 'done':
                assert r.recv == r.bits, 'bit corruption on request %d' % r.id
        return True


def random_requests(fab, k, nbits, radius=None, start_spread=0):
    g, rng = fab.g, fab.rng
    used = set()
    made = 0
    guard = 0
    while made < k and guard < 100000:
        guard += 1
        s, d = rng.randrange(g.n), rng.randrange(g.n)
        if s == d or s in used or d in used:
            continue
        if radius is not None and g.dist(s, d) > radius:
            continue
        used.add(s)
        used.add(d)
        fab.add_request(s, d, nbits, start=rng.randint(0, start_spread) if start_spread else 0)
        made += 1
    return made
