#!/usr/bin/env python3
"""test_panel_matrix_v2.py (ledger #1869): panel_matrix_v2 (the WAIT limit of the sequencer, estimated from the data) against the offline stand-in sim_card_v3.JobTimeModel (scripts and jobs run on the interpreter, a WAIT longer than the card allows stops with error 6)."""
import sys, os, random
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); sys.path.insert(0, os.path.join(HERE, 'fpga'))
import panel_matrix_v1 as P1, panel_matrix_v2 as P2, sim_card_v3 as S3, ram_kept_v3 as R, jobio as J, jobiss, progs
import programs.examples_v10 as E
bad = 0
def check(name, cond, extra=''):
    global bad; print('%-118s %s %s' % (name, 'ok' if cond else 'FAIL', extra)); bad += (not cond)
NOSLEEP = lambda s: None
P1.register(8192 and 1024, 8192)
rnd = random.Random(5)
# 1 the step model against the interpreter
worst = 0
for (n, N, hi) in ((7, 56, 255), (7, 56, 2 ** 32 - 1), (4, 56, 2 ** 32 - 1), (4, 56, 255), (2, 12, 2 ** 32 - 1), (3, 12, 1), (5, 20, 2 ** 16)):
    a = [rnd.randint(0, hi) for _ in range(n * N)]; b = [rnd.randint(0, hi) for _ in range(N * n)]
    job = J.Job(0, 'matmul_rect', a + b, n * n, arg=E.pack(n, N, n)); lk = J.build_link([job], shared_words=8192, code_words=1024); steps = jobiss.reference(lk, job)[3]
    worst = max(worst, abs(steps / P2.job_steps(n, b) - 1))
check('the step model n * sum(11 + 6.5 * bit length) is within 3% of the interpreter (7 jobs, words of 1 to 32 bits)', worst < 0.03, 'worst %.1f%%' % (100 * worst))
# 2 the calibration case: the card run of #1868 (56 x 56, tiles 7, words below 2^8, seed 20261207): a job took about 0.415 s on the card
A, B8 = P1.make_matrices(56, 8, 20261207); est = P2.worst_job_clocks(B8, 56, 7) / 50e6
check('the estimate for the #1868 case is about the 0.415 s a round measured on the card (0.38 to 0.48 s)', 0.38 < est < 0.48, '%.3f s' % est)
# 3 what the limit means for 32-bit words (the failure of 6 Dec: block 0 error 6 with 7 x 7 tiles)
A, B32 = P1.make_matrices(56, 32, 20261207)
check('with words of 32 bits a 7 x 7 tile job is estimated at about 1.6 s, over the 1.34 s WAIT limit', 1.4 < P2.worst_job_clocks(B32, 56, 7) / 50e6 < 1.8, '%.2f s' % (P2.worst_job_clocks(B32, 56, 7) / 50e6))
try: P2.plan(56, 7, 4, Bm=B32); ok = False; msg = ''
except P1.PanelError as e: ok = True; msg = str(e)
check('plan refuses it before anything is sent, with the reason and the tile size that would do (use --n 4)', ok and 'WAIT' in msg and '--n 4' in msg, msg[:70])
check('choose_n gives 4 for 32-bit words (and a tile of 7 or more for words below 2^8)', P2.choose_n(56, 8192, B32) == 4 and P2.choose_n(56, 8192, B8) >= 7)
p = P2.plan(56, 4, 4, Bm=B32)
check('with 4 x 4 tiles and 32-bit words: 196 jobs, a job estimated at about 0.5 s, at most 16 jobs a batch (two rounds, about 1.03 s, below 80% of the limit: the batch size that ran on the card in #1869)', len(p.jobs) == 196 and 0.4 < p.est_job_clocks / 50e6 < 0.65 and p.batch_cap == 16 and max(len(m) for _, _, m in p.batches) <= 16, 'cap %d, %d nodes' % (p.batch_cap, len(p.nodes)))
p = P2.plan(56, 7, 4, Bm=B8)
check('with the proven 7 x 7 tiles and words below 2^8 the plan is v1\'s: 64 jobs, batches of 9 and 7, the same far-RAM words', len(p.jobs) == 64 and sorted({len(m) for _, _, m in p.batches}) == [7, 9] and len(p.image) == len(P1.plan(56, 7, 4).image))
try: P2.plan(56, 7, 4, Bm=[[2 ** 32 - 1] * 56] * 56, margin=0.01); ok = False
except P1.PanelError: ok = True
check('a tight margin can leave no tile size at all: the message says so (choose_n None)', ok and P2.choose_n(56, 8192, [[2 ** 32 - 1] * 56] * 56, margin=0.0001) is None)
# 4 the stand-in reproduces the failure and v2 avoids it.  The clocks a step are scaled up (1,000) so that small jobs are long enough to hit the limit quickly.
def go(p, cps, Bseed=3, bits=32, N=12):
    m = S3.JobTimeModel(nb=4, far=1 << 16, dsh=8192, clk_per_step=cps); b = S3.make_board(m); c = R.Card(b, sleep=NOSLEEP); v = b.version()
    Am, Bm = P1.make_matrices(N, bits, Bseed); r = P1.run_once(p, c, v, Am, Bm, sleep=NOSLEEP, wait_reset=0, wait_setup=0)
    return m, r, P1.check_result(p, r, P1.full_product(Am, Bm)), Bm
