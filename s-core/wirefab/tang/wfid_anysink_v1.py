#!/usr/bin/env python3
"""wfid_anysink_v1.py (ledger #2029): first experiment for part two of the header ID: the ANY-SINK route (header bit 21 set, port 2): the wave goes to whichever armed sink it reaches first, and the stream carries the ID with it (high byte of the 16-bit word). RTL simulation only (gen_grid_v9, wfgrid_sim_v7).
  python3 wfid_anysink_v1.py
Grid 6 x 4: sources S at cells 0 and 3 (top row), sinks K at cells 8, 19, 22, plain wire cells elsewhere. Checks: (1) one any-sink route from each source: it locks, the word arrives whole (ID byte + payload byte) and the sink that took it is the nearest one; (2) two routes in one script: the second must take a DIFFERENT sink than the first (the first is held); (3) counts the ties (two sinks answering in the same clock) from the ANYSINK_HDR lines of the simulation."""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import wfgrid_sim_v7 as simm

W, H = 6, 4
KINDS = 'SWWSWW' + 'WWKWWW' + 'WWWWWW' + 'WKWWKW'
SRCS = [c for c, k in enumerate(KINDS) if k == 'S']; SNKS = [c for c, k in enumerate(KINDS) if k == 'K']

class AnyProg:
    def __init__(self, scen, named=False): self.scen, self.named = scen, named
    def word(self, cell): return ((0xA0 + cell) << 8) | ((cell * 37 + 11) & 255)       # ID byte on top, payload byte below
    def fixed(self): return [(0x40 + k, 0) for k in range(W * H)] + [(0x80 + k, self.word(k) if k in SRCS else 0) for k in range(W * H)] + [(0xC0, 15)]
    def per_run(self, sid, _):
        L = self.scen[sid]; return [(h, (s << 8) | (2 << 18) | (1 << 21 if not self.named else 0) | ((8 if self.named else 0)) | ((1 << 31) if h == len(L) - 1 else 0)) for h, s in enumerate(L)]
    def expect(self, sid, _): return self.word(self.scen[sid][-1])

def dist(c, d):
    q1, r1, q2, r2 = c % W, c // W, d % W, d // W; dq, dr = q2 - q1, r2 - r1; return max(abs(dq), abs(dr), abs(dq + dr))

def main():
    scen = [[s] for s in SRCS] + [[3, 0], [0, 3]]; prog = AnyProg(scen)
    d = simm.Design(W, H, kinds=KINDS, watch=40, anysink=True); seen = []; orig = d._exec
    def ex(*a, **k): o = orig(*a, **k); seen.append(o); return o
    d._exec = ex
    R = d.run(prog, [(i, 0) for i in range(len(scen))]); bad = 0; sinkof = {}
    for i, (L, r) in enumerate(zip(scen, R)):
        right = bool(r['status'] & 1 and r['status'] & 2 and not r['stalled'] and r['word'] == prog.expect(i, 0))
        s = L[-1]; near = min(dist(s, k) for k in SNKS); nearest = [k for k in SNKS if dist(s, k) == near]
        if len(L) == 1: sinkof[s] = r['sink']
        note = ''
        if len(L) == 1 and r['sink'] not in nearest: note = '  NOT the nearest sink (nearest: %s)' % nearest; right = False
        if len(L) == 2 and r['sink'] == sinkof.get(L[0]): note = '  took the same sink as the first route'; right = False
        print('route %-8s status %d sink cell %2d word %04x (expected %04x) header phase %d clocks%s  %s' % ('+'.join(map(str, L)), r['status'], r['sink'], r['word'], prog.expect(i, 0), r['setup'], note, 'OK' if right else 'FAILED'))
        bad += not right
    dbl = sum(sum(1 for ln in o.splitlines() if ln.startswith('ANYSINK_HDR') and ln.split()[-1].count('1') > 1) for o in seen)
    print('ties seen (two sinks answering in the same clock, one granted): %d' % dbl)
    print('ANYSINK RESULT %s routes=%d bad=%d ties=%d' % ('PASS' if not bad else 'FAIL', len(scen), bad, dbl))
if __name__ == '__main__': main()
