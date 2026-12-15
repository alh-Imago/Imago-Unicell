#!/usr/bin/env python3
"""wfboot_selftest_v1.py (ledger #2025): boot designs (gen_grid_v8 --boot) in the RTL simulation: the card writes the plan into its RAM by itself at power-up, runs it, and LED3 shows the check against the expected word. About 30 s."""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
from wfprog_v3 import Program, PlacedProgram
from wfplace_v1 import preload
import wfboot_sim_v1 as b
ok = True
def chk(c, m):
    global ok; ok &= bool(c); print(('ok   ' if c else 'FAIL ') + m)
kinds = 'F' * 12; P = Program('width 16\nsource a\nsource b\nsource c\ncore x = add a b\ncore y = add x c\nsink y')
r = preload(P, 4, 3, kinds, tries=4, say=lambda s: None)[0]; pp = PlacedProgram(P, r['place'], r['sink_cell'], 4, 3, r['inputs']); words = [[a, d] for a, d in pp.fixed() + pp.per_run(0, 0)]; exp = pp.expect(0, 0)
good = b.boot_run(4, 3, kinds, {'words': words, 'expect': exp}, raddr=words[0][0]); wrong = b.boot_run(4, 3, kinds, {'words': words, 'expect': exp ^ 1}, raddr=words[0][0])
chk(good['ram'] == words[0][1], 'the card wrote the first script word into its RAM by itself (%08x)' % good['ram'])
chk(good['led3_lit'] and not good['led2_lit'], 'boot run with the right expected word: LED3 lit, LED2 (error) dark')
chk(not wrong['led3_lit'], 'boot run with a wrong expected word (bit 0 flipped): LED3 dark')
print('RESULT: ' + ('all passed' if ok else 'FAILED')); sys.exit(0 if ok else 1)
