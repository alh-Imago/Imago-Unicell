#!/usr/bin/env python3
"""
wirefab_v2.py - cycle-level model of a "wire-by-data" 1-bit hex cell fabric.

v2 = v1 (wirefab_v1.py, unchanged) plus COMPUTE CELLS.
Working name only. Not hardware: a Python model used to test the mechanism.

What is modelled
  * hex grid of identical 1-bit cells, 6 faces each, no addresses
  * WIRE cells: found and locked by a scout wave (race-logic / Lee expansion),
    first arrival claims a cell and records a back-pointer, ties go to the older
    request; a backtrace locks the path; the last bit carries a TAIL flag and
    each cell unlocks as the tail leaves it
  * NODE cells (new in v2): fixed cells that are the ends of paths
      SourceNode - feeds a bit stream in
      SinkNode   - collects a bit stream
      FuncNode   - a compute cell: truth table f(a, b, state) -> (out, next_state),
                   input ports on fixed faces, 1 state bit, valid/ready on every
                   port, resets its state when the tail bit goes through
  * a path now consists of WIRE cells only; nodes are not locked, they just have
    ports. A node can be the end of several paths (e.g. a gate with two inputs
    and an output).
  * group setup barrier: no edge of a group streams until every edge of the group
    has its path locked (stops half-built circuits from holding data)

Per wire cell: lock owner, in-face, out-face, back-pointer, 1 data bit + valid,
one wave-mark slot. Per compute cell: 8-bit output table + 8-bit next-state table
+ state bit + port faces (as in the ~22 bit budget, plus the tables).
"""
import random

DIRS = [(1, 0), (1, -1), (0, -1), (-1, 0), (-1, 1), (0, 1)]  # 6 faces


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

    def cell(self, q, r):
        return r * self.W + q

    def qr(self, c):
        return c % self.W, c // self.W

    def dist(self, a, b):
        qa, ra = self.qr(a)
        qb, rb = self.qr(b)
        dq, dr = qb - qa, rb - ra
        return max(abs(dq), abs(dr), abs(dq + dr))


# ----------------------------------------------------------------------------
# nodes
# ----------------------------------------------------------------------------
class Node:
    persistent = True
    port_face = None          # None = any face may deliver

    def __init__(self, cell, name=''):
        self.cell, self.name, self.fab = cell, name, None

    def accept(self, port, bit, tail):
        return False

    def produce(self, rid):
        return None

    def step(self):
        pass


class SourceNode(Node):
    def __init__(self, cell, bits, name='src', persistent=True):
        super().__init__(cell, name)
        self.bits, self.i = list(bits), 0
        self.persistent = persistent

    def produce(self, rid):
        if self.i < len(self.bits):
            v = (self.bits[self.i], self.i == len(self.bits) - 1)
            self.i += 1
            return v
        return None


class SinkNode(Node):
    def __init__(self, cell, name='sink', accept_p=1.0, persistent=True):
        super().__init__(cell, name)
        self.recv, self.accept_p, self.persistent = [], accept_p, persistent
        self.t_first = None
        self.t_last = None
        self.rng = random.Random(cell)

    def accept(self, port, bit, tail):
        if self.accept_p < 1.0 and self.rng.random() >= self.accept_p:
            return False
        if self.t_first is None:
            self.t_first = self.fab.t
        self.recv.append(bit)
        if tail:
            self.t_last = self.fab.t
        return True


class FuncNode(Node):
    """Compute cell: f(a, b, s) -> (out, s_next). One bit per input per step.

    port_face: {'a': face, 'b': face}  (b omitted for a unary cell)
    n_out: how many outgoing edges read the output (fan-out)
    The state resets to state0 after the tail bit has gone through.
    """

    def __init__(self, cell, fn, name='f', port_face=None, state0=0, n_out=1, unary=False):
        super().__init__(cell, name)
        self.fn, self.state0, self.state = fn, state0, state0
        self.port_face = port_face or {'a': None, 'b': None}      # v3: None = the operand may arrive on any face (v2: a on face 3, b on face 4)
        self.n_out, self.unary = n_out, unary
        self.a = self.b = self.out = None
        self.taken = set()
        self.steps = 0

    def accept(self, port, bit, tail):
        if port == 'a' and self.a is None:
            self.a = (bit, tail)
            return True
        if port == 'b' and self.b is None and not self.unary:
            self.b = (bit, tail)
            return True
        return False

    def step(self):
        if self.out is not None or self.a is None or (not self.unary and self.b is None):
            return
        ab, at = self.a
        bb, bt = (self.b if not self.unary else (0, at))
        assert at == bt, 'tail mismatch at %s: operand streams differ in length' % self.name
        o, s2 = self.fn(ab, bb, self.state)
        self.out = (o, at)
        self.state = self.state0 if at else s2
        self.a = self.b = None
        self.steps += 1

    def produce(self, rid):
        if self.out is None or rid in self.taken:
            return None
        self.taken.add(rid)
        v = self.out
        if len(self.taken) >= self.n_out:
            self.out, self.taken = None, set()
        return v

    def tables(self):
        """The two truth tables as bit strings, index = a*4 + b*2 + state."""
        o, s = '', ''
        for a in (0, 1):
            for b in (0, 1):
                for st in (0, 1):
                    r = self.fn(a, b, st)
                    o += str(r[0] & 1)
                    s += str(r[1] & 1)
        return o, s


