#!/usr/bin/env python3
"""wfprog_v11.py (ledger #2065): wfprog_v10.py (left as is) plus SINKS BY ID, for builds made with gen_grid_v23 --ids2 (and --idcell: every flag build has it). Two statement endings:
  sink y id 17            the first sink is found by the scout-carried ID 17 (header port 6) instead of by its cell number
  sink2 x id 33           the second sink (the copy of core x) is found by the scout-carried ID 33 (a fork header of port 6)
(`id N` goes before a `slice OP`, e.g. `sink2 x id 33 slice negate`.) N is 0 to 255; the two IDs of one program must differ; either sink may use an ID while the other is named by its cell. The placer still chooses the CELL of each sink; the loader then writes that cell's ID into its table word (bit 8 valid, bits 7:0 the ID, in word bits 24:16, merged with a core's table bits of the same cell) and writes zero table words for every other cell, so no ID left by an earlier plan can answer. Everything else is wfprog_v10 (flagged programs) and wfprog_v9.
Program(text).sink_id / .sink2_id are None or the number; PlacedProgram changes the sink headers (port 6, the ID in the destination field) and adds the table words to fixed()."""
import os, sys, re
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import wfprog_v10 as v10
from wfprog_v10 import ProgramError, SLICE_OPS, slice_word, A_SCRIPT, A_TAB, A_SRC, A_CFG, OPS
class Program(v10.Program):
    def __init__(self, text):
        self.sink_id = None; self.sink2_id = None; out = []
        for ln, raw in enumerate(text.splitlines(), 1):
            body, hash_, cm = raw.partition('#'); w = body.replace('=', ' = ').split()
            if w and w[0] in ('sink', 'sink2') and 'id' in w:
                j = w.index('id')
                if j + 1 >= len(w) or not w[j + 1].isdigit() or not 0 <= int(w[j + 1]) <= 255: raise ProgramError('line %d: `id N` with N 0 to 255' % ln)
                n = int(w[j + 1]); w = w[:j] + w[j + 2:]
                if w[0] == 'sink':
                    if self.sink_id is not None: raise ProgramError('line %d: one id for the sink' % ln)
                    self.sink_id = n
                else:
                    if self.sink2_id is not None: raise ProgramError('line %d: one id for the second sink' % ln)
                    self.sink2_id = n
                raw = ' '.join(w) + (' #' + cm if hash_ else '')
            out.append(raw)
        super().__init__('\n'.join(out))
        if self.sink2_id is not None and self.sink2 is None: raise ProgramError('`sink2 ... id` without a `sink2` statement')
        if self.sink_id is not None and self.sink_id == self.sink2_id: raise ProgramError('the sink and the second sink have the same ID %d (the scout could not tell them apart)' % self.sink_id)
class PlacedProgram(v10.PlacedProgram):
    def __init__(self, prog, place, sink_cell, W, H, inputs, sink2_cell=None, slice_cells=None):
        super().__init__(prog, place, sink_cell, W, H, inputs, sink2_cell=sink2_cell, slice_cells=slice_cells)
        self.sink_id = getattr(prog, 'sink_id', None); self.sink2_id = getattr(prog, 'sink2_id', None); self.W, self.H = W, H
        if self.sink_id is None and self.sink2_id is None: return
        n = 0
        for i, w_ in enumerate(self.script):
            if (w_ >> 18) & 7 != 2: continue                     # a header to a sink (port 2)
            fork = ((w_ >> 16) & 3) == 3
            idv = self.sink2_id if fork else self.sink_id
            if idv is None: continue
            self.script[i] = (w_ & ~(255 | (7 << 18))) | idv | (6 << 18); n += 1
        assert n == (self.sink_id is not None) + (self.sink2_id is not None), 'sink header not found'
    def fixed(self):
        f = super().fixed()
        if self.sink_id is None and self.sink2_id is None: return f
        tab = {a: v for a, v in f if A_TAB <= a < A_TAB + 64}
        rest = [(a, v) for a, v in f if not (A_TAB <= a < A_TAB + 64)]
        for c, idv in ((self.place_sink, self.sink_id), (self.place_sink2, self.sink2_id)):
            if idv is not None: tab[A_TAB + c] = tab.get(A_TAB + c, 0) | ((0x100 | idv) << 16)
        for c in range(self.W * self.H): tab.setdefault(A_TAB + c, 0)
        return rest + sorted(tab.items())
    @property
    def place_sink(self): return self.sink_cell
    @property
    def place_sink2(self): return self.sink2_cell
def placed(prog, place, sink_cell, W, H, inputs, sink2_cell=None, slice_cells=None): return PlacedProgram(prog, place, sink_cell, W, H, inputs, sink2_cell=sink2_cell, slice_cells=slice_cells)
if __name__ == '__main__':
    bad = 0
    def chk(c, m):
        global bad
        print(('ok   ' if c else 'FAIL ') + m); bad += (not c)
    T = 'program t\nflagged\nwidth 20\nsource a slice inc\nsource b\nsource c\ncore x = add a b\ncore y = add x c\nsink y id 17 slice not\nsink2 x id 33 slice negate   # ids\n'
    P = Program(T); chk(P.sink_id == 17 and P.sink2_id == 33 and P.sink_slice and P.sink2_slice, 'ids and slices parsed')
    pp = PlacedProgram(P, {'a': 4, 'b': 8, 'c': 3, 'x': 14, 'y': 9}, 13, 5, 4, [{'a': 5, 'b': 9, 'c': 100}], sink2_cell=19)
    hs = [(w & 255, (w >> 18) & 7, (w >> 16) & 3) for w in pp.script]
    chk((17, 6, 0) in hs or (17, 6, 2) in hs, 'sink header: port 6, destination field 17: %s' % hs); chk((33, 6, 3) in hs, 'fork header: port 6, destination field 33')
    fx = dict(pp.fixed()); chk(fx[A_TAB + 13] >> 16 == 0x111 and fx[A_TAB + 19] >> 16 == 0x121, 'table words 0x%x 0x%x' % (fx[A_TAB + 13], fx[A_TAB + 19])); chk(len([a for a in fx if A_TAB <= a < A_TAB + 64]) == 20, 'a table word for every cell (stale IDs cleared)')
    for t, m in (('program t\nwidth 8\nsource a\nsource b\ncore x = add a b\nsink x id 300', 'id above 255'), ('program t\nwidth 8\nsource a\nsource b\ncore x = add a b\nsink x id 5\nsink2 x id 5', 'same id twice'), ('program t\nwidth 8\nsource a\nsource b\ncore x = add a b\nsink x\nsink2 x id 5\n', 'ok-by-cell-and-id')):
        try: Program(t); chk(m == 'ok-by-cell-and-id', 'accepted: ' + m)
        except ProgramError as e: chk(m != 'ok-by-cell-and-id', 'refused (%s): %s' % (m, e))
    sys.exit(1 if bad else 0)
