#!/usr/bin/env python3
"""test_gps_filter_v1.py (ledger #2210): programs/gps_filter_v1.s on the reference interpreter (jobiss), one fix per job with the state passed as words, against the Python step() of wirefab/tang/gps_chain_model_v8.py, on the model's own scenarios (clean, bad fixes, outages).  Offline, no card."""
import sys, os
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); sys.path.insert(0, os.path.join(HERE, 'fpga')); sys.path.insert(0, os.path.join(HERE, 'wirefab', 'tang'))
import progs, jobio as J, jobiss
import gps_chain_model_v8 as M
M32 = 0xFFFFFFFF
progs.register('gpsf_t', os.path.join(HERE, 'programs', 'gps_filter_v1.s'), expect='iss', out=24, base_dir=HERE, imem=1024, dsh=8192, replace=True, check=False)
print('registered:', progs.known('gpsf_t'))
def sg(v): v &= M32; return v - (1 << 32) if v >> 31 else v
def job_step(S, n, e, c):
    w = ((c & 15) << 28) | ((n & 0x3FFF) << 14) | (e & 0x3FFF)
    job = J.Job(0, 'gpsf_t', [x & M32 for x in S] + [w], 24)
    lk = J.build_link([job], shared_words=8192, code_words=1024); st, cnt, out, steps = jobiss.reference(lk, job)
    return st, cnt, [sg(x) for x in out[:24]], steps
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
    fe = M.FE(); S = M.new_state(); Sj = M.new_state(); mism = 0
    for i, (a, b) in enumerate(fixes):
        c = fe.fix(a, b); S, ol, oo, q = M.step(S, a, b, c)
        st, cnt, out, steps = job_step(Sj, a, b, c); steps_max = max(steps_max, steps); total += 1
        want = S + [ol, oo, q]
        if st != 1 or cnt != 24 or [x & M32 for x in out] != [x & M32 for x in want]:
            mism += 1
            if mism <= 3: print('MISMATCH', name, 'fix', i, 'status', st, 'first diff', [(k, out[k], want[k]) for k in range(24) if out[k] != want[k]][:4])
        Sj = out[:21]
    print('%-14s %d fixes, mismatches %d' % (name, N, mism)); bad += mism
print('FILTER JOB: %d jobs, mismatches %d, most steps in one job %d' % (total, bad, steps_max)); sys.exit(1 if bad else 0)