# ----------------------------------------------------------------------------
# requests (edges)
# ----------------------------------------------------------------------------
class Req:
    def __init__(self, rid, src, dst, dst_port, start, rng, group):
        self.id, self.src, self.dst, self.dst_port = rid, src, dst, dst_port
        self.start, self.rng, self.group = start, rng, group
        self.state = 'wait'
        self.attempt = 0
        self.fails = 0
        self.frontier = []
        self.clear = []
        self.rev = []
        self.path = []
        self.cur = None
        self.child_face = -1
        self.sent_tail = False
        self.t_begin0 = None
        self.t_begin = None
        self.t_locked = None
        self.t_first_recv = None
        self.t_done = None
        self.sink = None        # set by add_request for the simple case


class Fabric:
    def __init__(self, W=24, H=24, seed=0, timeout=None, detect='timeout',
                 max_attempts=40, rollback_after=6, layers=1, cell_layers=None, through=False, drop=False):
        self.g = Grid(W, H)
        n = self.g.n
        self.cl = list(cell_layers) if cell_layers is not None else [layers] * (W * H)    # v6: how many path layers each cell has (1 or 2)
        layers = max(self.cl)
        self.through_on = through          # v7: a compute cell (FuncNode) may carry one path through its cell on faces its own paths do not use
        self.through = set()
        self.drop = drop                   # v8: a two-layer compute cell takes its operands on layer 1 and drops its result onto layer 2, so the result may leave by any face a layer-2 path does not use
        self.layers = layers          # v5/v6: 2 = a cell may hold two paths on disjoint faces (a crossing); 1 = exactly v4
        self.N = n
        self.rng = random.Random(seed)
        self.timeout = timeout if timeout is not None else 2 * W + 8
        self.detect = detect
        self.rollback_after = rollback_after   # group rollback every N failed attempts of one member
        self.rollbacks = 0
        self.max_attempts = max_attempts
        nv = n * layers               # virtual cells: index c is layer 1 of cell c, index c + n is layer 2
        self.lock = [-1] * nv
        self.mark_id = [-1] * nv
        self.mark_face = [-1] * nv
        self.mark_prev = [-1] * nv
        self.in_face = [-1] * nv
        self.out_face = [-1] * nv
        self.reg = [None] * nv
        self.is_node = [False] * n
        self.node_at = {}
        self.nodes = []
        self.reqs = []
        self.groups = {}
        self.t = 0
        self.nlock = 0
        self.peak_lock = 0
        self.peak_t = 0
        self.peak_snapshot = None

    # ---- construction ----------------------------------------------------
    def add_node(self, node):
        c = node.cell
        assert not self.is_node[c] and self.lock[c] == -1, 'cell %d busy' % c
        node.fab = self
        if self.through_on and isinstance(node, FuncNode):
            self.through.add(c)
        self.is_node[c] = True
        self.node_at[c] = node
        self.nodes.append(node)
        return node

    def add_edge(self, src_node, dst_node, port='a', start=0, group=None):
        rid = len(self.reqs)
        r = Req(rid, src_node.cell, dst_node.cell, port, start,
                random.Random(self.rng.random()), group)
        self.reqs.append(r)
        if group is not None:
            self.groups.setdefault(group, []).append(r)
        return r

    def add_request(self, src, dst, nbits, start=0):
        """Simple case (v1 compatible): temporary source -> temporary sink."""
        bits = [self.rng.getrandbits(1) for _ in range(nbits)]
        s = self.add_node(SourceNode(src, bits, persistent=False))
        d = self.add_node(SinkNode(dst, persistent=False))
        r = self.add_edge(s, d, 'a', start)
        r.sink, r.bits = d, bits
        return r

    # ---- helpers ------------------------------------------------------------
    def _used_faces(self, v):
        """Faces taken by the path locked on the other layer of v's cell (empty if none)."""
        b = v % self.N
        nf = tuple(self._node_faces(b, 'dst' if v < self.N else 'src') if self.drop and self.cl[b] == 2 else self._node_faces(b)) if b in self.through else ()
        if self.layers == 1:
            return nf
        o = v + self.N if v < self.N else v - self.N
        return nf + ((self.in_face[o], self.out_face[o]) if self.lock[o] != -1 else ())

    def _node_faces(self, b, kind=None):
        """Faces of compute cell b used by the paths that start or end at it (from the paths locked now). kind 'dst' = operand arrivals only, 'src' = result departures only (v8)."""
        fs = set()
        for r in self.reqs:
            if r.state in ('ready', 'stream') and r.path:
                if r.dst == b and kind != 'src': fs.add(opp(self.out_face[r.path[-1]]))
                if r.src == b and kind != 'dst': fs.add(opp(self.in_face[r.path[0]]))
        return fs

    def _path_faces(self, b, only=None):
        """Faces of cell b used by paths passing through it (any layer; v8 only= one layer)."""
        fs = set()
        for L in range(self.cl[b]):
            if only is not None and L != only: continue
            w = b + L * self.N
            if self.lock[w] != -1: fs.add(self.in_face[w]); fs.add(self.out_face[w])
        return fs

    def _vnb(self, v):
        """Virtual cells next to v's cell, both layers."""
        out = []
        for n in self.g.nb[v % self.N]:
            if n >= 0:
                for L in range(self.cl[n]):
                    out.append(n + L * self.N)
        return out
    def _release(self, c):
        self.lock[c] = -1
        self.in_face[c] = self.out_face[c] = -1
        self.reg[c] = None
        self.nlock -= 1

    def _free_temp(self, r):
        for cell in (r.src, r.dst):
            nd = self.node_at.get(cell)
            if nd is not None and not nd.persistent:
                self.is_node[cell] = False
                del self.node_at[cell]

    def _start_clear(self, r):
        r.clear = [v for v in self._vnb(r.src) if self.mark_id[v] == r.id]

    def _rollback(self, group, t):
        """Hold-and-wait breaker: release every group path that is locked but not yet
        streaming, so a member that cannot find a route is not blocked by its own group."""
        self.rollbacks += 1
        for e in self.groups[group]:
            if e.state == 'ready':
                for c in e.path:
                    self._release(c)
                e.path, e.t_locked, e.state = [], None, 'wait'
                e.start = t + 1 + e.rng.randint(0, 24)

    def _fail(self, r, t):
        r.fails += 1
        r.frontier = []
        self._start_clear(r)
        if r.group is not None and r.fails % self.rollback_after == 0:
            self._rollback(r.group, t)
        if r.attempt >= self.max_attempts:
            r.state = 'gaveup'
            self._free_temp(r)
        else:
            r.state = 'wait'
            r.start = t + 1 + r.rng.randint(0, 4 << min(r.attempt - 1, 4))

    def _port_ok(self, r, f):
        nd = self.node_at[r.dst]
        pf = nd.port_face
        if pf is None:
            return True
        want = pf.get(r.dst_port)
        return want is None or want == opp(f)

    # ---- per-state steps --------------------------------------------------------
    def _begin(self, r, t):
        r.attempt += 1
        r.t_begin = t
        if r.t_begin0 is None:
            r.t_begin0 = t
        r.frontier = [r.src]
        r.state = 'scout'

    def _scout(self, r, t):
        """v5: the wave runs over virtual cells. It may enter a cell whose other layer is locked, through a face that path
        does not use, and leave it by faces that path does not use (a crossing). With layers=1 this is v4."""
        N = self.N
        cand, reach = {}, []
        for v in r.frontier:
            c = v % N; used = self._used_faces(v) if v != r.src else tuple(self._path_faces(r.src, 1 if self.drop and self.cl[r.src] == 2 else None))
            for f in range(6):
                if f in used:
                    continue
                n = self.g.nb[c][f]
                if n < 0:
                    continue
                if n == r.dst:
                    if c != r.src and self._port_ok(r, f) and opp(f) not in self._path_faces(n, 0 if self.drop and self.cl[n] == 2 else None):
                        reach.append((opp(f), v, f))
                    continue
                if self.is_node[n] and n not in self.through:
                    continue
                if any(self.mark_id[n + L * N] != -1 for L in range(self.cl[n])):
                    continue                                          # this cell already holds a mark: no second visit
                entry = opp(f)
                for L in range(self.cl[n]):
                    w = n + L * N
                    if self.lock[w] != -1:
                        continue
                    if entry in self._used_faces(w):
                        continue
                    cand.setdefault(w, []).append((entry, v))
                    break
        new = []
        for w, lst in cand.items():
            e, v = min(lst)
            self.mark_id[w] = r.id
            self.mark_face[w] = e
            self.mark_prev[w] = v
            new.append(w)
        r.frontier = new
        if reach:
            _, v, f = min(reach)
            r.state = 'back'
            r.cur, r.child_face = v, f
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
        f = self.mark_face[c]
        p = self.mark_prev[c]
        if p == r.src:
            r.path = r.rev[::-1]
            r.state = 'ready'
            r.t_locked = t
            self._start_clear(r)
        else:
            r.child_face = opp(f)
            r.cur = p

    def _ready(self, r, t):
        grp = self.groups.get(r.group) if r.group is not None else None
        if grp is None or all(e.state in ('ready', 'stream', 'done') for e in grp):
            r.state = 'stream'

    def _stream(self, r, t):
        p, reg, lock = r.path, self.reg, self.lock
        src, dst = self.node_at[r.src], self.node_at[r.dst]
        last = p[-1]
        # sink side: hand the last wire's bit to the destination node
        if reg[last] is not None and lock[last] == r.id:
            bit, tail = reg[last]
            if dst.accept(r.dst_port, bit, tail):
                if r.t_first_recv is None:
                    r.t_first_recv = t
                if tail:
                    self._release(last)
                    r.state = 'done'
                    r.t_done = t
                    self._free_temp(r)
                    return
                reg[last] = None
        # hops, sink end first (ideal elastic hop). Cell-local rule: a cell acts
        # only while it is locked to this path.
        for i in range(len(p) - 2, -1, -1):
            c, d = p[i], p[i + 1]
            if lock[c] != r.id or lock[d] != r.id:
                continue
            if reg[c] is not None and reg[d] is None:
                reg[d] = reg[c]
                reg[c] = None
                if reg[d][1]:
                    self._release(c)
        # source side: take a bit from the source node into the first wire
        s = p[0]
        if not r.sent_tail and lock[s] == r.id and reg[s] is None:
            v = src.produce(r.id)
            if v is not None:
                reg[s] = v
                if v[1]:
                    r.sent_tail = True

    def _clear(self, r):
        new = set()
        for c in r.clear:
            if self.mark_id[c] != r.id:
                continue
            self.mark_id[c] = -1
            self.mark_face[c] = -1
            self.mark_prev[c] = -1
            for n in self._vnb(c):
                if self.mark_id[n] == r.id:
                    new.add(n)
        r.clear = sorted(new)

    # ---- main loop ------------------------------------------------------------------
    def step(self):
        t = self.t
        for nd in self.nodes:
            nd.step()
        for r in self.reqs:
            s = r.state
            if s == 'wait':
                if t >= r.start and not r.clear:
                    self._begin(r, t)
            elif s == 'scout':
                self._scout(r, t)
            elif s == 'back':
                self._back(r, t)
            elif s == 'ready':
                self._ready(r, t)
            elif s == 'stream':
                self._stream(r, t)
        for r in self.reqs:
            if r.clear:
                self._clear(r)
        if self.nlock > self.peak_lock:
            self.peak_lock, self.peak_t = self.nlock, t
            self.peak_snapshot = (list(self.lock), list(self.is_node),
                                  [r.id if r.state in ('stream', 'ready') else -1 for r in self.reqs])
        self.t += 1

    def finished(self):
        return all(r.state in ('done', 'gaveup') and not r.clear for r in self.reqs)

    def run(self, max_ticks=50000):
        while self.t < max_ticks and not self.finished():
            self.step()
        return self.t

    # ---- checks ------------------------------------------------------------------------
    def check_clean(self):
        """No leaked locks, wave marks or data; temporary nodes freed; bits intact."""
        assert self.nlock == 0 and all(x == -1 for x in self.lock), 'leaked lock'
        assert all(x == -1 for x in self.mark_id), 'leaked wave mark'
        assert all(x is None for x in self.reg), 'leaked data'
        assert all(x == -1 for x in self.in_face) and all(x == -1 for x in self.out_face)
        for c, nd in self.node_at.items():
            assert nd.persistent, 'temporary node not freed'
        for r in self.reqs:
            if r.sink is not None and r.state == 'done':
                assert r.sink.recv == r.bits, 'bit corruption on request %d' % r.id
        return True


def random_requests(fab, k, nbits, radius=None, start_spread=0):
    g, rng = fab.g, fab.rng
    used = set()
    made = guard = 0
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