A, B = P1.make_matrices(12, 32, 3)
m, r, badl, _ = go(P1.plan(12, 6, 1), 1000)
check('v1 plan (6 x 6 tiles, 32-bit words) on the stand-in with 1,000 clocks a step: the flow stops with error 6, as the card did on 6 Dec', 'error 6' in str(r.get('error')) and m.timeouts, str(r.get('error'))[:70])
try: P2.plan(12, 6, 1, Bm=B, cps=1000); ok = False
except P1.PanelError as e: ok = 'use --n' in str(e)
check('v2 refuses that same plan in advance and names a smaller tile', ok)
n2 = P2.choose_n(12, 8192, B, cps=1000); p2 = P2.plan(12, n2, 1, Bm=B, cps=1000)
m, r, badl, _ = go(p2, 1000)
check('v2 with the tile it chose (%d) runs on the same stand-in: no timeout, C right' % n2, not badl and not m.timeouts, ' '.join(badl))
# a cap: a job of about 50% of the limit leaves room for one round only
p3 = P2.plan(12, 3, 1, Bm=B, cps=P2.WAIT_LIMIT * 0.5 / P2.worst_job_clocks(B, 12, 3, 1))
check('a job estimated at 50% of the limit gives a batch of at most 8 jobs (one round); a job of 10% allows the full 16', p3.batch_cap == 8 and P2.plan(12, 3, 1, Bm=B, cps=P2.WAIT_LIMIT * 0.1 / P2.worst_job_clocks(B, 12, 3, 1)).batch_cap == 16)
m, r, badl, _ = go(p3, P2.WAIT_LIMIT * 0.5 / P2.worst_job_clocks(B, 12, 3, 1))
check('and that plan runs on the stand-in without a timeout (batches of 8, every WAIT below the limit)', not badl and not m.timeouts and max(len(mm) for _, _, mm in p3.batches) <= 8, ' '.join(badl))
# 5 the driver
P2.P1.S.wait_reset = lambda: 0; P2.P1.S.wait_setup = lambda: 0
def drive(args):
    out = []; m = S3.JobTimeModel(nb=4, far=1 << 16, dsh=8192); b = S3.make_board(m)
    rc = P2.main(args, open_board=lambda: b, out=out.append, sleep=NOSLEEP); return rc, '\n'.join(out), m
rc, t, m = drive(['--build', 'ht4s8u32n2i1024d8192j128', '--N', '14', '--blocks', '1,4'])
check('driver, default tile 7, words below 2^8: exit 0, PASS, both lines, and the estimate line', rc == 0 and 'RESULT: PASS' in t and 'estimate (not measured)' in t and sum(1 for l in t.splitlines() if l.startswith('blocks ') and l.endswith('C is right')) == 2, t.splitlines()[-1])
rc, t, m = drive(['--build', 'ht4s8u32n2i1024d8192j128', '--N', '56', '--bits', '32', '--blocks', '4'])
check('driver, 56 x 56, 32-bit words, tile 7: exit 2 with the WAIT reason and the tile to use (nothing sent to the card)', rc == 2 and 'cannot plan' in t and '--n 4' in t and not m.jobs_run, t.splitlines()[-1][:80])
rc, t, m = drive(['--build', 'ht4s8u32n2i1024d8192j128', '--N', '24', '--bits', '32', '--n', 'auto', '--blocks', '2'])
check('driver, N 24, 32-bit words, --n auto: exit 0, PASS, no timeout on the stand-in', rc == 0 and 'RESULT: PASS' in t and not m.timeouts, [l for l in t.splitlines() if 'tiles' in l][0][60:120])
rc, t, m = drive(['--build', 'ht4s8u32n2i1024d8192j128', '--N', '12', '--n', 'x'])
check('driver, --n x: exit 2', rc == 2)
print('RESULT: %s' % ('PASS' if not bad else 'FAIL (%d)' % bad)); sys.exit(1 if bad else 0)
