#!/usr/bin/env python3
"""wfgrid_prog_v2.py (ledger #1996): wfgrid_prog_v1.py (left as proven) with a PLACEMENT: the multiplier's role map (gen_mult_v2.place_two, cores that touch) can be moved on the grid by one of the 12 hex symmetries
(6 rotations, each with or without mirror) and a shift (dq, dr), and refused if it leaves the grid, lands on a blocked cell, or puts a role on a cell of the wrong kind (a core needs kind F or C, a source or sink F or I; a cell that hosts both needs F).
Cell c = r * W + q. Rotation by 60 degrees: (q, r) -> (-r, q + r); mirror: (q, r) -> (r, q). Both keep the six neighbour directions, and the cell treats its six faces alike, so a moved placement is a valid placement of the same program.
Everything else (RAM map, script entries, tables, sources) is as in wfgrid_prog_v1.py."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import wfgrid_prog_v1 as v1
gm2 = v1.gm2
A_SCRIPT, A_TAB, A_SRC, A_CFG = v1.A_SCRIPT, v1.A_TAB, v1.A_SRC, v1.A_CFG

def sym(pos, s):
    q, r = pos
    if s >= 6: q, r = r, q
    for _ in range(s % 6): q, r = -r, q + r
    return q, r

class PlacedMult(v1.MultProgram):
    def __init__(self, n, W, H, s=0, dq=0, dr=0, kinds=None, blocked=(), scale=1):
        assert 2 <= n <= 16 and 0 <= s < 12
        P0, _, _, _ = gm2.place_two(n); HDR = gm2.header_list(n)
        P = {tuple(scale * v for v in sym(pos, s)): roles for pos, roles in P0.items()}   # scale 2: the cells of the touching placement are moved apart, one free cell between neighbours
        qmin = min(q for q, r in P); rmin = min(r for q, r in P)
        P = {(q - qmin + dq, r - rmin + dr): roles for (q, r), roles in P.items()}
        self.size = (max(q for q, r in P) + 1 - dq, max(r for q, r in P) + 1 - dr); self.scale = scale
        kinds = kinds or 'F' * (W * H)
        for (q, r), roles in P.items():
            if not (0 <= q < W and 0 <= r < H): raise ValueError("placement leaves the %d x %d grid" % (W, H))
            c = r * W + q
            if c in blocked: raise ValueError("cell %d is blocked" % c)
            needc = any(x[0] == 'core' for x in roles); needio = any(x[0] != 'core' for x in roles)
            if needc and kinds[c] not in 'FC': raise ValueError("cell %d (kind %s) cannot host a core" % (c, kinds[c]))
            if needio and kinds[c] not in 'FI': raise ValueError("cell %d (kind %s) cannot host a source or sink" % (c, kinds[c]))
        self.n, self.W, self.H, self.N = n, W, H, 2 * n; self.sym, self.shift = s, (dq, dr); self.P = P
        idx = lambda pos: pos[1] * W + pos[0]
        self.core_cell, self.src_cell, self.sink_cell = {}, {}, None
        for pos, roles in P.items():
            for r in roles:
                if r[0] == 'core': self.core_cell[r[1]] = idx(pos)
                elif r[0] == 'src': self.src_cell[r[1]] = idx(pos)
                else: self.sink_cell = idx(pos)
        self.script = []
        for h, (sk, j, d, kk, p) in enumerate(HDR):
            src = self.src_cell[j] if sk == 's' else self.core_cell[j]; role = 0 if sk == 's' else 2
            dst, port = (self.sink_cell, 2) if d == 'k' else (self.core_cell[kk], 3 if p == 'a' else 4)
            self.script.append(dst | (src << 8) | (role << 16) | (port << 18) | ((1 << 31) if h == len(HDR) - 1 else 0))
        self.cells_used = sorted(set(self.core_cell.values()) | set(self.src_cell.values()) | {self.sink_cell})
    def describe(self): return "sym %d shift (%d,%d)%s cells %s sink %d" % (self.sym, self.shift[0], self.shift[1], (" scale %d" % self.scale) if self.scale != 1 else "", self.cells_used, self.sink_cell)
    def kinds_string(self, role_kind='F', other_kind='W'):
        """kind string for the grid: full cells where the program has roles, plain wire cells everywhere else"""
        used = set(self.cells_used); return ''.join(role_kind if c in used else other_kind for c in range(self.W * self.H))

def all_placements(n, W, H, kinds=None, blocked=()):
    """every placement of the multiplier on the grid that is allowed: [(s, dq, dr, program)]"""
    out = []; seen = set()
    for s in range(12):
        for dq in range(W):
            for dr in range(H):
                try: p = PlacedMult(n, W, H, s, dq, dr, kinds, blocked)
                except ValueError: continue
                key = (tuple(sorted(p.script)), tuple(sorted(p.core_cell.items())))
                if key in seen: continue
                seen.add(key); out.append((s, dq, dr, p))
    return out
if __name__ == "__main__":
    n, W, H = (int(a) for a in sys.argv[1:4]); L = all_placements(n, W, H)
    print("%d allowed placements of the %d bit multiplier on %d x %d" % (len(L), n, W, H))
    for s, dq, dr, p in L[:10]: print(" ", p.describe())
