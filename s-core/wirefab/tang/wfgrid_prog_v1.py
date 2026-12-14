#!/usr/bin/env python3
"""wfgrid_prog_v1.py (ledger #1994): program builder for the general grid (gen_grid_v1.py): turns an n x n bit-serial multiplier into the RAM contents the grid loads and runs.
RAM map (32-bit words, word addresses; see rtl/wf_hdr_eng_v1.v for the script entry):
  0x00..0x3F  SCRIPT: header entries (<= 64), the last has bit 31 set
  0x40+c      TABLES: cell c core truth tables, [7:0] tto, [15:8] ttn          (c = r * W + q, at most 64 cells)
  0x80+c      SOURCES: cell c stream word, bit i is the i-th bit sent           (used by cells that host a source)
  0xC0        CONFIG: [5:0] index of the last stream bit (stream length - 1)
The placement is the one of rtl/gen_mult_v2.py cell model "two" (cores touch, no wire cells), moved to the corner of the W x H grid; the multiplier uses n+... of the W*H cells, the rest idle.
Per run only TABLES (from y) and SOURCES (from x) change; SCRIPT and CONFIG are written once per program."""
import os, importlib.util
here = os.path.dirname(os.path.abspath(__file__))
spec = importlib.util.spec_from_file_location('gm2', os.path.join(here, '..', 'rtl', 'gen_mult_v2.py')); gm2 = importlib.util.module_from_spec(spec); spec.loader.exec_module(gm2)
A_SCRIPT, A_TAB, A_SRC, A_CFG = 0x00, 0x40, 0x80, 0xC0

class MultProgram:
    def __init__(self, n, W, H):
        assert 2 <= n <= 16
        P, _, _, _ = gm2.place_two(n); HDR = gm2.header_list(n)
        qmin = min(q for q, r in P); rmin = min(r for q, r in P)
        self.size = (max(q for q, r in P) - qmin + 1, max(r for q, r in P) - rmin + 1)
        if self.size[0] > W or self.size[1] > H: raise ValueError("the %d bit multiplier needs a %d x %d box of cells, the grid is %d x %d" % (n, self.size[0], self.size[1], W, H))
        self.n, self.W, self.H, self.N = n, W, H, 2 * n
        idx = lambda pos: (pos[1] - rmin) * W + (pos[0] - qmin)
        self.core_cell, self.src_cell, self.sink_cell = {}, {}, None
        for pos, roles in P.items():
            for r in roles:
                if r[0] == 'core': self.core_cell[r[1]] = idx(pos)
                elif r[0] == 'src': self.src_cell[r[1]] = idx(pos)
                else: self.sink_cell = idx(pos)
        self.script = []
        for h, (s, j, d, kk, p) in enumerate(HDR):
            src = self.src_cell[j] if s == 's' else self.core_cell[j]; role = 0 if s == 's' else 2
            dst, port = (self.sink_cell, 2) if d == 'k' else (self.core_cell[kk], 3 if p == 'a' else 4)
            self.script.append(dst | (src << 8) | (role << 16) | (port << 18) | ((1 << 31) if h == len(HDR) - 1 else 0))
        self.cells_used = sorted(set(self.core_cell.values()) | set(self.src_cell.values()) | {self.sink_cell})
    def fixed(self):
        """(address, word) pairs written once"""
        return [(A_SCRIPT + i, w) for i, w in enumerate(self.script)] + [(A_CFG, self.N - 1)]
    def tables(self, y):
        out = []
        for c in range(self.n - 1):
            tto = ttn = 0
            for i in range(8):
                a_, b_, s_ = (i >> 2) & 1, (i >> 1) & 1, i & 1
                pa = ((y >> 0) & 1 if a_ else 0) if c == 0 else a_
                pb = ((y >> 1) & 1 if b_ else 0) if c == 0 else ((y >> (c + 1)) & 1 if b_ else 0)
                tto |= (pa ^ pb ^ s_) << i; ttn |= ((pa & pb) | (pa & s_) | (pb & s_)) << i
            out.append((A_TAB + self.core_cell[c], tto | (ttn << 8)))
        return out
    def sources(self, x):
        return [(A_SRC + self.src_cell[j], (x << j) & ((1 << self.N) - 1)) for j in range(self.n)]
    def per_run(self, x, y): return self.tables(y) + self.sources(x)
    def expect(self, x, y): return (x * y) & ((1 << self.N) - 1)

if __name__ == "__main__":
    import sys
    n, W, H = (int(a) for a in sys.argv[1:4]); p = MultProgram(n, W, H)
    print("n", n, "grid", W, "x", H, "box", p.size, "cells used", p.cells_used, "sink", p.sink_cell)
    for a, w in p.fixed(): print("%02x %08x" % (a, w))
