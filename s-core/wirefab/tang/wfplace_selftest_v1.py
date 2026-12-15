#!/usr/bin/env python3
"""wfplace_selftest_v1.py (ledger #2024): program loader checks in the RTL simulation (iverilog): programs placed on a small all-F grid and on a mixed S / C / K / W grid, every run right. About 30 seconds."""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
from wfprog_v3 import Program
import wfplace_v1
ok = True
def chk(c, m):
    global ok; ok &= bool(c); print(('ok   ' if c else 'FAIL ') + m)
quiet = lambda s: None
mixed = 'SWSWSW' + 'WCWCWC' + 'WWWWWW' + 'KWKWKW'
for nm, text, W, H, kinds in (('add3 on 5 x 4 all F', 'width 16\nsource a\nsource b\nsource c\ncore x = add a b\ncore y = add x c\nsink y', 5, 4, 'F' * 20),
                              ('not then delay (hidden zero inputs) on 5 x 4 all F', 'source a\ncore x = not a\ncore y = delay x\nsink y', 5, 4, 'F' * 20),
                              ('add then xor on the mixed S/C/K/W 6 x 4 grid', 'source a\nsource b\nsource c\ncore x = add a b\ncore y = xor x c\nsink y', 6, 4, mixed),
                              ('sub on the mixed grid', 'source a\nsource b\ncore x = sub a b\nsink x', 6, 4, mixed)):
    r = wfplace_v1.preload(Program(text), W, H, kinds, tries=6, ninputs=6, say=quiet); r = r[0] if r else None
    chk(r and wfplace_v1.fits(Program(text), r['place'], r['sink_cell'], kinds) is None, '%s: placed and right in 6 of 6 runs%s' % (nm, (' (try %d)' % r['tries']) if r else ''))
P3 = Program('width 16\nsource a\nsource b\nsource c\ncore x = add a b\ncore y = add x c\nsink y'); fs = wfplace_v1.preload(P3, 5, 4, 'F' * 20, tries=8, ninputs=3, say=quiet, keep=2)
chk(fs and len(fs) == 2 and not (set(wfplace_v1.cells_of(fs[0]['place'], fs[0]['sink_cell'])) & set(wfplace_v1.cells_of(fs[1]['place'], fs[1]['sink_cell']))), 'two verified placements that share no cell')
if fs and len(fs) == 2:
    from wfprog_v3 import PlacedProgram; import wfgrid_sim_v6 as simm
    dsn = simm.Design(5, 4, kinds='F' * 20, watch=40); dead = 1 << fs[0]['place']['x']; w = {'a': 5, 'b': 9, 'c': 100}
    r0 = dsn.run(PlacedProgram(P3, fs[0]['place'], fs[0]['sink_cell'], 5, 4, [w]), [(0, 0)], dead=dead)[0]; r1 = dsn.run(PlacedProgram(P3, fs[1]['place'], fs[1]['sink_cell'], 5, 4, [w]), [(0, 0)], dead=dead)[0]
    chk(not r0['ok'] and r0['status'] & 1 == 0 and r1['ok'] and r1['word'] == 114, 'with the first core cell dead the first placement is refused at a header and the second gives 114')
chk(wfplace_v1.place(Program('source a\nsource b\ncore x = and a b\nsink x'), 4, 1, 'SWWK', 1) is None, 'no core cell on the grid: refused')
print('RESULT: ' + ('all passed' if ok else 'FAILED')); sys.exit(0 if ok else 1)
