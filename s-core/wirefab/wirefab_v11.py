#!/usr/bin/env python3
"""wirefab_v11.py - v10 plus nodebank0 (model only; ledger #1977): with nodebank0=True every node (compute core, source, sink) is attached to BANK A (bank 0) only, as the RTL cell wf_mut2_v5 with NB=1: a source's wave starts on bank A only, a destination answers only a wave that arrives on bank A, and a direct hand-over between touching nodes uses bank A. Bank B is a through plane; a path reaches a node on bank B by changing bank (vertical link, via=True) in an earlier cell. nodebank0=False behaves as wirefab_v10 exactly. wirefab_v9.py and wirefab_v10.py stay unchanged."""
from wirefab_v10 import *            # noqa: F401,F403
from wirefab_v10 import Fabric as Fabric10
from wirefab_v9 import opp


class Fabric(Fabric10):
    def __init__(self, W=24, H=24, seed=0, nodebank0=False, **kw):
        super().__init__(W, H, seed=seed, **kw)
        self.nodebank0 = nodebank0

    def _try_direct(self, r, t):
        if not self.nodebank0: return super()._try_direct(r, t)
        c = r.src
        if r.dst not in self.g.nb[c]: return False
        f = self.g.nb[c].index(r.dst); held = self._held(c); L = 0
        used = {ff for (_, ff, bk) in held if bk == L} | {ff for (nd, ff, _) in held if nd is r.sn} | self._path_bank(c, L)
        if f in used: return False
        if self._port_ok(r, f) and self._dst_ok(r, r.dst, opp(f), L):
            r.attempt += 1; r.t_begin = t
            if r.t_begin0 is None: r.t_begin0 = t
            r.direct = (f, L); r.path = []; r.clear = []; r.frontier = []; r.t_locked = t; r.state = 'ready'
            return True
        return False

    def _scout(self, r, t):
        if not self.banks: return Fabric10._scout(self, r, t)
        N = self.N; cand, reach = {}, []
        for v in r.frontier:
            items = ([(r.src, 0)] if self.nodebank0 else [(r.src, 0), (r.src, 1)]) if v == r.src else [(v, v // N)]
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
                        if c != r.src and (L == 0 or not self.nodebank0) and self._port_ok(r, f) and self._dst_ok(r, n, opp(f), L): reach.append((opp(f), v, f))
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
