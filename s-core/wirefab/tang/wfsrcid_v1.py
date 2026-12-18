#!/usr/bin/env python3
"""wfsrcid_v1.py (ledger #2078): the DESTINATION ID IN THE SOURCE'S OWN STREAM in the RTL simulation (gen_grid_v26 --srcid, wfgrid_sim_v24). Grid 6 x 4, sources at cells 0, 3 and 6, sinks at 8, 19, 22 holding IDs 5, 3, 9 (bits 24:16 of their table word, as in #2035). Header entries with port 7 take the ID from bits 7:0 of the source's word; the config word has bit 14 set, so the stream starts at bit 8. Each case: the sink that answered, the word it captured (the stream without the ID byte), the header clocks.
Cases: 1-3 each ID reached from one source; 4 two sources, two IDs, in one run; 5 same ID twice (refused by the sink that holds a path); 6 an ID on no sink (refused); 7 the same source word and a table of IDs swapped (the ID follows the sink, the data does not change); 8 port 6 with the ID in the entry still works in the same run as port 7; 9 bit 14 clear and a normal word: the run is a v25 run (stream from bit 0).
  python3 wfsrcid_v1.py"""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import wfgrid_sim_v24 as simm
W, H = 6, 4; KINDS = 'SWWSWW' + 'SWKWWW' + 'WWWWWW' + 'WKWWKW'; SRCS = [0, 3, 6]; SLEN = 15      # slen 15 = 16 stream bits after the ID
def data(c): return ((c * 2711 + 0x1234) & 0xffff)
def sword(c, sid): return (data(c) << 8) | sid      # ID in the low byte, the stream above it
def ent(s, port, dst, last, idm=0): return (s << 8) | (port << 18) | (idm << 21) | dst | (last << 31)
class P:
    def __init__(self, cases): self.cases = cases
    def fixed(self): return []
    def per_run(self, sid, _):
        tab, L, ids, cfg = self.cases[sid][0], self.cases[sid][1], self.cases[sid][5], self.cases[sid][6]
        tw = [(0x40 + c, ((0x100 | tab[c]) << 16) if c in tab else 0) for c in range(W * H)]
        sw = [(0x80 + k, (sword(k, ids[k]) if cfg & (1 << 14) else (data(k) | 0)) if k in SRCS else 0) for k in range(W * H)]
        return tw + sw + [(0xC0, SLEN | cfg)] + [(h, ent(s, p, d, 1 if h == len(L) - 1 else 0, im)) for h, (s, p, d, im) in enumerate(L)]
    def expect(self, sid, _):
        L = self.cases[sid][1]; s = L[-1][0]; return data(s)
BASE = {8: 5, 19: 3, 22: 9}; IDS = {0: 3, 3: 9, 6: 5}; B14 = 1 << 14
CASES = [(BASE, [(0, 7, 0, 0)], 19, None, 'source 0 carries ID 3 -> cell 19 (not the nearest sink)', IDS, B14),
         (BASE, [(3, 7, 0, 0)], 22, None, 'source 3 carries ID 9 -> cell 22', IDS, B14),
         (BASE, [(6, 7, 0, 0)], 8, None, 'source 6 carries ID 5 -> cell 8', IDS, B14),
         (BASE, [(6, 7, 0, 0), (0, 7, 0, 0)], 19, None, 'two sources, IDs 5 and 3, one run: last sink 19', IDS, B14),
         (BASE, [(6, 7, 0, 0), (0, 7, 0, 0)], None, 1, 'both sources carry ID 5: the second is refused by the sink', {0: 5, 3: 9, 6: 5}, B14),
         (BASE, [(0, 7, 0, 0)], None, 0, 'source 0 carries ID 77 (no sink holds it): refused', {0: 77, 3: 9, 6: 5}, B14),
         ({8: 5, 22: 3, 19: 9}, [(0, 7, 0, 0)], 22, None, 'IDs 3 and 9 swapped on the sinks: the same word (ID 3) now reaches cell 22', IDS, B14),
         (BASE, [(6, 7, 0, 0), (0, 6, 3, 0)], 19, None, 'port 7 and port 6 (ID in the entry) in one run: both work', IDS, B14),
         (BASE, [(0, 6, 3, 0)], 19, None, 'bit 14 clear, port 6, a plain word (stream from bit 0): a v25 run', IDS, 0)]
def main():
    d = simm.Design(W, H, kinds=KINDS, watch=40, anysink=True, idcell=True, srcid=True); prog = P(CASES); R = d.run(prog, [(i, 0) for i in range(len(CASES))]); bad = 0
    for i, (c, r) in enumerate(zip(CASES, R)):
        ok = bool(r['status'] == 3 and r['sink'] == c[2] and r['word'] == prog.expect(i, 0)) if c[2] is not None else bool(not r['status'] & 1 and r['fail'] == c[3])
        print('%-84s status %d sink %2d word %04x (want %04x) header %3d fail %d  %s' % (c[4], r['status'], r['sink'], r['word'], prog.expect(i, 0), r['setup'], r['fail'], 'OK' if ok else 'FAILED')); bad += not ok
    print('SRCID RESULT %s cases=%d bad=%d' % ('PASS' if not bad else 'FAIL', len(CASES), bad)); sys.exit(1 if bad else 0)
if __name__ == '__main__': main()
