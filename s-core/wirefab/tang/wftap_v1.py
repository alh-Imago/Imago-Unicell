#!/usr/bin/env python3
"""wftap_v1.py (ledger #2045): the TAP after compute 1 in the RTL simulation (fork build, fork hardware on cell 14, gen_grid_v13 --fork 14): the program add3_tap (a + b -> x, x + c -> y, sink y) with `sink2 x`: the second sink receives the stream of the FIRST adder, the first sink the final result.
  A  placements from the placer (3 of them), 6 input sets each, mode 0: sink 1 = a+b+c, sink 2 = a+b, status 3
  B  the sinks stalling (modes 1, 3, 5, 7) and the slow second sink (mode 8 on the multicast build): both words right
  C  the SAME program with the tap moved to the result (sink2 y): the second sink now holds a+b+c: the copy depends on where it is taken
  python3 wftap_v1.py"""
import os, sys, random
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import wfgrid_sim_v11 as simm, wfprog_v5 as wp, wfplace_v3 as pl
W, H = 5, 4
BASE = 'program add3\nwidth 16\nsource a\nsource b\nsource c\ncore x = add a b\ncore y = add x c\nsink y\n'
def ins(n, seed):
    r = random.Random(seed); return [{'a': r.randrange(1 << 14), 'b': r.randrange(1 << 14), 'c': r.randrange(1 << 14)} for _ in range(n)]
def main():
    d = simm.Design(W, H, watch=40, anysink=True, idcell=True, fork=[14]); bad = 0; I = ins(6, 3)
    def chk(name, R, pp, extra=''):
        nonlocal bad; good = all(r['status'] == 3 and r['word'] == pp.expect(i, 0) and r['word2'] == pp.expect2(i, 0) and r['fork'] for i, r in enumerate(R)); bad += not good
        print('%s: %s %s' % (name, 'OK' if good else 'FAILED', extra)); return good
    P = wp.Program(BASE + 'sink2 x\n'); found = []
    for seed in range(1, 9):
        r = pl.place(P, W, H, 'F' * 20, seed, (), [14])
        if r and r not in found: found.append(r)
        if len(found) == 3: break
    print('A  tap after compute 1, %d placements' % len(found))
    for k, (place, sc, s2) in enumerate(found):
        pp = wp.PlacedProgram(P, place, sc, W, H, I, sink2_cell=s2); R = d.run(pp, [(i, 0) for i in range(len(I))])
        chk('   placement %d (x@%d y@%d, sink %d, second sink %d)' % (k + 1, place['x'], place['y'], sc, s2), R, pp, '(sink 1 e.g. %04x = a+b+c, sink 2 %04x = a+b; header %d clocks)' % (R[0]['word'], R[0]['word2'], R[0]['setup']))
    place, sc, s2 = found[0]; pp = wp.PlacedProgram(P, place, sc, W, H, I[:3], sink2_cell=s2)
    print('B  stalling')
    for mode in (1, 3, 5, 7, 8, 9):
        R = d.run(pp, [(i, 0) for i in range(3)], mode=mode); chk('   mode %d' % mode, R, pp, '(data phase %d clocks)' % R[0]['data'])
    print('C  the same cells, the tap on the result instead (sink2 y: needs y on the fork cell, so placed again)')
    P2 = wp.Program(BASE + 'sink2 y\n'); r2 = pl.place(P2, W, H, 'F' * 20, 1, (), [14]); pp2 = wp.PlacedProgram(P2, r2[0], r2[1], W, H, I[:3], sink2_cell=r2[2]); R = d.run(pp2, [(i, 0) for i in range(3)])
    ok = chk('   tap on y', R, pp2, '(second sink %04x = the result; the tap after compute 1 gave %04x for the same inputs)' % (R[0]['word2'], pp.expect2(0, 0))) and R[0]['word2'] != pp.expect2(0, 0)
    print('TAP RESULT %s bad=%d' % ('PASS' if not bad else 'FAIL', bad))
if __name__ == '__main__': main()
