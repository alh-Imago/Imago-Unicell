#!/usr/bin/env python3
"""test_panel_matrix_v1.py (ledger #1867): panel_matrix_v1 (the matrix product with the adding and the assembly on the card) against the offline stand-in board sim_card_v2.JobSeqModel (scripts AND jobs run on the interpreter)."""
import sys, os, time, io, contextlib
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); sys.path.insert(0, os.path.join(HERE, 'fpga'))
import panel_matrix_v1 as P, sim_card_v2 as S2, ram_kept_v3 as R, blockflow_v1 as F, batch as B
bad = 0
def check(name, cond, extra=''):
    global bad; print('%-118s %s %s' % (name, 'ok' if cond else 'FAIL', extra)); bad += (not cond)
NOSLEEP = lambda s: None
def go(N, n, nb, assemble='card', bits=8, seed=5, twice=False, sentinel_ok=True, **mk):
    p = P.plan(N, n, nb, assemble=assemble); m = S2.JobSeqModel(nb=4, far=1 << 16, dsh=8192, **mk)
    b = S2.make_board(m); c = R.Card(b, sleep=NOSLEEP); v = b.version(); A, Bm = P.make_matrices(N, bits, seed); want = P.full_product(A, Bm)
    r = P.run_once(p, c, v, A, Bm, sleep=NOSLEEP, wait_reset=0, wait_setup=0); badl = P.check_result(p, r, want)
    return p, m, c, v, A, Bm, want, r, badl
# 1 the plan
p = P.plan(56, 7, 4)
check('56 x 56, tiles 7: 64 jobs, window 8 + 2*7*56 + 49 = 841 words, 2 batches a block of 9 and 7 jobs (4 blocks, 8 nodes)', len(p.jobs) == 64 and p.window_words == 841 and len(p.nodes) == 8 and sorted({len(m) for k, bi, m in p.batches}) == [7, 9])
words = len(p.image) + 2 * p.N * p.N + 2 * p.g * p.g + sum(len(x.script().words()) for x in p.flow.nodes)      # header + code, A and B, the sentinels, the scripts
check('the host writes about 10,000 far words (the earlier design, 14 x 14 tiles, wrote 40,552)', 9000 < words < 11500, '%d words = %d bytes at 8 B a word' % (words, 8 * words))
check('every far-RAM area lies below the 65,536-word far RAM and the scripts below the data area', p.far_end <= 1 << 16 and max(n_.at + len(n_.script().words()) for n_ in p.flow.nodes) <= p.FH)
check('one header image serves every job: 8 words, in_len 2*n*N, out_off 8 + 2*n*N, out_len n*n, status 0, arg packs n, N, n', p.hdr is not None and len(p.hdr) == 8 and p.hdr[1] == 2 * 7 * 56 and p.hdr[2] == 8 + 2 * 7 * 56 and p.hdr[3] == 49 and p.hdr[4] == 0 and p.hdr[6] == 7 + 256 * 56 + 65536 * 7)
for bad_args, why in (((10, 3, 1), 'N not a multiple of n'), ((300, 5, 1), 'N above 255'), ((56, 56, 1), 'window too big for the shared RAM')):
    try: P.plan(*bad_args); ok = False
    except P.PanelError: ok = True
    check('plan refuses %s' % why, ok)
