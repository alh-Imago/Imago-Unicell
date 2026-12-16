#!/usr/bin/env python3
"""wfbranch_v2.py (ledger #2048): the BRANCH program (add3_branch) from the loader's plan, in the RTL simulation of a build with fork cells 14,9,4: 8 input sets in every stalling mode (0 none; 1,3,5,7 first sink stalling; 8,9 slow second sink; see gen_grid_v14 G modes). Usage: python3 wfbranch_v2.py PLAN.json"""
import os, sys, json, random
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import wfgrid_sim_v13 as simm, wfprog_v6 as wp
plan = json.load(open(sys.argv[1])); pr = plan['params']; P = wp.Program(pr['text']); W, H = 5, 4
r = random.Random(11); I = [{'a': r.randrange(1 << 16), 'b': r.randrange(1 << 16), 'c': r.randrange(1 << 16)} for _ in range(8)]
d = simm.Design(W, H, watch=40, anysink=True, idcell=True, fork=[14, 9, 4]); bad = 0
for k, alt in enumerate(pr['alts']):
    pp = wp.PlacedProgram(P, alt['place'], alt['sink_cell'], W, H, I, sink2_cell=alt['sink2_cell'])
    for mode in (0, 1, 3, 5, 7, 8, 9):
        R = d.run(pp, [(i, 0) for i in range(len(I))], mode=mode)
        good = all(x['status'] == 3 and x['word'] == pp.expect(i, 0) and x['word2'] == pp.expect2(i, 0) and x['fork'] for i, x in enumerate(R)); bad += not good
        print('placement %d (seed %s) mode %d: %s (data phase %d clocks)' % (k + 1, alt['seed'], mode, 'OK' if good else 'FAILED', R[0]['data']))
print('BRANCH STALL RESULT %s bad=%d' % ('PASS' if not bad else 'FAIL', bad))
