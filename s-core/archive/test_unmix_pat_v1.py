#!/usr/bin/env python3
"""test_unmix_pat_v1.py (ledger #1872): programs/unmix_pat.s (optimal-transport unmixing, pattern search) on the reference interpreter, offline.
Data come from unmix_ref_v1 (thesis recipe); the expected answer is programs/examples_v11.py, written from the program's description."""
import sys, os
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); sys.path.insert(0, os.path.join(HERE, 'fpga'))
import progs, jobio as J, jobiss
import programs.examples_v11 as E
import unmix_ref_v1 as U
bad = 0
def check(name, cond, extra=''):
    global bad; print('%-118s %s %s' % (name, 'ok' if cond else 'FAIL', extra)); bad += (not cond)
U.ProblemInt.POS_MAX = 255; U.ProblemInt.WTOT = 512
ASTEP = 128
progs.register('unmix_t', os.path.join(HERE, 'programs', 'unmix_pat.s'), expect='programs.examples_v11:unmix_pat_ref', out=16, base_dir=HERE, imem=1024, dsh=8192, replace=True)
check('registers (assembles, fits, trial run does not crash)', progs.known('unmix_t'))
def make(seed, preset='medium', M=1):
    rng = np.random.default_rng(seed)
    grid, bd, mixes, A = U.make_dataset(rng, 3, M, 4, preset, 256)
    bsig = [U.signature(grid, bd[i], 16) for i in range(3)]
    out = []
    for j in range(M):
        pi = U.ProblemInt(bsig, U.signature(grid, mixes[j], 16), ASTEP)
        bs = [list(zip(pi.bx[k].tolist(), pi.bw[k].tolist())) for k in range(3)]
        cs = list(zip(pi.cx.tolist(), (pi.cw // ASTEP).tolist()))
        out.append((E.pack_inputs(bs, cs, ASTEP), pi, A[j]))
    return out
def run(inp, step=32, out_len=270):
    job = J.Job(0, 'unmix_t', inp, out_len, arg=step)
    lk = J.build_link([job], shared_words=8192, code_words=1024); return jobiss.reference(lk, job)
ok = True; n = 0; worst = 0; ev = []
errs_card = []; errs_ref = []
for seed in range(1, 7):
    for inp, pi, At in make(seed, ('low', 'medium', 'high')[seed % 3], M=2):
        st, cnt, out, steps = run(inp)
        want = E.unmix_pat_ref(inp, 32, 270); n += 1; worst = max(worst, steps)
        ok &= (st == 1 and cnt == 5 and out[:5] == want)
        ev.append(want[4])
        # the cost the program reports at its answer is the reference's cost for those counts
        ok &= (want[3] == pi.cost_counts(want[:3]))
        errs_card.append(100 * np.abs(np.array(out[:3]) / ASTEP - At).mean())
check('%d mixtures (3 variation presets): counts, best cost, sweeps equal the Python answer; the cost equals unmix_ref_v1 ProblemInt at those counts, status 1' % n, ok,
      'sweeps %d..%d, most interpreter steps %d' % (min(ev), max(ev), worst))
check('abundance error of the card answers is of the size unmix_ref_v1 reports (mean %.2f points over these %d mixtures; reference run: 3.8 to 5.9 by preset)' % (np.mean(errs_card), n), np.mean(errs_card) < 8)
inp = make(9)[0][0]
st, cnt, out, steps = run(inp, step=0)
check('arg 0 (step 0): the start counts are returned with their cost, 1 sweep', st == 1 and out[:5] == E.unmix_pat_ref(inp, 0, 270) and out[4] == 1 and out[:3] == inp[-3:])
st, cnt, out, steps = run(inp, out_len=267)
check('an output area under 270 words is refused (status 2, 0 words)', st == 2 and cnt == 0, 'status %d' % st)
st, cnt, out, steps = run(inp[:100])
check('fewer than 179 input words is refused with a step (status 2, 0 words)', st == 2 and cnt == 0, 'status %d' % st)
st, cnt, out, steps = run(inp[:100], step=0)
check('fewer than 179 input words with arg 0: status 1, 0 words (the registry trial run)', st == 1 and cnt == 0, 'status %d' % st)
# the sweep cap (arg = step + 256 * cap): stops at once with the best so far; equal to the Python answer
inp = make(3)[0][0]
for cap in (1, 5, 40):
    st, cnt, out, steps = run(inp, step=32 + 256 * cap)
    want = E.unmix_pat_ref(inp, 32 + 256 * cap, 270)
    check('cap %d sweeps: equals the Python answer, %d sweeps, status 1' % (cap, want[4]), st == 1 and out[:5] == want and out[4] <= cap, 'steps %d' % steps)
# the hardest mixture of 96 (3 presets x 32), by the Python answer, run on the interpreter with the cap I would use on the card (72)
worst = (0, None); CAP = 72
for pr in ('low', 'medium', 'high'):
    for inp_, pi_, At_ in make(11, pr, M=32):
        e = E.unmix_pat_ref(inp_, 32, 270)[4]
        if e > worst[0]: worst = (e, inp_)
st, cnt, out, steps = run(worst[1], step=32 + 256 * CAP)
want = E.unmix_pat_ref(worst[1], 32 + 256 * CAP, 270)
check('hardest of 96 mixtures (%d sweeps uncapped), cap %d: equals the Python answer (%d sweeps)' % (worst[0], CAP, want[4]), st == 1 and out[:5] == want and out[4] <= CAP,
      'interpreter steps %d = about %.2f s at 135 clocks a step and 50 MHz (estimate)' % (steps, steps * 135 / 50e6))
print('RESULT: %s' % ('PASS' if not bad else 'FAIL (%d)' % bad)); sys.exit(1 if bad else 0)
