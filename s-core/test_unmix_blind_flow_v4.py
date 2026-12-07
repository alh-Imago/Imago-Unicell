#!/usr/bin/env python3
"""test_unmix_blind_flow_v4.py (ledger #1899): unmix_blind_flow_v4 against the offline stand-in board (sim_card_v3.JobTimeModel + the multiply-unit interpreter).  The card loop must equal the offline loop (unmix_blind_ref_v1) exactly: same start, same integers."""
import sys, os
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); sys.path.insert(0, os.path.join(HERE, 'fpga'))
import numpy as np
import jobiss, jobiss_v3
jobiss_v3.UNITS[0] = 3; jobiss.run_class = jobiss_v3.run_class
import unmix_blind_flow_v4 as BF, unmix_import_v1 as IM, unmix_blind_ref_v1 as BR, unmix_flow_v7 as F7, unmix_ref_v1 as U, sim_card_v3 as S3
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
# 2c real-scan input: a folder of .xy files (made here from toy densities, plus one too short and a text file)
import tempfile
with tempfile.TemporaryDirectory() as td:
    rng_ = np.random.default_rng(3); xg = np.linspace(4.0, 21.52, 900)
    for i in range(7):
        c = 8 + 7 * rng_.random(); w = 0.2 + 0.2 * rng_.random(); y = 400 + 3000 * np.exp(-((xg - c) / w) ** 2) + 2000 * np.exp(-((xg - 11 - i / 3.0) / 0.3) ** 2) + rng_.random(900) * 20
        np.savetxt(os.path.join(td, 'AT027-%d_ML1_Fum%s_BDC05_x.xy' % (i + 1, ['0625', '05', '0375'][i % 3])), np.c_[xg, y], fmt='%.5f %.1f')
    np.savetxt(os.path.join(td, 'short.xy'), np.c_[xg[:300], y[:300]]); open(os.path.join(td, 'notes.txt'), 'w').write('not data')
    d = IM.load([td]); check('the importer reads 7 scans, leaves out the short one by name, ignores the text file', len(d['names']) == 7 and [n for n, _ in d['skipped']] == ['short.xy'], str(d['skipped'])[:60])
    check('every scan is unit mass and the baseline step leaves less than all of the counts', np.allclose(d['dens'].sum(axis=1), 1) and (d['mass_kept'] < 1).all())
    sig = IM.signatures(d); check('64 points a scan, positions inside 0..1, weights adding to 1', all(len(s_[0]) == 64 and 0 <= s_[0].min() and s_[0].max() <= 1 and abs(s_[1].sum() - 1) < 1e-9 for s_ in sig))
    sv = os.path.join(td, 'res.npz'); rc, t = fake_main(['--build', BUILD, '--xy', td, '--iters', '30', '--blocks', '2', '--save', sv])
    ref = BF.blind_loop(sig, 3, 30, np.random.default_rng(20261207 * 100), BF.offline_sep)
    import warnings
    with warnings.catch_warnings():
        warnings.simplefilter('error'); ok_ = True
        try: BF.blind_loop(sig, 3, 30, np.random.default_rng(20261207 * 100), BF.offline_sep)
        except Exception as e_: ok_ = False; print(e_)
    check('a pattern that loses all its abundance no longer gives NaN or a warning (restarted from a mixture)', ok_)
    check('--xy on the stand-in card: runs, every iteration equal to Python, ends at the offline loop\'s cost, table of abundances printed', rc == 0 and 'RESULT: PASS' in t and ('final cost %d' % ref[2]) in t and t.count('AT027-7_ML1') == 1 and 'error vs truth' not in t, [l for l in t.splitlines() if 'final cost' in l][:1])
    z = np.load(sv); check('--save writes the abundances (7 x 3, rows add to 1) and the three patterns', z['abundances'].shape == (7, 3) and np.allclose(z['abundances'].sum(axis=1), 1) and z['positions'].shape == (3, 64))
    rc, t = fake_main(['--build', BUILD, '--xy', td + '/nothing'])
    check('a folder that does not exist or has no .xy is refused (exit 2) with a message that says so', rc == 2 and 'no .xy files found' in t, t.splitlines()[-1][:70])
check('family_of reads Fum0375 / Fum05 / Fum050 / Fum0625 and gives None without one', [BF.family_of(n) for n in ('a_Fum0375_B', 'a_Fum05_B', 'a_Fum050_B', 'a_Fum0625_B', 'nothing')] == [0.375, 0.5, 0.5, 0.625, None])
with tempfile.TemporaryDirectory() as td2:
    xg = np.linspace(4.0, 21.52, 900); r2 = np.random.default_rng(5)
    for i in range(6): np.savetxt(os.path.join(td2, 'AT027-%d_ML1_Fum%s_BDC05_x.xy' % (i + 1, ['0625', '05', '0375'][i % 3])), np.c_[xg, 400 + 3000 * np.exp(-((xg - 8 - i) / 0.3) ** 2) + r2.random(900) * 20], fmt='%.5f %.1f')
    rc, t = fake_main(['--build', BUILD, '--xy', td2, '--iters', '30', '--blocks', '2'])
    check('family lines are printed after the start and for the best start, one per family, and --no-families removes them', rc == 0 and t.count('MOF-801-like') == 2 and t.count('new phase') == 2 and t.count('UiO-66-like') == 2 and 'families of the best start' in t)
    rc, t = fake_main(['--build', BUILD, '--xy', td2, '--iters', '30', '--blocks', '2', '--no-families'])
    check('--no-families: none printed', rc == 0 and 'MOF-801-like' not in t)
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
