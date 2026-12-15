#!/usr/bin/env python3
"""wfid_byid_v1.py (ledger #2030): sinks named by ID in the RTL simulation (gen_grid_v10 --anysink --sinkids, wfgrid_sim_v8) plus the preloader's record (wfres_v1). Grid 6 x 4, sources at cells 0 and 3, sinks at cells 8, 19, 22 with IDs 5, 3, 9 (the ID is NOT the cell number and NOT the nearest). Header entry: port 5, dst field = the sink ID.
  python3 wfid_byid_v1.py"""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import wfgrid_sim_v8 as simm, wfres_v1 as res
W, H = 6, 4; KINDS = 'SWWSWW' + 'WWKWWW' + 'WWWWWW' + 'WKWWKW'; SRCS = [0, 3]; IDS = {5: 8, 3: 19, 9: 22}
def word(c): return ((0xA0 + c) << 8) | ((c * 37 + 11) & 255)
class P:
    def __init__(self, scen): self.scen = scen
    def fixed(self): return [(0x40 + k, 0) for k in range(W * H)] + [(0x80 + k, word(k) if k in SRCS else 0) for k in range(W * H)] + [(0xC0, 15)]
    def per_run(self, sid, _): L = self.scen[sid]; return [(h, (s << 8) | (5 << 18) | i | ((1 << 31) if h == len(L) - 1 else 0)) for h, (s, i) in enumerate(L)]
    def expect(self, sid, _): return word(self.scen[sid][-1][0])
# what each scenario should do: (script, expected sink or None = the top must refuse, failing header)
CASES = [([(0, 3)], 19, None, 'source 0 to ID 3 (cell 19, not the nearest sink)'), ([(3, 9)], 22, None, 'source 3 to ID 9 (cell 22)'), ([(0, 5)], 8, None, 'source 0 to ID 5 (cell 8)'),
         ([(3, 5), (0, 3)], 19, None, 'two routes, different IDs'), ([(3, 5), (0, 5)], None, 1, 'second route asks for ID 5 again: taken, refused by the top'), ([(0, 77)], None, 0, 'unknown ID 77: refused by the top')]
def main():
    scen = [c[0] for c in CASES]; d = simm.Design(W, H, kinds=KINDS, watch=40, anysink=True, sinkids=[5, 3, 9]); prog = P(scen)
    R = d.run(prog, [(i, 0) for i in range(len(scen))]); bad = 0
    for i, (c, r) in enumerate(zip(CASES, R)):
        if c[1] is not None: ok = bool(r['status'] == 3 and r['sink'] == c[1] and r['word'] == prog.expect(i, 0))
        else: ok = bool(not r['status'] & 1 and r['fail'] == c[2])
        print('%-62s status %d sink %2d word %04x header %3d clocks fail %d  %s' % (c[3], r['status'], r['sink'], r['word'], r['setup'], r['fail'], 'OK' if ok else 'FAILED')); bad += not ok
    # the preloader's record: refuses before the fabric is tried, releases after a run
    rec = res.SinkRecord(IDS); chk = []
    chk.append(rec.request(3, 'src0') == ('ok', 19)); chk.append(rec.request(3, 'src3') == ('busy', 'src0')); chk.append(rec.request(77) == ('unknown', None))
    chk.append(rec.free() == [5, 9]); rec.release(3); chk.append(rec.free() == [3, 5, 9] and rec.request(3, 'src3') == ('ok', 19))
    print('preloader record (refuses a busy or unknown ID without trying the fabric; a release frees the ID again): %s' % ('OK' if all(chk) else 'FAILED %s' % chk)); bad += not all(chk)
    print('BYID RESULT %s cases=%d bad=%d' % ('PASS' if not bad else 'FAIL', len(CASES) + 1, bad))
if __name__ == '__main__': main()
