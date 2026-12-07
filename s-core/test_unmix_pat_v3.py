#!/usr/bin/env python3
"""test_unmix_pat_v3.py (ledger #1881): programs/unmix_pat_v3.s (the 64-POINT resumable unmixing unit; test_unmix_pat_v2.py is the 16-point one and is left as it is) on the reference interpreter, offline.  The main check: a search cut into units of CAP sweeps, the state handed from one unit to the next
as plain words, ends exactly where the same search run in one go ends."""
import sys, os
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); sys.path.insert(0, os.path.join(HERE, 'fpga'))
import progs, jobio as J, jobiss
import programs.examples_v13 as E
import unmix_ref_v1 as U
bad = 0
def check(name, cond, extra=''):
    global bad; print('%-118s %s %s' % (name, 'ok' if cond else 'FAIL', extra)); bad += (not cond)
U.ProblemInt.POS_MAX = 127; U.ProblemInt.WTOT = 2048; ND = 64
ASTEP, STEP0 = 128, 32
progs.register('unmix3_t', os.path.join(HERE, 'programs', 'unmix_pat_v3.s'), expect='programs.examples_v13:unmix_pat2_ref', out=16, base_dir=HERE, imem=1024, dsh=8192, replace=True)
check('registers (assembles, fits, trial run does not crash)', progs.known('unmix3_t'))
def make(seed, preset='medium', M=1):
    rng = np.random.default_rng(seed); grid, bd, mixes, A = U.make_dataset(rng, 3, M, 4, preset, 256)
    bsig = [U.signature(grid, bd[i], ND) for i in range(3)]; out = []
    for j in range(M):
        pi = U.ProblemInt(bsig, U.signature(grid, mixes[j], ND), ASTEP)
        bs = [list(zip(pi.bx[k].tolist(), pi.bw[k].tolist())) for k in range(3)]; cs = list(zip(pi.cx.tolist(), (pi.cw // ASTEP).tolist()))
        out.append((E.pack_static(bs, cs, ASTEP), A[j]))
    return out
def unit_on_card(static, state, cap, out_len=270):
    job = J.Job(0, 'unmix3_t', list(static) + list(state), out_len, arg=cap)
    lk = J.build_link([job], shared_words=8192, code_words=1024); return jobiss.reference(lk, job)
start = [ASTEP // 3, ASTEP // 3, ASTEP - 2 * (ASTEP // 3)]
# 1 units of CAP sweeps, state passed as words, against the Python unit, the one-go run and the v1 answer
ok_unit = ok_whole = True; n = 0; units_used = []; most = 0; errs = []; sweeps = []
for seed in (1, 2, 3):
    for static, At in make(seed, ('low', 'medium', 'high')[seed % 3], M=1):
        st = E.fresh_state(start, STEP0); k = 0
        while st[5] != 0:
            s_, cnt, out, steps = unit_on_card(static, st, 12); k += 1; most = max(most, steps)
            want = E.unit(static + st, st, 12)
            ok_unit &= (s_ == 1 and cnt == 14 and out[:14] == want); st = out[:14]
            if k > 60: break
        whole, _ = E.run_to_end(static, E.fresh_state(start, STEP0), 0)
        ok_whole &= (st[:6] == whole[:6] and st[4] == whole[4])
        n += 1; units_used.append(k); sweeps.append(st[4]); errs.append(100 * np.abs(np.array(st[:3]) / ASTEP - At).mean())
check('%d mixtures cut into units of 12 sweeps (%d..%d units each): every unit equals the Python unit, status 1, 14 words' % (n, min(units_used), max(units_used)), ok_unit, 'most steps in one unit %d' % most)
check('the cut search ends where the same search in one go ends (counts, best cost, sweeps, step)', ok_whole)
print('mean abundance error %.2f points; sweeps %s' % (np.mean(errs), sweeps))
# 2 a finished mixture costs almost nothing
static, _ = make(1)[0]; done, _ = E.run_to_end(static, E.fresh_state(start, STEP0), 24)
s_, cnt, out, steps = unit_on_card(static, done, 24)
check('a unit given a finished state (step 0) returns it unchanged and costs about 100 steps', s_ == 1 and cnt == 14 and out[:14] == done and steps < 150, 'steps %d' % steps)
# 3 no limit (arg 0) runs to the end in one unit; a unit's limit counts from the sweeps so far
st0 = E.fresh_state(start, STEP0)
s_, cnt, out, steps = unit_on_card(static, st0, 0)
check('arg 0 (no limit): one unit runs the search to the end', s_ == 1 and out[:14] == E.unit(static + st0, st0, 0) and out[5] == 0 and out[:6] == done[:6], 'sweeps %d, steps %d' % (out[4], steps))
s1 = E.unit(static + st0, st0, 5); s2 = E.unit(static + s1, s1, 5)
check('limit 5 then 5 more: the sweeps so far go 5, 10 (a limit counts from the state it starts with)', s1[4] == 5 and s2[4] == 10)
sa, _, oa, _ = unit_on_card(static, st0, 5); sb, _, ob, _ = unit_on_card(static, oa[:14], 5)
check('on the interpreter too: 5 sweeps, then 5 more from the saved state', oa[4] == 5 and ob[4] == 10 and ob[:14] == s2)
# 4 refusals
s_, cnt, out, steps = unit_on_card(static, st0, 24, out_len=269)
check('an output area under 270 words is refused (status 2, 0 words)', s_ == 2 and cnt == 0, 'status %d' % s_)
job = J.Job(0, 'unmix3_t', static[:300], 270, arg=24); lk = J.build_link([job], shared_words=8192, code_words=1024); r = jobiss.reference(lk, job)
check('fewer than 718 input words with a limit: status 2, 0 words', r[0] == 2 and r[1] == 0)
job = J.Job(0, 'unmix3_t', static[:300], 270, arg=0); lk = J.build_link([job], shared_words=8192, code_words=1024); r = jobiss.reference(lk, job)
check('fewer than 718 input words with arg 0: status 1, 0 words (the registry trial run)', r[0] == 1 and r[1] == 0)
print('RESULT: %s' % ('PASS' if not bad else 'FAIL (%d)' % bad)); sys.exit(1 if bad else 0)
