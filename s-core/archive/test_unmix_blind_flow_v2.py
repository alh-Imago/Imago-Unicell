#!/usr/bin/env python3
"""test_unmix_blind_flow_v2.py (ledger #1894): unmix_blind_flow_v2 against the offline stand-in board (sim_card_v3.JobTimeModel + the multiply-unit interpreter).  The card loop must equal the offline loop (unmix_blind_ref_v1) exactly: same start, same integers."""
import sys, os
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); sys.path.insert(0, os.path.join(HERE, 'fpga'))
import numpy as np
import jobiss, jobiss_v3
jobiss_v3.UNITS[0] = 3; jobiss.run_class = jobiss_v3.run_class
import unmix_blind_flow_v2 as BF, unmix_blind_ref_v1 as BR, unmix_flow_v7 as F7, unmix_ref_v1 as U, sim_card_v3 as S3
bad = 0
def check(name, cond, extra=''):
    global bad; print('%-118s %s %s' % (name, 'ok' if cond else 'FAIL', extra)); bad += (not cond)
NOSLEEP = lambda s: None
BUILD = 'ht4s8u32n2i1024d8192j128'
def fake_main(args, **mk):
    m = S3.JobTimeModel(nb=4, far=1 << 16, dsh=8192, **mk); b = S3.make_board(m); out = []
    rc = BF.main(args, open_board=lambda: b, out=out.append, sleep=NOSLEEP); return rc, '\n'.join(out)
M, IT, SEED = 6, 3, 7
# 1 the loop with the Python separation equals the loop of unmix_blind_ref_v1
pat0, mix0, A, (grid, bd, mixes) = F7.make_problem(M, 'medium', SEED)
csig = [U.signature(grid, mixes[j], BF.ND) for j in range(M)]
B1, cnt1, tot1 = BR.blind(csig, 3, IT, np.random.default_rng(SEED * 100))
B2, cnt2, tot2, log = BF.blind_loop(csig, 3, IT, np.random.default_rng(SEED * 100), BF.offline_sep)
check('the loop with the Python separation equals unmix_blind_ref_v1.blind (counts, cost, bases)', (cnt1 == cnt2).all() and tot1 == tot2 and all(np.allclose(x[0], y[0]) for x, y in zip(B1, B2)), 'cost %d' % tot1)
# 2 the card loop on the stand-in
rc, t = fake_main(['--build', BUILD, '--M', str(M), '--iters', str(IT), '--seed', str(SEED), '--blocks', '2'])
check('the loop on the stand-in card runs, every iteration finished and checked against Python', rc == 0 and 'RESULT: PASS' in t, t.splitlines()[-1][:80])
check('its final cost is the offline loop\'s final cost', ('final cost %d' % tot1) in t, [l for l in t.splitlines() if 'final cost' in l][:1])
check('one line per iteration with the time split', t.count('  iter ') == IT and 'card ' in t)
# 2b the early stop: a long run ends when an iteration repeats the one before, with the same answer as the full-length offline loop
B3, cnt3, tot3 = BR.blind(csig, 3, 30, np.random.default_rng(SEED * 100))
rc, t = fake_main(['--build', BUILD, '--M', str(M), '--iters', '30', '--seed', str(SEED), '--blocks', '2'])
ran = t.count('  iter ')
check('with 30 iterations allowed the loop stops at a repeat (fewer than 30 run), says so, and ends at the full-length offline answer', rc == 0 and ran < 30 and 'converged' in t and ('final cost %d' % tot3) in t, 'ran %d' % ran)
rc, t = fake_main(['--build', BUILD, '--M', str(M), '--iters', '30', '--seed', str(SEED), '--blocks', '2', '--no-stop'])
check('--no-stop runs all 30', rc == 0 and t.count('  iter ') == 30 and 'converged' not in t)
# 3 several starts: the lowest cost is reported
rc, t = fake_main(['--build', BUILD, '--M', str(M), '--iters', '2', '--starts', '2', '--seed', str(SEED), '--blocks', '1'])
check('two starts: both run and the best by cost is named', rc == 0 and t.count('start 1 of 2') == 1 and 'best start by cost' in t)
# 4 failures are reported, not accepted
rc, t = fake_main(['--build', BUILD, '--M', str(M), '--iters', '2', '--seed', str(SEED), '--blocks', '1'], load_noop=True)
check('a card whose loads do nothing: FAIL, exit 1', rc == 1 and 'FAIL' in t, t.splitlines()[-1][:80])
rc, t = fake_main(['--build', 'ha4s8u32n2i1024d8192j128', '--M', str(M)])
check('a build without the multiply unit is refused', rc == 2)
rc, t = fake_main(['--build', BUILD, '--M', str(M), '--blocks', '9'])
check('more blocks than the build has are refused', rc == 2)
print('ALL PASSED' if not bad else '%d FAILED' % bad); sys.exit(1 if bad else 0)
