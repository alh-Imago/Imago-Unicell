#!/usr/bin/env python3
"""wfsrcid_flag_v1.py (ledger #2078): the source-carried ID on the 5 x 4 FLAG2 build (gen_grid_v26 --srcid with --flag2 --ebufreg --ids2 --idgroup, fork cells 7,12,6,13,8, slices on every cell) as a DIFFERENTIAL test. For random source words and three stream formats (plain; framed, one command group; framed with STRIP, so the source also takes its own slice operation from the stream) a direct route source -> sink is run two ways on the same build: (A) reference: header port 6 with the ID in the entry, config bit 14 clear, the word WITHOUT an ID byte; (B) port 7, config bit 14 set, the same word with the ID byte in front. Right = the captured word, the status and the sink are equal, and equal to (C) the same reference on the v25 build (no --srcid) for the words. Routes: corner 0 -> corner 19, F cell 5 -> F cell 13 (a fork cell as sink), corner 0 -> F cell 12.
  python3 wfsrcid_flag_v1.py"""
import os, sys, random
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
os.environ['WF_IDGROUP'] = '1'
import wfgrid_sim_v24 as S4, wfgrid_sim_v23 as S3
W, H = 5, 4; kinds = 'IFFFFFFFFFFFFFFFFFFI'; fc = [7, 12, 6, 13, 8]; sl = list(range(20))
KW = dict(watch=40, anysink=True, idcell=True, fork=fc, slicein=sl, sliceout=True, framed=True, flag2=True, ebufreg=True, ids2=True)
d4 = S4.Design(W, H, kinds=kinds, srcid=True, **KW); d3 = S3.Design(W, H, kinds=kinds, **KW)
SLEN = 15
FMT = {'plain': (0, 0), 'framed': (1 << 8 | 1 << 9, 0), 'framed+strip': (1 << 8 | 1 << 9 | 1 << 12, 3)}   # (config bits, extra leading bits in the reference word)
def ent(s, port, dst): return (s << 8) | (port << 18) | dst | (1 << 31)
class P:
    def __init__(self, src, snk, sid, word, cfg, mode):
        self.src, self.snk, self.sid, self.word, self.cfg, self.mode = src, snk, sid, word, cfg, mode      # mode 'A' reference, 'B' port 7
    def fixed(self): return []
    def per_run(self, x, y):
        tw = [(0x40 + c, ((0x100 | self.sid) << 16) if c == self.snk else 0) for c in range(W * H)]
        w = (self.word << 8 | self.sid) if self.mode == 'B' else self.word
        sw = [(0x80 + c, w if c == self.src else 0) for c in range(W * H)]
        cfg = SLEN | self.cfg | ((1 << 14) if self.mode == 'B' else 0)
        return tw + sw + [(0xC0, cfg), (0, ent(self.src, 7 if self.mode == 'B' else 6, 0 if self.mode == 'B' else self.sid))]
    def expect(self, x, y): return None
random.seed(2078); bad = 0; n = 0
for (src, snk, sid) in ((0, 19, 7), (5, 13, 9), (0, 12, 200)):
    for name, (cfg, extra) in FMT.items():
        for t in range(3):
            word = random.getrandbits(16 + extra) if name != 'plain' else random.getrandbits(16)
            if name == 'framed+strip': word = (word & ~7) | random.choice([0, 1, 2, 3, 4, 5, 6])      # slice operation of the source stage (not 7)
            if name != 'plain': word &= ~(0 if True else 0)
            ra = d4.run(P(src, snk, sid, word, cfg, 'A'), [(0, 0)])[0]; rb = d4.run(P(src, snk, sid, word, cfg, 'B'), [(0, 0)])[0]; rc = d3.run(P(src, snk, sid, word, cfg, 'A'), [(0, 0)])[0]
            f = lambda r: (r['status'], r['sink'], r['word']); ok = f(ra) == f(rb) == f(rc) and ra['status'] == 3 and ra['sink'] == snk
            bad += not ok; n += 1
            print('%d -> %2d id %3d %-13s word %05x: A %s  B %s  v25 %s  header A/B %d/%d  %s' % (src, snk, sid, name, word, f(ra), f(rb), f(rc), ra['setup'], rb['setup'], 'OK' if ok else 'FAILED'), flush=True)
print('SRCID-FLAG RESULT %s cases=%d bad=%d' % ('PASS' if not bad else 'FAIL', n, bad)); sys.exit(1 if bad else 0)
