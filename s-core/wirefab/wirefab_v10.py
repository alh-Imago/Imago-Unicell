#!/usr/bin/env python3
"""wirefab_v10.py - v9 plus DIRECT HAND-OVER between nodes in TOUCHING cells (model only; ledger #1971). wirefab_v9.py stays unchanged.

direct=True: when the destination of a request sits in a cell that touches the source's cell, the connection is a path of ZERO cells: no scout wave, the data goes from the source's face
straight onto the destination's matching face (bank chosen as the scout would, bank A on a tie). It needs the same things a one-cell-longer path would have needed at the two ends: the face
free for the source node (one node uses each face number once, and not already a path bank face), the opposite face free at the destination (`_dst_ok`) and the destination's port rule.
The RTL does this (tb_mut_grid_v2.v with pins touching the compute cell, tb_mut_touch_v1.v with two compute cells touching; rtl_results_v9.txt, ledger #1971). If the faces are not free the request
falls back to the ordinary scout (which cannot hand over inside the neighbour's cell, so it routes round and reaches the destination by another face, or gives up). direct=False behaves as wirefab_v9 exactly."""
from wirefab_v9 import *            # noqa: F401,F403
from wirefab_v9 import Fabric as Fabric9, opp


class Fabric(Fabric9):
    def __init__(self, W=24, H=24, seed=0, direct=False, **kw):
        super().__init__(W, H, seed=seed, **kw)
        self.direct = direct

    def add_edge(self, src_node, dst_node, port='a', start=0, group=None):
        r = super().add_edge(src_node, dst_node, port, start, group)
        r.direct = None; r.pend = None
        return r

    def _held(self, b):
        out = super()._held(b)
        for r in self.reqs_at.get(b, ()):
            if r.state in ('ready', 'stream') and getattr(r, 'direct', None) is not None:
                f, L = r.direct
                if r.dst == b: out.append((r.dn, opp(f), L))
                if r.src == b: out.append((r.sn, f, L))
        return out

    def _try_direct(self, r, t):
        c = r.src
        if r.dst not in self.g.nb[c]: return False
        f = self.g.nb[c].index(r.dst); held = self._held(c)
        for L in (0, 1):
            used = {ff for (_, ff, bk) in held if bk == L} | {ff for (nd, ff, _) in held if nd is r.sn} | self._path_bank(c, L)
            if f in used: continue
            if self._port_ok(r, f) and self._dst_ok(r, r.dst, opp(f), L):
                r.attempt += 1; r.t_begin = t
                if r.t_begin0 is None: r.t_begin0 = t
                r.direct = (f, L); r.path = []; r.clear = []; r.frontier = []; r.t_locked = t; r.state = 'ready'
                return True
        return False

    def _begin(self, r, t):
        if self.direct and self.banks and self._try_direct(r, t): return
        super()._begin(r, t)

    def _stream(self, r, t):
        if getattr(r, 'direct', None) is None: return super()._stream(r, t)
        if r.pend is not None:
            bit, tail = r.pend
            if r.dn.accept(r.dst_port, bit, tail):
                if r.t_first_recv is None: r.t_first_recv = t
                r.pend = None
                if tail:
                    r.state = 'done'; r.t_done = t; self._free_temp(r); return
        if r.pend is None and not r.sent_tail:
            v = r.sn.produce(r.id)
            if v is not None:
                r.pend = v
                if v[1]: r.sent_tail = True
