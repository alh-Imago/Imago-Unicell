#!/usr/bin/env python3
"""wfstrip_v1.py (ledger #2058): STEPS 2 AND 3 of the marker system in the RTL simulation (gen_grid_v21 --flag2, wfgrid_sim_v19): several command groups in one frame, each stage taking its own, and different commands on the two paths of a fork. 5 x 4 cells, fork cells 14 and 9, slice stages on the source cells 3, 4, 8, program add3 (x = a + b, y = x + c, sink y, sink2 x), 20-bit source words.
Word layout (least significant bit first): [source group, if STRIP][NG command groups][data]. STRIP: every source takes the operation of its own in-slice stage from its first group and does not send it. STEER: at the core x (both outputs in use) the first command group goes to the fork output (sink 2) only, the next to the normal output (sink 1). The command groups of b and c are dropped by the cores, whatever they say.
  A  NG 2, strip, steer: three stages each take their own group (the source stages, sink 2 = group 1 of a, sink 1 = group 2 of a), random operations, 8 configurations
  B  NG 1, strip, steer: sink 2 takes the group, sink 1 has none
  C  NG 1, strip, no steer: both sinks take the same group (the v20 behaviour), with the source stages stripping
  D  NG 2, strip, no steer: both sinks take the first group, the second is ignored
  E  NG 1, no strip, no steer: v20 words (the first group goes to both sinks, the source stages use the header: none here)
  F  NG 2, strip, steer, the sinks stalling (modes 1, 3, 5, 7, 8, 9)
  G  a program with ONE sink (no fork output): NG 1 and NG 2, strip: the source stage takes one group, the sink the next
  H  regression: an ordinary program (not framed) with header slices on the sinks
  python3 wfstrip_v1.py"""
import os, sys, random
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import wfgrid_sim_v19 as simm, wfprog_v9 as wp
W, H = 5, 4; WIDTH = 20; PL = {'a': 4, 'b': 8, 'c': 3, 'x': 14, 'y': 9}; SRC = ('a', 'b', 'c')
TXT2 = 'program add3s\nwidth %d\nsource a\nsource b\nsource c\ncore x = add a b\ncore y = add x c\nsink y\nsink2 x\n' % WIDTH
TXT1 = 'program add3s\nwidth %d\nsource a\nsource b\nsource c\ncore x = add a b\ncore y = add x c\nsink y\n' % WIDTH
class SP(wp.PlacedProgram):
    """inputs[i] = {'data': {s: value}, 'src': {s: op}, 'groups': {s: [g...]}}"""
    def __init__(self, text, inputs, ng, strip, steer, two=True):
        self.ng, self.strip, self.steer = ng, strip, steer
        super().__init__(wp.Program(text), PL, 13, W, H, inputs, sink2_cell=19 if two else None)
        self.n = WIDTH - (3 if strip else 0); self.D = self.n - 3 * ng; self.two = two
    def fixed(self):
        f = super().fixed(); assert f[-1][0] == wp.A_CFG
        return f[:-1] + [(wp.A_CFG, (self.n - 1) | 0x100 | (self.ng << 9) | (int(self.strip) << 12) | (int(self.steer) << 13))]
    def per_run(self, i, _):
        out = []
        for s in SRC:
            e = self.inputs[i]; bits = ([e['src'][s]] if self.strip else []) + list(e['groups'][s])[:self.ng]
            word = 0
            for j, g in enumerate(bits): word |= (g & 7) << (3 * j)
            word |= (e['data'][s] & ((1 << self.D) - 1)) << (3 * len(bits)); out.append((wp.A_SRC + self.place[s], word))
        return out
    def _ops(self, i):
        g = self.inputs[i]['groups']['a'][:self.ng]
        if not self.two: return (g[0] if g else 0), 0
        if self.steer: return (g[1] if len(g) > 1 else 0), (g[0] if g else 0)       # sink 1, sink 2
        return (g[0] if g else 0), (g[0] if g else 0)
    def _xy(self, i):
        e = self.inputs[i]; D = self.D; m = (1 << D) - 1
        v = {s: wp.slice_word(e['src'][s] if self.strip else 0, e['data'][s] & m, D) for s in SRC}
        x = (v['a'] + v['b']) & m; return x, (x + v['c']) & m
    def expect(self, i, _): x, y = self._xy(i); return wp.slice_word(self._ops(i)[0], y, self.D)
    def expect2(self, i, _): x, y = self._xy(i); return wp.slice_word(self._ops(i)[1], x, self.D)
