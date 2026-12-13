#!/usr/bin/env python3
"""wirefab_v9.py - v8 plus SEPARATE BANKS and TWO CORES per cell (model only; ledger #1962). wirefab_v8.py stays unchanged.

banks=True models the 12-port cell of ledger #1961: every face has two separate wires (bank 0 and bank 1), each bank is its own plane of path cells, a path stays
on its bank from end to end, and the two banks of one cell may hold two paths on the SAME faces (a crossing needs no free faces at all). A scout wave runs on both
banks independently; a source puts its wave on both, a destination takes the first arrival. A node (compute, source, sink) holds (face, bank) pairs; the RTL rule is
that ONE node uses each face NUMBER once, so a node cannot take two ports on the same face (one per bank); another node, or a through path, can use the other bank of
that face. Compute cells (FuncNode) may carry through paths on the (face, bank) pairs their node does not hold (v7, tested in RTL). Sources and sinks are not through
cells (not tested in RTL).
two_cores=True: a cell may hold TWO FuncNodes (wf_mut2_v2); then r.sn / r.dn (the node objects of a request) tell them apart, since a cell no longer names a node.
via=True (ledger #1964): every cell, of any kind, also has a VERTICAL link between its two planes, so a wave and a path can change bank inside a cell (the link is port 6 of each plane cell in the RTL, wf_cell_v5); it uses no face.
banks=False and two_cores=False behave as wirefab_v8 (layers parameter as before)."""
from wirefab_v8 import *            # noqa: F401,F403  (Grid, Node, SourceNode, SinkNode, FuncNode, Req, Fabric, opp, DIRS ...)
from wirefab_v8 import Fabric as Fabric8, FuncNode, opp