try: P.plan(8, 2, 1, assemble='x'); ok = False
except P.PanelError: ok = True
check("plan refuses an assemble mode other than 'card' or 'tile'", ok)
# 2 runs on the stand-in
for (N, n, nb) in ((8, 2, 1), (8, 2, 2), (12, 3, 4), (12, 4, 3), (14, 7, 4), (16, 4, 4)):
    for asm in ('card', 'tile'):
        p, m, c, v, A, Bm, want, r, badl = go(N, n, nb, asm)
        check('N %d, tile %d, %d blocks, assemble %s: C equals the Python product, every job reports status 1 and n*n words' % (N, n, nb, asm), not badl and len(m.jobs_run) == (N // n) ** 2 and not m.traps, ' '.join(badl))
p, m, c, v, A, Bm, want, r, badl = go(12, 3, 2)
check('the host sent only data and scripts: every job loaded its two panels by copy (3 LOAD_DATA a job, 1 header)', sum(1 for n_ in p.flow.nodes for i in range(0, len(n_.script().words()), 4) if B.decode(n_.script().words()[i:i + 4])[0] == 'LOAD_DATA') == 3 * 16)
check('a block that runs two batches runs them in order (the second node waits for the first)', all(p.flow.nodes[i + 1].deps == [p.flow.nodes[i]] for i in range(len(p.flow.nodes) - 1) if p.flow.nodes[i].blk == p.flow.nodes[i + 1].blk))
# 3 failure cases the test must see
p, m, c, v, A, Bm, want, r, badl = go(12, 3, 2, load_noop=True)
check('a flow whose loads do nothing is reported (wrong C and/or jobs that did not report)', bool(badl), '; '.join(badl)[:100])
p, m, c, v, A, Bm, want, r, badl = go(8, 2, 1)
want_bad = [row[:] for row in want]; want_bad[3][4] ^= 1
check('one wrong word in the expected C is found (1 of 64)', any('1 of 64' in x for x in P.check_result(p, r, want_bad)))
# 4 kept memory: far RAM and every block's shared RAM keep their contents between runs, so a run must not pass on the answers of the run before
p = P.plan(8, 2, 1); m = S2.JobSeqModel(nb=4, far=1 << 16, dsh=8192); b = S2.make_board(m); c = R.Card(b, sleep=NOSLEEP); v = b.version(); A, Bm = P.make_matrices(8, 8, 9); want = P.full_product(A, Bm)
r1 = P.run_once(p, c, v, A, Bm, sleep=NOSLEEP, wait_reset=0, wait_setup=0)
A2, B2 = P.make_matrices(8, 8, 10); want2 = P.full_product(A2, B2)
m.load_noop = True; r2 = P.run_once(p, c, v, A2, B2, sleep=NOSLEEP, wait_reset=0, wait_setup=0); m.load_noop = False
check('first run right; a second run with NEW matrices and the copies disabled (old data kept in far and shared RAM) is NOT accepted', not P.check_result(p, r1, want) and bool(P.check_result(p, r2, want2)), '; '.join(P.check_result(p, r2, want2))[:80])
m.skip_jobs = True; r3 = P.run_once(p, c, v, A2, B2, sleep=NOSLEEP, wait_reset=0, wait_setup=0); m.skip_jobs = False
check('a third run in which no job runs (old answers still in the windows) is NOT accepted: the fresh header leaves status 0, the sentinel is overwritten with 0', any('did not report' in x for x in P.check_result(p, r3, want2)), '; '.join(P.check_result(p, r3, want2))[:80])
r4 = P.run_once(p, c, v, A2, B2, sleep=NOSLEEP, wait_reset=0, wait_setup=0)
check('a fourth, normal run on the same board with the second matrices is right (the flow can be run again)', not P.check_result(p, r4, want2))
# 5 the driver
def drive(argv, **kw):
    buf = []; holder = {}
    def opener():
        pp = P.plan(int(kw.get('N', 8)), int(kw.get('n', 2)), 1); return None
    return buf
def fake_main(args, nb_model=4):
    out = []
    # the driver builds its own plans; give it a board whose model holds the links of every plan it will build (all run identical sizes)
    N = int(args[args.index('--N') + 1]); n = int(args[args.index('--n') + 1]); asm = args[args.index('--assemble') + 1] if '--assemble' in args else 'card'
    m = S2.JobSeqModel(nb=4, far=1 << 16, dsh=8192); b = S2.make_board(m)
    rc = P.main(args, open_board=lambda: b, out=out.append, sleep=NOSLEEP); return rc, '\n'.join(out)
import panel_matrix_v1
panel_matrix_v1.S.wait_reset = lambda: 0; panel_matrix_v1.S.wait_setup = lambda: 0
rc, t = fake_main(['--build', 'ht4s8u32n2i1024d8192j128', '--N', '12', '--n', '3', '--blocks', '1,4', '--rounds', '1'])
check('driver: exit 0, PASS, one line for each of 1 and 4 blocks, with wall, load, run, card, readback and the link words', rc == 0 and 'RESULT: PASS' in t and sum(1 for l in t.splitlines() if l.startswith('blocks ') and l.endswith('C is right')) == 2 and 'blocks 1:' in t and 'blocks 4:' in t and 'words out' in t, t.splitlines()[-1])
rc, t = fake_main(['--build', 'ht4s8u32n2i1024d8192j128', '--N', '12', '--n', '3', '--blocks', '2', '--assemble', 'tile'])
check('driver: assemble tile also passes', rc == 0 and 'C is right' in t)
rc, t = fake_main(['--build', 'ht4s8u32n2i1024d8192j128', '--N', '12', '--n', '5', '--blocks', '1'])
check('driver: N not a multiple of n: exit 2 with the reason', rc == 2 and 'multiple' in t, t.splitlines()[-1][:80])
rc, t = fake_main(['--build', 'ht4s8u32n2i1024d8192j128', '--N', '12', '--n', '3', '--blocks', '1,9'])
check('driver: --blocks beyond the build: exit 2', rc == 2 and 'has 4 blocks' in t)
print('RESULT: %s' % ('PASS' if not bad else 'FAIL (%d)' % bad)); sys.exit(1 if bad else 0)
