#!/usr/bin/env python3
"""wfid_scout_v1.py (ledger #2035): the SCOUT-CARRIED ID in the RTL simulation (gen_grid_v12 --anysink --idcell, cell wf_mut2_v13, wfgrid_sim_v10). Grid 6 x 4, sources at cells 0 and 3, sinks at cells 8, 19, 22. The sinks hold their IDs themselves (bits 24:16 of their table word); a header with port 6 puts the ID on the scout-ID line and only the sink with that ID answers. Also checks that the any-sink route (port 2 + bit 21) and the sink named by cell number (port 2) still work on this cell.
  python3 wfid_scout_v1.py"""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import wfgrid_sim_v10 as simm
W, H = 6, 4; KINDS = 'SWWSWW' + 'WWKWWW' + 'WWWWWW' + 'WKWWKW'; SRCS = [0, 3]
def word(c): return ((0xA0 + c) << 8) | ((c * 37 + 11) & 255)
def ent(s, port, dst, last, idm=0): return (s << 8) | (port << 18) | (idm << 21) | dst | (last << 31)
class P:
    def __init__(self, cases): self.cases = cases
    def fixed(self): return [(0x80 + k, word(k) if k in SRCS else 0) for k in range(W * H)] + [(0xC0, 15)]
    def per_run(self, sid, _):
        tab, L = self.cases[sid][0], self.cases[sid][1]
        tw = [(0x40 + c, ((0x100 | tab[c]) << 16) if c in tab else 0) for c in range(W * H)]       # sink IDs in the table words (cores would use bits 15:0)
        return tw + [(h, ent(s, p, d, 1 if h == len(L) - 1 else 0, im)) for h, (s, p, d, im) in enumerate(L)]
    def expect(self, sid, _): return word(self.cases[sid][1][-1][0])
BASE = {8: 5, 19: 3, 22: 9}                       # cell -> ID
CASES = [(BASE, [(0, 6, 3, 0)], 19, None, 'ID on the scout: source 0 to ID 3 -> cell 19 (not the nearest sink)'),
         (BASE, [(3, 6, 9, 0)], 22, None, 'source 3 to ID 9 -> cell 22'),
         (BASE, [(0, 6, 5, 0)], 8, None, 'source 0 to ID 5 -> cell 8'),
         (BASE, [(3, 6, 5, 0), (0, 6, 3, 0)], 19, None, 'two routes, different IDs: last sink 19'),
         (BASE, [(3, 6, 5, 0), (0, 6, 5, 0)], None, 1, 'ID 5 asked twice: the sink holds a path and does not answer: refused'),
         (BASE, [(0, 6, 77, 0)], None, 0, 'ID 77 on no sink: nobody answers: refused'),
         ({8: 5, 22: 3, 19: 9}, [(0, 6, 3, 0)], 22, None, 'IDs 3 and 9 swapped by rewriting two table words: ID 3 -> cell 22'),
         ({8: 5, 19: 3}, [(0, 6, 9, 0)], None, 0, 'ID 9 removed (its table word cleared): refused'),
         (BASE, [(0, 2, 0, 1)], 8, None, 'regression: any-sink route (port 2, bit 21) -> nearest sink 8'),
         (BASE, [(0, 2, 19, 0)], 19, None, 'regression: sink named by cell number (port 2, dst 19)')]
def main():
    d = simm.Design(W, H, kinds=KINDS, watch=40, anysink=True, idcell=True); prog = P(CASES); R = d.run(prog, [(i, 0) for i in range(len(CASES))]); bad = 0
    for i, (c, r) in enumerate(zip(CASES, R)):
        ok = bool(r['status'] == 3 and r['sink'] == c[2] and r['word'] == prog.expect(i, 0)) if c[2] is not None else bool(not r['status'] & 1 and r['fail'] == c[3])
        print('%-80s status %d sink %2d word %04x header %3d fail %d  %s' % (c[4], r['status'], r['sink'], r['word'], r['setup'], r['fail'], 'OK' if ok else 'FAILED')); bad += not ok
    print('SCOUT-ID RESULT %s cases=%d bad=%d' % ('PASS' if not bad else 'FAIL', len(CASES), bad))
if __name__ == '__main__': main()
