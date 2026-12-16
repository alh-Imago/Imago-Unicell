#!/usr/bin/env python3
"""wffork_v1.py (ledger #2038): the FORK in the RTL simulation (gen_grid_v13 --anysink --idcell --fork, cell wf_mut2_v14, core wf_func_v6, wfprog_v4, wfgrid_sim_v11).
Grid 5 x 4 all full cells, the fork hardware only on cell 14 (--fork 14); the add3 program (a + b + c, 16 bits) placed as on the card (a@4 x@4 b@8 y@14 c@14, first sink 14), with `sink2 y`: the result also goes to a second sink cell.
  A  second sink on every free cell in turn: both sinks must hold the right word, status 3 (all headers locked, both sinks done)
  B  the same with the sink stalling (modes 1, 3, 5, 7: the sinks are not ready every clock): both words still right
  C  regression on the fork build: the same program WITHOUT sink2 gives the old result, and the S reply says no fork header ran
  D  second sink = the first sink's own cell (refused: it holds a path)
  E  the result core on a cell without the fork hardware: the fork header is refused
  python3 wffork_v1.py"""
import os, sys, random
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import wfgrid_sim_v11 as simm
import wfprog_v4 as wp
W, H = 5, 4
TEXT = 'program add3\nwidth 16\nsource a\nsource b\nsource c\ncore x = add a b\ncore y = add x c\nsink y\n'
PLACE = {'a': 4, 'x': 4, 'b': 8, 'y': 14, 'c': 14}; SINK1 = 14
USED = {4, 8, 14}; FORKCELLS = [14]      # only cell 14 has the fork hardware (wf_mut2_v14); the result core y sits there
def inputs(n, seed):
    r = random.Random(seed); return [{'a': r.randrange(1 << 14), 'b': r.randrange(1 << 14), 'c': r.randrange(1 << 14)} for _ in range(n)]
def run(d, sink2, ins, mode=0, place=None, sink1=None):
    P = wp.Program(TEXT + ('sink2 y\n' if sink2 is not None else '')); pp = wp.PlacedProgram(P, place or PLACE, sink1 if sink1 is not None else SINK1, W, H, ins, sink2_cell=sink2); pp.nh = len(pp.script)
    R = d.run(pp, [(i, 0) for i in range(len(ins))], mode=mode); out = []
    for i, r in enumerate(R):
        ok1 = r['status'] == 3 and not r['stalled'] and r['word'] == pp.expect(i, 0)
        ok2 = True if sink2 is None else (r['word2'] == pp.expect2(i, 0) and r['sink2'] == sink2 and r['fork'])
        if sink2 is None: ok2 = not r['fork']
        out.append((ok1, ok2, r))
    return out
def main():
    d = simm.Design(W, H, watch=40, anysink=True, idcell=True, fork=FORKCELLS); bad = 0; ins = inputs(4, 1)
    print('A  second sink on every other cell (4 input sets each), mode 0')
    for c in range(W * H):
        if c in USED: continue
        o = run(d, c, ins); good = all(a and b for a, b, _ in o); bad += not good
        print('   sink2 %2d: %s  words1 %s  words2 %s  header %d clocks' % (c, 'OK' if good else 'FAILED', ' '.join('%04x' % r['word'] for _, _, r in o[:2]), ' '.join('%04x' % (r['word2'] or 0) for _, _, r in o[:2]), o[0][2]['setup']))
    print('B  the sinks stalling')
    for mode in (1, 3, 5, 7):
        for c in (0, 19):
            o = run(d, c, ins, mode); good = all(a and b for a, b, _ in o); bad += not good
            print('   mode %d sink2 %2d: %s  data phase %d clocks' % (mode, c, 'OK' if good else 'FAILED', o[0][2]['data']))
    print('C  regression: no sink2 on the fork build')
    o = run(d, None, ins); good = all(a and b for a, b, _ in o); bad += not good; print('   %s  header %d clocks, data %d clocks' % ('OK' if good else 'FAILED', o[0][2]['setup'], o[0][2]['data']))
    print('D  second sink = the first sink cell (must be refused)')
    o = run(d, SINK1, ins[:1]); r = o[0][2]; good = not (r['status'] & 1); bad += not good
    print('   %s  status %d fail header %d' % ('OK refused' if good else 'FAILED', r['status'], r['fail']))
    print('E  the result core on a cell WITHOUT the fork hardware (y@9, the fork header must be refused, the others fine)')
    o = run(d, 19, ins[:1], place={'a': 4, 'x': 4, 'b': 8, 'y': 9, 'c': 9}, sink1=14); r = o[0][2]; good = (not (r['status'] & 1)) and r['fail'] == 5; bad += not good
    print('   %s  status %d fail header %d (expected 5, the fork header)' % ('OK refused' if good else 'FAILED', r['status'], r['fail']))
    print('FORK RESULT %s bad=%d' % ('PASS' if not bad else 'FAIL', bad))
if __name__ == '__main__': main()
