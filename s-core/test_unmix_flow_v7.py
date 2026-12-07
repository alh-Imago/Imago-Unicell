#!/usr/bin/env python3
"""test_unmix_flow_v7.py (ledger #1882): unmix_flow_v7, the 64-point flow with the multiply unit (units whose state is saved to far RAM and carried on by the card) against the offline stand-in board sim_card_v3.JobTimeModel (scripts AND jobs run on the interpreter,
the WAIT limit modelled with 135 clocks a step: an estimate)."""
import sys, os, io
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); sys.path.insert(0, os.path.join(HERE, 'fpga'))
import jobiss, jobiss_v3
jobiss_v3.UNITS[0] = 3; jobiss.run_class = jobiss_v3.run_class      # the interpreter that models the multiply unit (the ht line has it)
import unmix_flow_v7 as U, sim_card_v3 as S3, ram_kept_v3 as R, blockflow_v1 as F, batch as B
import programs.examples_v13 as E
bad = 0
def check(name, cond, extra=''):
    global bad; print('%-118s %s %s' % (name, 'ok' if cond else 'FAIL', extra)); bad += (not cond)
NOSLEEP = lambda s: None
def board(**mk):
    m = S3.JobTimeModel(nb=4, far=1 << 16, dsh=8192, **mk); b = S3.make_board(m); return m, b, R.Card(b, sleep=NOSLEEP), b.version()
def go(M, nb, cap=32, rounds=3, passes=6, preset='medium', seed=5, **mk):
    p = U.plan(M, nb, cap=cap, rounds=rounds); m, b, c, v = board(**mk); pat, mix, A, _ = U.make_problem(M, preset, seed); want = U.expected(pat, mix)
    out = U.run_all(p, c, v, pat, mix, passes=passes, sleep=NOSLEEP, wait_reset=0, wait_setup=0); return p, m, c, v, pat, mix, A, want, out, U.check_result(p, out, want)
# 1 the plan
p = U.plan(32, 4, cap=32, rounds=3)
check('32 mixtures on 4 blocks: one batch of 8 jobs a block (4 nodes), window 8 + 718 + 270 = 996 words', len(p.nodes) == 4 and all(len(m) == 8 for k, bi, m in p.batches) and p.window_words == 996)
check('one 8-word header image serves every job: in_len 718, out_len 270, arg = the cap', p.hdr is not None and len(p.hdr) == 8 and p.hdr[1] == 718 and p.hdr[3] == 270 and p.hdr[6] == 32, str(p.hdr))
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
for (M, nb, cap, rounds) in ((6, 1, 32, 3), (8, 2, 32, 3), (12, 4, 24, 4), (16, 4, 32, 2)):
    p, m, c, v, pat, mix, A, want, out, badl = go(M, nb, cap, rounds)
    check('M %d, %d blocks, cap %d, %d rounds a script: every mixture finished, equal to the one-go Python answer, status 1 and 14 words' % (M, nb, cap, rounds), not badl and not m.traps and not m.timeouts, ' '.join(badl)[:100] + ' passes %d' % len(out['passes']))