def main():
    d = simm.Design(W, H, watch=40, anysink=True, idcell=True, fork=[14, 9], sliceout=True, slicein=[3, 4, 8], framed=True, flag2=True); bad = 0; r = random.Random(11)
    def mk(ng, n=6):
        out = []
        for _ in range(n): out.append({'data': {s: r.randrange(1 << 20) for s in SRC}, 'src': {s: r.randrange(0, 7) for s in SRC}, 'groups': {s: [r.randrange(0, 8) for _ in range(3)] for s in SRC}})
        out[0]['data'] = {s: 0 for s in SRC}; out[1]['data'] = {s: (1 << 20) - 1 for s in SRC}
        return out
    def run(name, text, ng, strip, steer, two=True, mode=0, I=None):
        nonlocal bad; I = I or mk(ng); P = SP(text, I, ng, strip, steer, two); R = d.run(P, [(i, 0) for i in range(len(I))], mode=mode)
        good = all(q['status'] == 3 and q['word'] == P.expect(i, 0) and (not two or q['word2'] == P.expect2(i, 0)) for i, q in enumerate(R)); bad += not good
        print('%-64s %s (data phase %d, header %d clocks)' % (name, 'OK' if good else 'FAILED', R[0]['data'], R[0]['setup']))
        if not good:
            for i, q in enumerate(R[:3]): print('    run %d: got %x/%s want %x/%s status %d' % (i, q['word'], '%x' % q['word2'] if q['word2'] is not None else '-', P.expect(i, 0), '%x' % P.expect2(i, 0) if two else '-', q['status']))
    for k in range(8): run('A NG 2, strip, steer, configuration %d' % k, TXT2, 2, True, True)
    for k in range(3): run('B NG 1, strip, steer, configuration %d' % k, TXT2, 1, True, True)
    for k in range(3): run('C NG 1, strip, no steer, configuration %d' % k, TXT2, 1, True, False)
    for k in range(3): run('D NG 2, strip, no steer, configuration %d' % k, TXT2, 2, True, False)
    for k in range(3): run('E NG 1, no strip, no steer, configuration %d' % k, TXT2, 1, False, False)
    for mode in (1, 3, 5, 7, 8, 9): run('F NG 2, strip, steer, stall mode %d' % mode, TXT2, 2, True, True, mode=mode)
    for ng in (1, 2): run('G one sink, NG %d, strip' % ng, TXT1, ng, True, True, two=False)
    P = wp.Program('program add3\nwidth 16\nsource a\nsource b\nsource c\ncore x = add a b\ncore y = add x c\nsink y slice negate\nsink2 x slice not\n')
    I = [{'a': r.randrange(1 << 16), 'b': r.randrange(1 << 16), 'c': r.randrange(1 << 16)} for _ in range(6)]
    pp = wp.PlacedProgram(P, PL, 13, W, H, I, sink2_cell=19); R = d.run(pp, [(i, 0) for i in range(len(I))])
    good = all(q['status'] == 3 and q['word'] == pp.expect(i, 0) and q['word2'] == pp.expect2(i, 0) for i, q in enumerate(R)); bad += not good
    print('%-64s %s (data phase %d, header %d clocks)' % ('H not framed, header slices (negate, not)', 'OK' if good else 'FAILED', R[0]['data'], R[0]['setup']))
    print('STRIP RESULT %s bad=%d' % ('PASS' if not bad else 'FAIL', bad))
if __name__ == '__main__': main()
