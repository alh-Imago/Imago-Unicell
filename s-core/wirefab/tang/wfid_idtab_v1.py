#!/usr/bin/env python3
"""wfid_idtab_v1.py (ledger #2031): the sink ID table in the RAM (gen_grid_v11 --anysink --idtab 16, wfgrid_sim_v9, preloader record wfres_v2). Grid 6 x 4, sources at cells 0 and 3, sinks at cells 8, 19, 22. The host rewrites table words between runs (an external device moved a connection) and the SAME built grid follows: no rebuild.
  python3 wfid_idtab_v1.py"""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import wfgrid_sim_v9 as simm, wfres_v2 as res
W, H, N = 6, 4, 16; KINDS = 'SWWSWW' + 'WWKWWW' + 'WWWWWW' + 'WKWWKW'; SRCS = [0, 3]
def word(c): return ((0xA0 + c) << 8) | ((c * 37 + 11) & 255)
BASE = {5: 8, 3: 19, 9: 22}
def table(m): r = res.SinkRecord(m, N); return r.words()
class P:
    def __init__(self, cases): self.cases = cases
    def fixed(self): return [(0x40 + k, 0) for k in range(W * H)] + [(0x80 + k, word(k) if k in SRCS else 0) for k in range(W * H)] + [(0xC0, 15)]
    def per_run(self, sid, _):
        m, L = self.cases[sid][0], self.cases[sid][1]; ents = [(h, (s << 8) | (5 << 18) | i | ((1 << 31) if h == len(L) - 1 else 0)) for h, (s, i) in enumerate(L)]
        return table(m) + ents      # the table is rewritten before every run
    def expect(self, sid, _): return word(self.cases[sid][1][-1][0])
# (table, script, expected sink or None, failing header, text)
CASES = [(BASE, [(0, 3)], 19, None, 'table as built: source 0 to ID 3 -> cell 19'),
         ({5: 8, 3: 22, 9: 19}, [(0, 3)], 22, None, 'the device re-pinned ID 3 to cell 22 (one RAM word): same ID now -> cell 22'),
         ({5: 19, 3: 8, 9: 22}, [(3, 5)], 19, None, 'IDs 5 and 3 swapped: source 3 to ID 5 -> cell 19'),
         ({5: 19, 3: 8, 9: 22}, [(3, 5), (0, 3)], 8, None, 'swapped table, two routes (ID 5 then ID 3): last sink 8'),
         ({5: 8, 3: 19}, [(0, 9)], None, 0, 'ID 9 removed from the table: refused'),
         ({5: 8, 3: 1, 9: 22}, [(0, 3)], None, 0, 'ID 3 points at cell 1 (a wire, not a sink): refused'),
         ({5: 8, 3: 8, 9: 22}, [(3, 5), (0, 3)], None, 1, 'two IDs pointing at the same sink: the second is refused (taken)')]
def main():
    d = simm.Design(W, H, kinds=KINDS, watch=40, anysink=True, idtab=N); prog = P(CASES); R = d.run(prog, [(i, 0) for i in range(len(CASES))]); bad = 0
    for i, (c, r) in enumerate(zip(CASES, R)):
        ok = bool(r['status'] == 3 and r['sink'] == c[2] and r['word'] == prog.expect(i, 0)) if c[2] is not None else bool(not r['status'] & 1 and r['fail'] == c[3])
        print('%-70s status %d sink %2d word %04x header %3d fail %d  %s' % (c[4], r['status'], r['sink'], r['word'], r['setup'], r['fail'], 'OK' if ok else 'FAILED')); bad += not ok
    rec = res.SinkRecord(BASE, N); chk = [rec.request(3, 'a') == ('ok', 19), rec.repin(3, 22) == ('busy', 'a'), rec.remove(3) == ('busy', 'a')]; rec.release(3)
    chk += [rec.repin(3, 22) == ('ok', 22), rec.word(3) == (0xC8 + 3, 0x100 | 22), rec.word(7) == (0xC8 + 7, 0), len(rec.words()) == N]
    print('preloader record: a busy ID cannot be re-pinned or removed, a free one can; RAM words right: %s' % ('OK' if all(chk) else 'FAILED %s' % chk)); bad += not all(chk)
    print('IDTAB RESULT %s cases=%d bad=%d' % ('PASS' if not bad else 'FAIL', len(CASES) + 1, bad))
if __name__ == '__main__': main()
