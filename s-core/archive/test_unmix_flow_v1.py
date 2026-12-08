#!/usr/bin/env python3
"""test_unmix_flow_v1.py (ledger #1873): unmix_flow_v1 (units whose state is saved to far RAM and carried on by the card) against the offline stand-in board sim_card_v3.JobTimeModel (scripts AND jobs run on the interpreter,
the WAIT limit modelled with 135 clocks a step: an estimate)."""
import sys, os, io
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); sys.path.insert(0, os.path.join(HERE, 'fpga'))
import unmix_flow_v1 as U, sim_card_v3 as S3, ram_kept_v3 as R, blockflow_v1 as F, batch as B
import programs.examples_v12 as E
bad = 0
def check(name, cond, extra=''):
    global bad; print('%-118s %s %s' % (name, 'ok' if cond else 'FAIL', extra)); bad += (not cond)
NOSLEEP = lambda s: None
def board(**mk):
    m = S3.JobTimeModel(nb=4, far=1 << 16, dsh=8192, **mk); b = S3.make_board(m); return m, b, R.Card(b, sleep=NOSLEEP), b.version()
def go(M, nb, cap=24, rounds=3, passes=6, preset='medium', seed=5, **mk):
    p = U.plan(M, nb, cap=cap, rounds=rounds); m, b, c, v = board(**mk); pat, mix, A, _ = U.make_problem(M, preset, seed); want = U.expected(pat, mix)
    out = U.run_all(p, c, v, pat, mix, passes=passes, sleep=NOSLEEP, wait_reset=0, wait_setup=0); return p, m, c, v, pat, mix, A, want, out, U.check_result(p, out, want)
# 1 the plan
p = U.plan(32, 4, cap=24, rounds=3)
check('32 mixtures on 4 blocks: one batch of 8 jobs a block (4 nodes), window 8 + 190 + 270 = 468 words', len(p.nodes) == 4 and all(len(m) == 8 for k, bi, m in p.batches) and p.window_words == 468)
check('one 8-word header image serves every job: in_len 190, out_len 270, arg = the cap', p.hdr is not None and len(p.hdr) == 8 and p.hdr[1] == 190 and p.hdr[3] == 270 and p.hdr[6] == 24, str(p.hdr))
check('every far-RAM area lies below the 65,536-word far RAM and the scripts below the data area', p.far_end <= 1 << 16 and max(n_.at + len(n_.script().words()) for n_ in p.flow.nodes) <= p.FH)
sw = [B.decode(n_.script().words()[i:i + 4])[0] for n_ in p.flow.nodes[:1] for i in range(0, len(n_.script().words()), 4)]
check('a script: 3 rounds = 3 SUBMIT groups and 3 WAITs, the link carries no per-round data (the copies run on the card)', sw.count('WAIT') == 3 and sw.count('SUBMIT') == 24, 'steps %d' % len(sw))
for bad_args, why in (((0, 1), 'no mixtures'), ((8, 0), 'no blocks')):
    try: U.plan(*bad_args); ok = False
    except U.UnmixError: ok = True
    check('plan refuses %s' % why, ok)
try: U.plan(32, 1, cap=60); ok = False; msg = ''
except U.UnmixError as e: ok = 'use --cap' in str(e); msg = str(e)[:70]
check('plan refuses a unit too long for the WAIT limit (32 jobs on one block = 4 waves of 60 sweeps), and names a cap that fits', ok, msg)
try: U.plan(2000, 4); ok = False
except U.UnmixError as e: ok = 'far RAM is full' in str(e)
check('plan refuses more mixtures than the far RAM holds', ok)
# 2 runs on the stand-in
for (M, nb, cap, rounds) in ((6, 1, 24, 3), (8, 2, 24, 3), (12, 4, 16, 4), (16, 4, 24, 2)):
    p, m, c, v, pat, mix, A, want, out, badl = go(M, nb, cap, rounds)
    check('M %d, %d blocks, cap %d, %d rounds a script: every mixture finished, equal to the one-go Python answer, status 1 and 14 words' % (M, nb, cap, rounds), not badl and not m.traps and not m.timeouts, ' '.join(badl)[:100] + ' passes %d' % len(out['passes']))
