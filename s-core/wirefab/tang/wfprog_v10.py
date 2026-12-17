#!/usr/bin/env python3
"""wfprog_v10.py (ledger #2059): wfprog_v9.py (left as is) plus FLAGGED programs for the header-flag builds (gen_grid_v21 --flag2, cell wf_mut2_v19, core wf_func_v11, ledger #2058). One statement, `flagged`, switches it on; every `slice OP` of the program then travels IN THE STREAM instead of in the header:
  source a slice inc     the in-slice operation of source a: the first 3 bits of its word; the source takes them for its own slice stage and does not send them
  sink y slice not       the out-slice operation of the sink: a command group in the stream, taken by the sink
  sink2 x slice negate   the out-slice operation of the second sink (a command group that the fork core steers to the second sink only)
The stream layout of every source (least significant bit first): [own slice operation, 3 bits][group for the second sink, if the program has `sink2`][group for the sink][data]; the groups are written into every source word but only the one of the source that the sink's FIRST inputs lead to is used (the cores drop the command bits of their other inputs); both sinks must be reached from the same source by first inputs (checked). Data width = width - 3 - 3 * groups (groups = 2 with `sink2`, else 1). With `sink2` the config word has the steer bit (the first group goes to the fork output only). `framed` and `source ... cmd` are the older framed mode and are refused here.
Program(text) and PlacedProgram work as in wfprog_v9; placed(...) makes the right PlacedProgram class. Written words: CONFIG (RAM 0xC0) = stream length-1 (emitted bits = width - 3) | bit 8 framed | groups << 9 | bit 12 strip | bit 13 steer."""
import os, sys, re
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import wfprog_v9 as v9
from wfprog_v9 import ProgramError, SLICE_OPS, slice_word, A_SCRIPT, A_TAB, A_SRC, A_CFG, OPS
class Program(v9.Program):
    def __init__(self, text):
        lines = text.splitlines(); fl = [i for i, ln in enumerate(lines) if ln.split('#', 1)[0].strip() == 'flagged']
        self.flagged = bool(fl)
        if len(fl) > 1: raise ProgramError('`flagged` once only')
        super().__init__('\n'.join(l for i, l in enumerate(lines) if i not in fl))
        if self.flagged:
            if self.framed: raise ProgramError('`flagged` and `framed` together: use `flagged` (the groups of the older framed mode are not carried by the flag)')
            if any(n.get('cmd') for n in self.nodes.values() if n['kind'] == 'source'): raise ProgramError('`source ... cmd` belongs to the older framed mode: in a flagged program write `slice OP` on the sink')
            if self.width - 3 - 3 * self.groups < 1: raise ProgramError('width %d leaves no data bit: a flagged program needs width > %d' % (self.width, 3 + 3 * self.groups))
            if self.sink2 is not None and self.cmd_source(self.sink) != self.cmd_source(self.sink2): raise ProgramError('a flagged program with `sink2`: the sink and the second sink must be reached from the same source by first inputs (%s and %s)' % (self.cmd_source(self.sink), self.cmd_source(self.sink2)))
    @property
    def groups(self): return 2 if self.sink2 is not None else 1
    def cmd_source(self, nm):
        while self.nodes[nm]['kind'] != 'source': nm = self.nodes[nm]['ins'][0]
        return nm
    @property
    def data_width(self): return self.width - 3 - 3 * self.groups if self.flagged else self.width
    def evaluate(self, words, node=None, slice_op=None):
        if not self.flagged: return super().evaluate(words, node=node, slice_op=slice_op)
        w0 = self.width; self.width = self.data_width
        try: return super().evaluate(words, node=node, slice_op=slice_op)
        finally: self.width = w0