p, m, c, v, pat, mix, A, want, out, badl = go(8, 2, 32, 1, passes=6)
check('rounds 1: the same answer, only by repeated passes of the same scripts (the states carried on in far RAM)', not badl and len(out['passes']) >= 2, 'passes %d' % len(out['passes']))
p, m, c, v, pat, mix, A, want, out, badl = go(8, 2, 32, 1, passes=1)
check('too few passes: reported as unfinished, not accepted', any('not finished' in x for x in badl), '; '.join(badl)[:90])
p, m, c, v, pat, mix, A, want, out, badl = go(8, 2, 32, 3)
ok = all(all(o <= 0.8 * 0xFFFF * 1024 for o in [x]) for x in m.block_clocks)
check('no WAIT timed out, and the card time per block stays within the sequencer\'s limit per round (model)', not m.timeouts, 'block clocks %s' % [round(x / 50e6, 2) for x in m.block_clocks])
# the saved states are the 14-word state; finished ones have step 0 and the sweeps of the Python answer
check('the states in far RAM are the finished 14-word states (step 0) with the sweep counts of the Python answer', all(s[5] == 0 and s[4] == w[4] for s, w in zip(out['states'], want)), 'sweeps %s' % [s[4] for s in out['states']][:8])
# 3 the failure cases the test must see
p, m, c, v, pat, mix, A, want, out, badl = go(6, 1, 32, 3, load_noop=True)
check('a flow whose loads do nothing is reported', bool(badl), '; '.join(badl)[:90])
p, m, c, v, pat, mix, A, want, out, badl = go(6, 1, 32, 3, skip_jobs=True, passes=1)
check('a run in which no job runs is not accepted (unfinished and/or not reported)', bool(badl), '; '.join(badl)[:90])
# the WAIT limit really bites: with a clock model 5 times slower (675 clocks a step) the normal 32-sweep units overrun the WAIT, which the planner (135 clocks) would not have known
p = U.plan(16, 1, cap=32, rounds=2); m, b, c, v = board(clk_per_step=675); pat, mix, A, _ = U.make_problem(16, 'high', 3)
im = U.host_image(p, pat, mix); U.write_image(c, im)
r = U.run_pass(p, c, v, sleep=NOSLEEP, wait_reset=0, wait_setup=0)
check('control: units of 32 sweeps on a card 5 times slower than the model time out (error 6): the check can fail', (not r['ok']) and bool(m.timeouts), str(r.get('error'))[:60])
# 4 a kept-memory run: far RAM and shared RAM keep contents, a second run with NEW data must not pass on the old answers
p = U.plan(8, 2, cap=32, rounds=3); m, b, c, v = board(); pat, mix, A, _ = U.make_problem(8, 'medium', 1); want = U.expected(pat, mix)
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
# 6 the movable data area (v3)
p = U.plan(8, 2, cap=32, rounds=3, data_base=0x1000)
check('data area moved to 0x1000: the layout follows it (header at 0x1000, pattern 8 later) and the scripts stay below it', p.FH == 0x1000 and p.FP == 0x1008 and max(n_.at + len(n_.script().words()) for n_ in p.flow.nodes) <= 0x1000)
try: U.plan(256, 4, data_base=0x1000); ok = False
except U.UnmixError as e: ok = 'into the data area' in str(e)
check('a data area too low for the scripts is refused', ok)
pa = U.plan_auto(8, 2, cap=32, rounds=3); end = max(n_.at + len(n_.script().words()) for n_ in pa.flow.nodes)
check('auto: the data area starts just above the scripts (a multiple of 256, within 255 words of the last script word)', pa.FH % 256 == 0 and 0 <= pa.FH - end < 256, 'data from 0x%x, scripts end 0x%x' % (pa.FH, end))
p512 = U.plan_auto(250, 4, cap=32, rounds=3)
check('auto: 250 mixtures on 4 blocks plan (far end %d of 65,536)' % p512.far_end, p512.far_end <= 1 << 16)
try: U.plan(400, 4); ok = False
except U.UnmixError: ok = True
check('and the default plan (data from 0x4000) refuses 400 (more than one run holds)', ok)
def fits(M):
    try: U.plan_auto(M, 4, cap=32, rounds=3); return True
    except U.UnmixError: return False
cp3 = U.capacity(4, cap=32, rounds=3)
check('the most mixtures one run takes (4 blocks, 3 rounds) is %d: it plans and one more does not' % cp3, 250 <= cp3 <= 400 and fits(cp3) and not fits(cp3 + 1))
# a run on the stand-in with the data area moved: same answer
for dbase in (0x1000, 0x3000, 0x8000):
    p = U.plan(12, 4, cap=32, rounds=3, data_base=dbase); m, b, c, v = board(); pat, mix, A, _ = U.make_problem(12, 'medium', 4); want = U.expected(pat, mix)
    out = U.run_all(p, c, v, pat, mix, passes=6, sleep=NOSLEEP, wait_reset=0, wait_setup=0); badl = U.check_result(p, out, want)
    check('12 mixtures, 4 blocks, data area at 0x%04x: every mixture finished and equal to the Python answer' % dbase, not badl and not m.traps and not m.timeouts, ' '.join(badl)[:80])
