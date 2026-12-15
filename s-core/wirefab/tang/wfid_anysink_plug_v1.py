#!/usr/bin/env python3
"""wfid_anysink_plug_v1.py (ledger #2029): the any-sink route on the 16 x 4 plugboard geometry of #2012 to #2014 (8 sources S on the top row, 8 sinks K on the bottom row, plain wire cells between, lock slots 1+1 = the card cell). The same random source sets and orders as the NAMED test B of wfgrid_plug_host_v1.py (seeds 500+s), but each header is an ANY-SINK header (bit 21): the wave takes whichever free sink it reaches first. Counts per m (2..8 at once) in how many of the seeds all headers lock and the last word is right. Simulation only.
  python3 wfid_anysink_plug_v1.py [--seeds 10] [--n 8]"""
import os, sys, random
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import wfgrid_sim_v7 as simm
a = sys.argv[1:]; opt = lambda n, d: int(a[a.index(n) + 1]) if n in a else d
n, seeds, W, H = opt('--n', 8), opt('--seeds', 10), 16, 4; NAMED = '--named' in a   # --named: the same cell and top, but the headers name the sink by cell number (bit 21 = 0): must reproduce the committed named results
ins = [2 * i for i in range(n)]; outs = [(H - 1) * W + 2 * j + 1 for j in range(n)]
kinds = ''.join('S' if c in ins else 'K' if c in outs else 'W' for c in range(W * H))
scen = []
for m in range(2, n + 1):
    for s in range(seeds):
        rnd = random.Random(500 + s); I = rnd.sample(range(n), m); O = rnd.sample(range(n), m); scen.append([(ins[i], outs[j]) for i, j in zip(I, O)])
class P:
    def word(self, c): return (c * 37 + 11) & 255
    def fixed(self): return [(0x40 + k, 0) for k in range(W * H)] + [(0x80 + k, self.word(k) if k in ins else 0) for k in range(W * H)] + [(0xC0, 7)]
    def per_run(self, sid, _): L = scen[sid]; return [(h, (s << 8) | (2 << 18) | (0 if NAMED else (1 << 21)) | (d if NAMED else 0) | ((1 << 31) if h == len(L) - 1 else 0)) for h, (s, d) in enumerate(L)]
    def expect(self, sid, _): return self.word(scen[sid][-1][0])
prog = P(); d = simm.Design(W, H, kinds=kinds, watch=40, anysink=True); seen = []; orig = d._exec
def ex(*x, **k): o = orig(*x, **k); seen.append(o); return o
d._exec = ex
R = d.run(prog, [(i, 0) for i in range(len(scen))]); k = 0
for m in range(2, n + 1):
    rr = R[k:k + seeds]; k += seeds
    locked = sum(1 for r in rr if r['status'] & 1); good = sum(1 for i, r in enumerate(rr) if (r['status'] & 1) and (r['status'] & 2) and not r['stalled'] and r['word'] == prog.expect(k - seeds + i, 0))
    leak = sum(1 for r in rr if r['status'] & 4)
    print(('NAMED   ' if NAMED else 'ANY-SINK ') + '%d at once, %d seeds: all %d locked in %d runs; the last word right in %d runs; leftover-state flag in %d runs' % (m, seeds, m, locked, good, leak), flush=True)
print('ties seen (two sinks answering in the same clock, one granted) over all runs: %d' % sum(sum(1 for ln in o.splitlines() if ln.startswith('ANYSINK_HDR') and ln.split()[-1].count('1') > 1) for o in seen))
