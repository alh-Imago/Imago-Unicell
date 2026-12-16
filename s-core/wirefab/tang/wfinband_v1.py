#!/usr/bin/env python3
"""wfinband_v1.py (ledger #2052): the IN-BAND slice command in the RTL simulation (gen_grid_v18 --slicein 4,8 --sliceout --inband, fork on cell 14, wfgrid_sim_v16): the source word is [data (13 bits)] [3-bit operation at the bottom]: the header of the route from the source carries operation 7 ("take it from the stream"), the stage strips the first three bits and fills the end of the frame with three zeros. Program: x = a + b with a in cell 4 and b in cell 8 (both in-band, different operations), sinks 13 and 14.
  A  every operation 0..7 on source a (b with operation 0): the sinks hold op(a) + b, where op works on the 16-bit frame (the data in the low 13 bits, three zero bits above)
  B  both sources in-band at once (operations a: 1..6, b: 7 - op)
  C  the bit pattern of the data: all zeros, all ones (0x1fff), 1, 0x1000 (top data bit)
  D  stalling modes 1, 3, 5, 7
  E  the same program with the header operations (not in-band) still right: the build keeps the earlier behaviour
  python3 wfinband_v1.py"""
import os, sys, random
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import wfgrid_sim_v16 as simm, wfprog_v8 as wp
W, H, N = 5, 4, 16; M = (1 << N) - 1
def sl(op, v): return wp.slice_word(op, v, N)
P = wp.Program('program add2\nwidth 16\nsource a\nsource b\ncore x = add a b\nsink x\nsink2 x\n')
class PP(wp.PlacedProgram):
    """the inputs are (value, op) pairs per source; the source word is value << 3 | op; the header of an in-band source carries operation 7"""
    def __init__(s, inb, *a, **k):
        super().__init__(*a, **k); s.inb = inb
        for h, (src, dst, port, *fk) in enumerate(s.p.headers()):
            if src in inb and not fk: s.script[h] |= 7 << 22
    def expect(s, i, _): return model(s.inputs[i], s.inb)
    def expect2(s, i, _): return model(s.inputs[i], s.inb)
    def per_run(s, i, _): return [(0x80 + s.place[n], ((s.inputs[i][n][0] << 3) | s.inputs[i][n][1]) if n in s.inb else s.inputs[i][n]) for n in s.p.sources]
def model(i, inb):
    v = {}
    for n in 'ab':
        x = i[n]
        v[n] = sl(x[1], x[0]) if n in inb else x
    return (v['a'] + v['b']) & M
def run(d, I, inb, mode=0):
    pp = PP(inb, P, {'a': 4, 'b': 8, 'x': 14}, 13, W, H, I, sink2_cell=14); R = d.run(pp, [(i, 0) for i in range(len(I))], mode=mode); good = True
    for i, q in enumerate(R): good &= q['status'] == 3 and q['word'] == model(I[i], inb) and q['word2'] == model(I[i], inb) and q['fork']
    return good, R
def main():
    d = simm.Design(W, H, watch=40, anysink=True, idcell=True, fork=[14], slicein=[4, 8], sliceout=True, inband=True); bad = 0; r = random.Random(4)
    def say(name, good, R): nonlocal bad; bad += not good; print('%-52s %s (data phase %d clocks, header %d)' % (name, 'OK' if good else 'FAILED', R[0]['data'], R[0]['setup']))
    vals = lambda: [r.randrange(1 << 13) for _ in range(6)] + [0, 0x1fff, 1, 0x1000]
    for op in range(8): I = [{'a': (v, op), 'b': r.randrange(1 << 16)} for v in vals()]; g, R = run(d, I, {'a'}); say('A in-band op %d on source a' % op, g, R)
    for op in range(1, 7): I = [{'a': (v, op), 'b': (r.randrange(1 << 13), 7 - op)} for v in vals()]; g, R = run(d, I, {'a', 'b'}); say('B both in-band: a op %d, b op %d' % (op, 7 - op), g, R)
    for mode in (1, 3, 5, 7): I = [{'a': (v, 3), 'b': (r.randrange(1 << 13), 4)} for v in vals()]; g, R = run(d, I, {'a', 'b'}, mode=mode); say('D both in-band (3, 4), stall mode %d' % mode, g, R)
    I = [{'a': r.randrange(1 << 16), 'b': r.randrange(1 << 16)} for _ in range(6)]; g, R = run(d, I, set()); say('E no in-band source (plain words)', g, R)
    print('INBAND RESULT %s bad=%d' % ('PASS' if not bad else 'FAIL', bad))
if __name__ == '__main__': main()