class Fabric(Fabric8):
    def __init__(self, W=24, H=24, seed=0, banks=False, two_cores=False, via=False, **kw):
        if banks: kw['layers'] = 2
        super().__init__(W, H, seed=seed, **kw)
        self.banks, self.two_cores, self.via = banks, two_cores, via and banks
        self.cell_nodes = {}
        self.reqs_at = {}
        if banks:
            self.through_on = True      # compute cells carry through paths (tested in RTL for the single-bank cell and the two-bank cell)

    # ---- nodes ---------------------------------------------------------------
    def add_node(self, node):
        if not self.banks:
            r = super().add_node(node); self.cell_nodes.setdefault(node.cell, []).append(node); return r
        c = node.cell; lst = self.cell_nodes.setdefault(c, [])
        assert self.lock[c] == -1 and self.lock[c + self.N] == -1, 'cell %d busy' % c
        if lst:
            assert self.two_cores and isinstance(node, FuncNode) and len(lst) == 1 and isinstance(lst[0], FuncNode), 'cell %d busy' % c
        node.fab = self
        if isinstance(node, FuncNode): self.through.add(c)
        self.is_node[c] = True
        self.node_at[c] = lst[0] if lst else node
        lst.append(node); self.nodes.append(node)
        return node

    def remove_node(self, n):
        lst = self.cell_nodes[n.cell]; lst.remove(n); self.nodes.remove(n)
        if not lst:
            del self.cell_nodes[n.cell]; self.is_node[n.cell] = False; self.node_at.pop(n.cell, None); self.through.discard(n.cell)
        else:
            self.node_at[n.cell] = lst[0]

    def add_edge(self, src_node, dst_node, port='a', start=0, group=None):
        r = super().add_edge(src_node, dst_node, port, start, group)
        r.sn, r.dn = src_node, dst_node
        self.reqs_at.setdefault(r.src, []).append(r); self.reqs_at.setdefault(r.dst, []).append(r)
        return r

    def _port_ok(self, r, f):
        pf = r.dn.port_face
        if pf is None: return True
        want = pf.get(r.dst_port)
        return want is None or want == opp(f)

    # ---- what a cell holds ---------------------------------------------------------
    def _held(self, b):
        """[(node, face, bank)] held at cell b by the paths locked now that start or end at its nodes."""
        out = []
        for r in self.reqs_at.get(b, ()):
            if r.state in ('ready', 'stream') and r.path:
                if r.dst == b: out.append((r.dn, opp(self.out_face[r.path[-1]]), r.path[-1] // self.N))
                if r.src == b: out.append((r.sn, opp(self.in_face[r.path[0]]), r.path[0] // self.N))
        return out

    def _used_bank(self, c, L):
        if not self.banks: return None
        return {f for (_, f, bk) in self._held(c) if bk == L} if c in self.through else set()

    def _used_faces(self, v):
        if not self.banks: return super()._used_faces(v)
        return tuple(self._used_bank(v % self.N, v // self.N))

    def _path_bank(self, c, L):
        w = c + L * self.N
        return {self.in_face[w], self.out_face[w]} if self.lock[w] != -1 else set()

    def _vnb(self, v, both=False):
        if not self.banks: return super()._vnb(v)
        out = []
        for n in self.g.nb[v % self.N]:
            if n >= 0:
                if both: out += [n, n + self.N]
                else: out.append(n + (v // self.N) * self.N)
        if self.via and not both: out.append(v % self.N + (1 - v // self.N) * self.N)
        return out

    def _start_clear(self, r):
        if not self.banks: return super()._start_clear(r)
        r.clear = [v for v in self._vnb(r.src, both=True) if self.mark_id[v] == r.id]

    def _dst_ok(self, r, n, fn, L):
        if fn in self._path_bank(n, L): return False
        held = self._held(n)
        if any(f == fn and bk == L for (_, f, bk) in held): return False
        if any(nd is r.dn and f == fn for (nd, f, _) in held): return False       # one node, one port per face number
        return True

    # ---- scout over separate banks -----------------------------------------------------
    def _scout(self, r, t):
        if not self.banks: return super()._scout(r, t)
        N = self.N; cand, reach = {}, []
        for v in r.frontier:
            items = [(r.src, 0), (r.src, 1)] if v == r.src else [(v, v // N)]
            for (vv, L) in items:
                c = vv % N
                if vv == r.src and v == r.src:
                    held = self._held(c)
                    used = {f for (_, f, bk) in held if bk == L} | {f for (nd, f, _) in held if nd is r.sn} | self._path_bank(c, L)
                else:
                    used = self._used_bank(c, L)
                for f in range(6):
                    if f in used: continue
                    n = self.g.nb[c][f]
                    if n < 0: continue
                    if n == r.dst:
                        if c != r.src and self._port_ok(r, f) and self._dst_ok(r, n, opp(f), L): reach.append((opp(f), v, f))
                        continue
                    if self.is_node[n] and n not in self.through: continue
                    w = n + L * N
                    if self.mark_id[w] != -1 or self.lock[w] != -1: continue
                    entry = opp(f)
                    if entry in self._used_bank(n, L): continue
                    cand.setdefault(w, []).append((entry, v))
        if self.via:
            for v in r.frontier:
                if v == r.src: continue
                c = v % N; w = c + (1 - v // N) * N
                if (self.is_node[c] and c not in self.through) or self.mark_id[w] != -1 or self.lock[w] != -1: continue
                cand.setdefault(w, []).append((6, v))
        new = []
        for w, lst in cand.items():
            e, v = min(lst)
            self.mark_id[w] = r.id; self.mark_face[w] = e; self.mark_prev[w] = v
            new.append(w)
        r.frontier = new
        if reach:
            _, v, f = min(reach)
            r.state = 'back'; r.cur, r.child_face = v, f; r.rev = []
        elif (self.detect == 'quiet' and not new) or t - r.t_begin >= self.timeout:
            self._fail(r, t)

    def _back(self, r, t):
        c = r.cur
        self.lock[c] = r.id; self.nlock += 1
        self.in_face[c] = self.mark_face[c]; self.out_face[c] = r.child_face
        r.rev.append(c)
        f = self.mark_face[c]; p = self.mark_prev[c]
        if p == r.src:
            r.path = r.rev[::-1]; r.state = 'ready'; r.t_locked = t; self._start_clear(r)
        else:
            r.child_face = 6 if f == 6 else opp(f); r.cur = p

    def _stream(self, r, t):
        p, reg, lock = r.path, self.reg, self.lock
        src, dst = r.sn, r.dn
        last = p[-1]
        if reg[last] is not None and lock[last] == r.id:
            bit, tail = reg[last]
            if dst.accept(r.dst_port, bit, tail):
                if r.t_first_recv is None: r.t_first_recv = t
                if tail:
                    self._release(last); r.state = 'done'; r.t_done = t; self._free_temp(r); return
                reg[last] = None
        for i in range(len(p) - 2, -1, -1):
            c, d = p[i], p[i + 1]
            if lock[c] != r.id or lock[d] != r.id: continue
            if reg[c] is not None and reg[d] is None:
                reg[d] = reg[c]; reg[c] = None
                if reg[d][1]: self._release(c)
        s = p[0]
        if not r.sent_tail and lock[s] == r.id and reg[s] is None:
            v = src.produce(r.id)
            if v is not None:
                reg[s] = v
                if v[1]: r.sent_tail = True