class PlacedProgram(v9.PlacedProgram):
    def __init__(self, prog, place, sink_cell, W, H, inputs, sink2_cell=None, slice_cells=None):
        super().__init__(prog, place, sink_cell, W, H, inputs, sink2_cell=sink2_cell, slice_cells=slice_cells)
        self.flagged = getattr(prog, 'flagged', False)
        if self.flagged: self.script = [w & ~(7 << 22) for w in self.script]       # every operation travels in the stream
    def fixed(self):
        f = super().fixed()
        if not self.flagged: return f
        p = self.p; assert f[-1][0] == A_CFG
        return f[:-1] + [(A_CFG, (p.width - 3 - 1) | 0x100 | (p.groups << 9) | (1 << 12) | ((1 << 13) if p.sink2 is not None else 0))]
    def per_run(self, i, _):
        if not self.flagged: return super().per_run(i, _)
        p = self.p; D = p.data_width; out = []
        grp = ([p.sink2_slice or 0] if p.sink2 is not None else []) + [p.sink_slice or 0]
        for s in p.sources:
            n = p.nodes[s]
            if n.get('const'): word = 0
            else:
                word = (n.get('slice') or 0) & 7
                for j, g in enumerate(grp): word |= (g & 7) << (3 + 3 * j)
                word |= (self.inputs[i].get(s, 0) & ((1 << D) - 1)) << (3 + 3 * len(grp))
            out.append((A_SRC + self.place[s], word))
        return out
def placed(prog, place, sink_cell, W, H, inputs, sink2_cell=None, slice_cells=None): return PlacedProgram(prog, place, sink_cell, W, H, inputs, sink2_cell=sink2_cell, slice_cells=slice_cells)
if __name__ == '__main__':
    P = Program('program t\nflagged\nwidth 20\nsource a slice inc\nsource b\nsource c\ncore x = add a b\ncore y = add x c\nsink y slice not\nsink2 x slice negate\n')
    ok = True
    def chk(c, m):
        global ok; ok &= bool(c); print(('ok   ' if c else 'FAIL ') + m)
    chk(P.flagged and P.groups == 2 and P.data_width == 11, 'flagged program: 2 groups, 11 data bits of 20')
    w = {'a': 100, 'b': 200, 'c': 300}; m = (1 << 11) - 1
    a = slice_word(6, 100, 11); x = (a + 200) & m; y = (x + 300) & m
    chk(P.evaluate(w) == slice_word(1, y, 11) and P.evaluate(w, node=P.sink2, slice_op=P.sink2_slice) == slice_word(3, x, 11), 'expected words: not(a+1+b+c) and negate(a+1+b) over 11 bits')
    pp = PlacedProgram(P, {'a': 4, 'b': 8, 'c': 3, 'x': 14, 'y': 9}, 13, 5, 4, [w], sink2_cell=19)
    f = dict(pp.fixed()); chk(f[A_CFG] == 16 | 0x100 | (2 << 9) | (1 << 12) | (1 << 13) and all(((s >> 22) & 7) == 0 for s in pp.script), 'config word 0x%x, header slice bits clear' % f[A_CFG])
    pr = dict(pp.per_run(0, 0)); chk(pr[A_SRC + 4] == (6 | (3 << 3) | (1 << 6) | (100 << 9)), 'word of a: own op 6 (inc), group for sink 2 = 3 (negate), group for sink = 1 (not), data 100: 0x%x' % pr[A_SRC + 4])
    for bad, mm in (('flagged\nframed\nwidth 20\nsource a\nsource b\ncore x = add a b\nsink x', 'flagged with framed'), ('flagged\nwidth 5\nsource a\nsource b\ncore x = add a b\nsink x', 'no room for data'), ('flagged\nwidth 20\nsource a\nsource b\nsource c\ncore x = add a b\ncore y = add c x\nsink y\nsink2 x', 'the two sinks lead to different command sources')):
        try: Program(bad); chk(False, 'refused: ' + mm)
        except ProgramError: chk(True, 'refused: ' + mm)
    print('RESULT: ' + ('all passed' if ok else 'FAILED')); sys.exit(0 if ok else 1)