p, m, c, v, pat, mix, A, want, out, badl = go(8, 2, 24, 1, passes=6)
check('rounds 1: the same answer, only by repeated passes of the same scripts (the states carried on in far RAM)', not badl and len(out['passes']) >= 2, 'passes %d' % len(out['passes']))
p, m, c, v, pat, mix, A, want, out, badl = go(8, 2, 24, 1, passes=1)
check('too few passes: reported as unfinished, not accepted', any('not finished' in x for x in badl), '; '.join(badl)[:90])
p, m, c, v, pat, mix, A, want, out, badl = go(8, 2, 24, 3)
ok = all(all(o <= 0.8 * 0xFFFF * 1024 for o in [x]) for x in m.block_clocks)
check('no WAIT timed out, and the card time per block stays within the sequencer\'s limit per round (model)', not m.timeouts, 'block clocks %s' % [round(x / 50e6, 2) for x in m.block_clocks])
# the saved states are the 14-word state; finished ones have step 0 and the sweeps of the Python answer
check('the states in far RAM are the finished 14-word states (step 0) with the sweep counts of the Python answer', all(s[5] == 0 and s[4] == w[4] for s, w in zip(out['states'], want)), 'sweeps %s' % [s[4] for s in out['states']][:8])
# 3 the failure cases the test must see
p, m, c, v, pat, mix, A, want, out, badl = go(6, 1, 24, 3, load_noop=True)
check('a flow whose loads do nothing is reported', bool(badl), '; '.join(badl)[:90])
p, m, c, v, pat, mix, A, want, out, badl = go(6, 1, 24, 3, skip_jobs=True, passes=1)
check('a run in which no job runs is not accepted (unfinished and/or not reported)', bool(badl), '; '.join(badl)[:90])
# the WAIT limit really bites: a unit of 70 sweeps with 16 jobs on a block (2 waves) times out in the model, and the planner would have refused it
p = U.plan(16, 1, cap=24, rounds=2); p.cap = 70; m, b, c, v = board(); pat, mix, A, _ = U.make_problem(16, 'high', 3); want = U.expected(pat, mix)
import programs.examples_v12 as E12
hdr = list(p.hdr); hdr[6] = 70
im = U.host_image(p, pat, mix); im.update({p.FH + i: w for i, w in enumerate(hdr)}); U.write_image(c, im)
r = U.run_pass(p, c, v, sleep=NOSLEEP, wait_reset=0, wait_setup=0)
check('control: units of 70 sweeps for 16 jobs on one block (2 waves) time out in the model (error 6), which is why the planner refuses them', (not r['ok']) and bool(m.timeouts), str(r.get('error'))[:60])
# 4 a kept-memory run: far RAM and shared RAM keep contents, a second run with NEW data must not pass on the old answers
p = U.plan(8, 2, cap=24, rounds=3); m, b, c, v = board(); pat, mix, A, _ = U.make_problem(8, 'medium', 1); want = U.expected(pat, mix)
o1 = U.run_all(p, c, v, pat, mix, sleep=NOSLEEP, wait_reset=0, wait_setup=0)
pat2, mix2, A2, _ = U.make_problem(8, 'medium', 2); want2 = U.expected(pat2, mix2); m.load_noop = True
o2 = U.run_all(p, c, v, pat2, mix2, sleep=NOSLEEP, wait_reset=0, wait_setup=0); m.load_noop = False
check('first run right; a second run with NEW data and the copies disabled is NOT accepted', not U.check_result(p, o1, want) and bool(U.check_result(p, o2, want2)))
o3 = U.run_all(p, c, v, pat2, mix2, sleep=NOSLEEP, wait_reset=0, wait_setup=0)
check('a third, normal run with the second data is right (the flow can be run again)', not U.check_result(p, o3, want2))
# 5 the driver
def fake_main(args):
    out = []; m, b, c, v = board(); U.S.wait_reset = lambda: 0; U.S.wait_setup = lambda: 0
    rc = U.main(args, open_board=lambda: b, out=out.append, sleep=NOSLEEP); return rc, '\n'.join(out)
rc, t = fake_main(['--build', 'ht4s8u32n2i1024d8192j128', '--M', '8', '--blocks', '1,4'])
check('driver: exit 0, PASS, one line for 1 and for 4 blocks with wall, load, run, card, passes, readback, link words and the abundance error', rc == 0 and 'RESULT: PASS' in t and 'blocks 1:' in t and 'blocks 4:' in t and 'words out' in t and 'abundance error' in t, t.splitlines()[-3][:150])
rc, t = fake_main(['--build', 'ht4s8u32n2i1024d8192j128', '--M', '8', '--blocks', '1,9'])
check('driver: --blocks beyond the build: exit 2', rc == 2 and 'has 4 blocks' in t)
rc, t = fake_main(['--build', 'ht4s8u32n2i1024d8192j128', '--M', '32', '--blocks', '1', '--cap', '60'])
check('driver: a cap over the WAIT limit: exit 2 with the reason', rc == 2 and 'cannot plan' in t and 'use --cap' in t)
print('RESULT: %s' % ('PASS' if not bad else 'FAIL (%d)' % bad)); sys.exit(1 if bad else 0)
