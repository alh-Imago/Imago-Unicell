#!/usr/bin/env python3
"""wfframed_v2.py (ledger #2056): the groups of wfframed_v1.py (left as is) on the HEADER FLAG build (gen_grid_v20 --flag, wfgrid_sim_v18): the same programs, the same expected words; the command bits are now told apart by the flag, not by a counter. Was: FRAMED streams in the RTL simulation (gen_grid_v19 --fork 14,9 --sliceout --framed, wfgrid_sim_v17): the first three bits of every stream are a COMMAND; the cores (on fork cells 14 and 9) forward the command of input a and drop that of input b; the sinks use the command that reaches them as the operation of their out-slice and keep the data bits (13) only. Program add3: x = a + b (cell 14), y = x + c (cell 9), sink y (cell 13), second sink = the tap after x (cell 19).
  A  every command 0..7 on source a (b and c carry other, different commands that must be dropped): sink 1 = op(a+b+c), sink 2 = op(a+b) over 13 data bits (a command passes through TWO cores to sink 1, through ONE to sink 2)
  B  the commands of b and c alone (a: none): the sinks stay plain sums
  C  the sinks stalling (modes 1, 3, 5, 7, 8, 9) with command 3
  D  regression: the same build with an ordinary (not framed) program with header slice operations: unchanged
  python3 wfframed_v2.py"""
import os, sys, random
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import wfgrid_sim_v18 as simm, wfprog_v9 as wp
W, H = 5, 4; NAMES = {1: 'not', 2: 'delay', 3: 'negate', 4: 'xor', 5: 'or', 6: 'inc'}
def prog(ca, cb, cc):
    f = lambda c: (' cmd ' + NAMES[c]) if c in NAMES else ''
    return wp.Program('program add3f\nwidth 16\nframed\nsource a%s\nsource b%s\nsource c%s\ncore x = add a b\ncore y = add x c\nsink y\nsink2 x\n' % (f(ca), f(cb), f(cc)))
PL = {'a': 4, 'b': 8, 'c': 3, 'x': 14, 'y': 9}
def run(d, P, I, mode=0):
    pp = wp.PlacedProgram(P, PL, 13, W, H, I, sink2_cell=19); R = d.run(pp, [(i, 0) for i in range(len(I))], mode=mode)
    return all(q['status'] == 3 and q['word'] == pp.expect(i, 0) and q['word2'] == pp.expect2(i, 0) and q['fork'] for i, q in enumerate(R)), R, pp
def main():
    d = simm.Design(W, H, watch=40, anysink=True, idcell=True, fork=[14, 9], sliceout=True, framed=True, flag=True); bad = 0; r = random.Random(7)
    def say(name, good, R): nonlocal bad; bad += not good; print('%-56s %s (data phase %d, header %d clocks)' % (name, 'OK' if good else 'FAILED', R[0]['data'], R[0]['setup']))
    def data(): return [{'a': r.randrange(1 << 13), 'b': r.randrange(1 << 13), 'c': r.randrange(1 << 13)} for _ in range(6)] + [{'a': 0, 'b': 0, 'c': 0}, {'a': 0x1fff, 'b': 0x1fff, 'c': 0x1fff}, {'a': 1, 'b': 0, 'c': 0}, {'a': 0x1000, 'b': 0x1000, 'c': 1}]
    for op in range(8): g, R, pp = run(d, prog(op, r.randrange(1, 7), r.randrange(1, 7)), data()); say('A command %d on a (b, c carry other commands)' % op, g, R)
    for cb, cc in ((3, 0), (0, 5), (6, 2)): g, R, pp = run(d, prog(0, cb, cc), data()); say('B a: none, b: %d, c: %d' % (cb, cc), g, R)
    for mode in (1, 3, 5, 7, 8, 9): g, R, pp = run(d, prog(3, 2, 4), data(), mode=mode); say('C command 3, stall mode %d' % mode, g, R)
    # D: not framed, the same build: header slice operations as before (build framed flag stays off because the program has no `framed`)
    P = wp.Program('program add3\nwidth 16\nsource a\nsource b\nsource c\ncore x = add a b\ncore y = add x c\nsink y slice negate\nsink2 x slice not\n')
    I = [{'a': r.randrange(1 << 16), 'b': r.randrange(1 << 16), 'c': r.randrange(1 << 16)} for _ in range(6)]
    pp = wp.PlacedProgram(P, PL, 13, W, H, I, sink2_cell=19); R = d.run(pp, [(i, 0) for i in range(len(I))])
    good = all(q['status'] == 3 and q['word'] == pp.expect(i, 0) and q['word2'] == pp.expect2(i, 0) for i, q in enumerate(R)); say('D not framed, header slices (negate, not)', good, R)
    print('FLAG RESULT %s bad=%d' % ('PASS' if not bad else 'FAIL', bad))
if __name__ == '__main__': main()