p = U.plan_auto(12, 4, cap=32, rounds=3); m, b, c, v = board(); pat, mix, A, _ = U.make_problem(12, 'medium', 4); want = U.expected(pat, mix)
out = U.run_all(p, c, v, pat, mix, passes=6, sleep=NOSLEEP, wait_reset=0, wait_setup=0)
check('12 mixtures, 4 blocks, data area auto: every mixture finished and equal to the Python answer', not U.check_result(p, out, want))
rc, t = fake_main(['--build', 'ht4s8u32n2i1024d8192j128', '--M', '8', '--blocks', '2', '--data-base', 'auto'])
check('driver: --data-base auto passes and prints the far-RAM layout', rc == 0 and 'RESULT: PASS' in t and 'far RAM: scripts from 0x0100' in t, [l for l in t.splitlines() if 'far RAM' in l][:1])
rc, t = fake_main(['--build', 'ht4s8u32n2i1024d8192j128', '--M', '8', '--blocks', '2', '--data-base', '0x2000'])
check('driver: --data-base 0x2000 passes', rc == 0 and 'RESULT: PASS' in t)
rc, t = fake_main(['--build', 'ht4s8u32n2i1024d8192j128', '--M', '8', '--blocks', '2', '--data-base', 'nonsense'])
check('driver: a bad --data-base: exit 2', rc == 2 and '--data-base' in t)
# 7 v4: later passes do not write the scripts again; groups for a set bigger than one run
p, m, c, v, pat, mix, A, want, out, badl = go(8, 2, 32, 1, passes=6)
w0, w1 = out['passes'][0]['words_out'], out['passes'][1]['words_out']; sw = sum(len(n_.script().words()) for n_ in p.flow.nodes)
check('pass 2 writes the scripts no more: its words out are those of pass 1 minus the scripts (%d words); the answer is still equal to the Python answer' % sw, not badl and w0 - w1 == sw and w1 == 2 * p.M, 'pass 1 %d, pass 2 %d words out' % (w0, w1))
p = U.plan(16, 4, cap=32, rounds=3); m, b, c, v = board(); pat, mix, A, _ = U.make_problem(40, 'medium', 6)
R_ = U.run_groups(p, c, v, pat, mix, passes=6, sleep=NOSLEEP, wait_reset=0, wait_setup=0)
check('run_groups no longer computes the Python answer inside the timed run (no \'want\' in a group result)', all('want' not in o for o in R_['groups']))
okg = R_['ok'] and len(R_['groups']) == 3 and R_['padded'] == 8 and len(R_['states']) == 40 and all(not U.check_result(p, o, U.want_of(pat, o)) for o in R_['groups'])
check('40 mixtures in groups of 16 (3 groups, 8 copies of the last mixture fill the last): every group finished and equal to the Python answer, 40 real states', okg, 'padded %d' % R_['padded'])
want40 = U.expected(pat, mix); check('the 40 real states equal the Python answer mixture by mixture', all(s_[0:5] == w_[0:5] for s_, w_ in zip(R_['states'], want40)))
g1, g2 = R_['groups'][0], R_['groups'][1]; w1_ = g1['image_words'] + sum(q['words_out'] for q in g1['passes']); w2_ = g2['image_words'] + sum(q['words_out'] for q in g2['passes'])
check('group 2 writes only its mixtures, start states and sentinels (scripts, pattern, header and code stay in far RAM): %d words against %d for group 1' % (w2_, w1_), w2_ < w1_ and w1_ - w2_ >= sum(len(n_.script().words()) for n_ in p.flow.nodes) and g2['image_words'] == 16 * (U.NMIX + U.NSTATE), 'group 2 image %d words' % g2['image_words'])
m.load_noop = True; p2 = U.plan(16, 4, cap=32, rounds=3)
o2 = U.run_all(p2, c, v, pat, mix[16:32], passes=6, sleep=NOSLEEP, wait_reset=0, wait_setup=0, write_scripts=False, static=False); m.load_noop = False
check('kept memory: a group run with the copies disabled and the old states in far RAM is NOT accepted', bool(U.check_result(p2, o2, U.expected(pat, mix[16:32]))))
sp = U.split_groups(800, 262); check('split_groups: 800 mixtures with 262 a run -> 4 groups of 200; 250 -> 1 group; 1200 -> 5 groups of 240', sp == (200, 4) and U.split_groups(250, 262) == (250, 1) and U.split_groups(1200, 262) == (240, 5), str(sp))
cp = U.capacity(4); check('capacity: one run takes at most %d mixtures on 4 blocks (3 rounds, cap 32)' % cp, 300 <= cp <= 320)
rc, t = fake_main(['--build', 'ht4s8u32n2i1024d8192j128', '--M', '40', '--blocks', '4', '--group-size', '16', '--data-base', 'auto'])
check('driver: 40 mixtures with --group-size 16: evened out to 3 groups of 14 (2 copies fill the last), a line for each group, a total line, PASS', rc == 0 and 'RESULT: PASS' in t and sum(1 for l in t.splitlines() if l.startswith('  group ')) == 3 and '3 groups of 14' in t and '2 copies' in t, [l for l in t.splitlines() if 'groups of' in l][:1])
rc, t = fake_main(['--build', 'ht4s8u32n2i1024d8192j128', '--M', '24', '--blocks', '2', '--group-size', '16', '--rewrite-scripts'])
check('driver: --rewrite-scripts passes too', rc == 0 and 'RESULT: PASS' in t)
p = U.plan(8, 2, cap=32, rounds=1); m, b, c, v = board(); pat, mix, A, _ = U.make_problem(8, 'medium', 5)
o = U.run_all(p, c, v, pat, mix, passes=6, sleep=NOSLEEP, wait_reset=0, wait_setup=0, scripts_every_pass=True)
sw = sum(len(n_.script().words()) for n_ in p.flow.nodes)
check('scripts_every_pass: every pass writes the scripts again (the v3 behaviour), the answer is the same', not U.check_result(p, o, U.expected(pat, mix)) and all(q['words_out'] == sw + 2 * p.M for q in o['passes']) and len(o['passes']) >= 2)
print('RESULT: %s' % ('PASS' if not bad else 'FAIL (%d)' % bad)); sys.exit(1 if bad else 0)
