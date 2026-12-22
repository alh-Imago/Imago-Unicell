#!/usr/bin/env python3
"""test_gps_filter_v3.py (ledger #2215): programs/gps_filter_v3.s on the reference interpreter (jobiss), one fix per job with the state passed as words, against the Python step() of wirefab/tang/gps_chain_model_v8.py, on the model's own scenarios (clean, bad fixes, outages).  Offline, no card."""
import sys, os
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); sys.path.insert(0, os.path.join(HERE, 'fpga')); sys.path.insert(0, os.path.join(HERE, 'wirefab', 'tang'))
import progs, jobio as J, jobiss
import gps_chain_model_v8 as M, gps_chain_model_v9 as M9
M32 = 0xFFFFFFFF
progs.register('gpsf3_t', os.path.join(HERE, 'programs', 'gps_filter_v3.s'), expect='iss', out=22, base_dir=HERE, imem=1024, dsh=8192, replace=True, check=False)
print('registered:', progs.known('gpsf3_t'))
def answer(S):
    cl = lambda v: max(-8192, min(8191, v)); nn = cl((S[0] + 8) >> 4); ee = cl((S[1] + 8) >> 4)
    g = S[8]; gq = 0 if g == 0 else 1 if g < 3 else 2 if g < 6 else 3
    q = gq | (4 if S[7] else 0) | (8 if S[9] else 0)
    return (q << 28) | ((nn & 0x3FFF) << 14) | (ee & 0x3FFF)
def sg(v): v &= M32; return v - (1 << 32) if v >> 31 else v
def job_step(S, n, e, c):
    w = ((c & 15) << 28) | ((n & 0x3FFF) << 14) | (e & 0x3FFF)
    job = J.Job(0, 'gpsf3_t', [w] + [x & M32 for x in S], 22, hdr_out_len=1)
    lk = J.build_link([job], shared_words=8192, code_words=1024); win, steps = jobiss.run_class(lk, job.cid, J.prepare(lk, job)); st, cnt, out = win[J.F_STATUS], win[J.F_NOUT], win[job.out_off:job.out_off + 22]
    return st, cnt, [sg(x) for x in out[:22]], steps
bad = 0; steps_max = 0; total = 0
for name, p, burst in [('clean', 0.0, 0), ('20 % bad', 0.20, 0), ('outages 30 s', 0, 30), ('outages 120 s', 0, 120)]:
    N = int(sys.argv[1]) if len(sys.argv) > 1 else 400
    import random, math
    rnd = random.Random(2203); tr = M.make_track(N, rnd)
    fixes = [(int(round((y + rnd.gauss(0, 2)) / 1.113)), int(round((x + rnd.gauss(0, 2)) / 0.670))) for x, y in tr]
    r2 = random.Random(77); badset = set()
    if burst:
        for s0 in (100, 200, 300): badset |= set(range(s0, s0 + burst))
    else: badset = {i for i in range(1, N) if r2.random() < p}
    fixes = [M.corrupt_bit(a, b, r2) if i in badset else (a, b) for i, (a, b) in enumerate(fixes)]
    fe = M9.FE9(); S = M.new_state(); Sj = M.new_state(); mism = 0; dts = [1] * N
    for gi, gd in ((100, 128), (200, 12), (300, 48), (301, 1), (400, 6)):
        if gi < N: dts[gi] = gd
    for i, (a, b) in enumerate(fixes):
        c, gap = fe.fix(a, b, dts[i]); S, ol, oo, q = M9.step9(S, a, b, c, gap); nib = (8 if gap else 0) | (c if c in (0, 1, 2) else 3)
        st, cnt, out, steps = job_step(Sj, a, b, nib); steps_max = max(steps_max, steps); total += 1
        want = [answer(S)] + S
        if st != 1 or cnt != 1 or [x & M32 for x in out] != [x & M32 for x in want]:
            mism += 1
            if mism <= 3: print('MISMATCH', name, 'fix', i, 'status', st, 'first diff', [(k, out[k], want[k]) for k in range(22) if out[k] != want[k]][:4])
        Sj = out[1:22]
    print('%-14s %d fixes, mismatches %d' % (name, N, mism)); bad += mism
print('FILTER JOB: %d jobs, mismatches %d, most steps in one job %d' % (total, bad, steps_max)); sys.exit(1 if bad else 0)
