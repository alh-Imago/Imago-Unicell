#!/usr/bin/env python3
"""test_matmul_rect_v1.py (ledger #1866): programs/matmul_rect.s (row panel x column panel, sizes packed in arg) on the reference interpreter, offline."""
import sys, os, random
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); sys.path.insert(0, os.path.join(HERE, 'fpga'))
import progs, jobio as J, jobiss
import programs.examples_v9 as E9, programs.examples_v10 as E
bad = 0
def check(name, cond, extra=''):
    global bad; print('%-118s %s %s' % (name, 'ok' if cond else 'FAIL', extra)); bad += (not cond)
progs.register('mrect_t', os.path.join(HERE, 'programs', 'matmul_rect.s'), expect='programs.examples_v10:matmul_rect_ref', out=64, base_dir=HERE, imem=1024, dsh=8192, replace=True)
check('registers (assembles, fits, trial run with arg 0 gives status 1 and 0 words)', progs.known('mrect_t'))
def run(r, m, c, a, b, out_len=None):
    arg = E.pack(r, m, c); job = J.Job(0, 'mrect_t', a + b, r * c if out_len is None else out_len, arg=arg)
    lk = J.build_link([job], shared_words=8192, code_words=1024); return jobiss.reference(lk, job), arg
rnd = random.Random(21); ok = True; cnt = 0; worst = 0
shapes = [(1, 1, 1), (2, 3, 4), (3, 5, 2), (4, 4, 4), (7, 56, 7), (2, 9, 5), (1, 8, 1), (5, 1, 6), (14, 14, 14)] + [(rnd.randint(1, 8), rnd.randint(1, 20), rnd.randint(1, 8)) for _ in range(12)]
for (r, m, c) in shapes:
    for hi in (1, 255, 2 ** 32 - 1):
        a = [rnd.randint(0, hi) for _ in range(r * m)]; b = [rnd.randint(0, hi) for _ in range(m * c)]
        (st, n, out, steps), arg = run(r, m, c, a, b); cnt += 1; worst = max(worst, steps)
        ok &= (st == 1 and n == r * c and out == E.matmul_rect_ref(a + b, arg, r * c))
check('%d trials (%d shapes r x m x c, words below 2, 256, 2^32) equal the Python answer, status 1' % (cnt, len(shapes)), ok, 'most steps %d' % worst)
(st, n, out, steps), _ = run(3, 4, 2, [1] * 12, [1] * 8, out_len=5)
check('an output area smaller than r*c is refused (status 2, 0 words)', st == 2 and n == 0, 'status %d' % st)
(st, n, out, steps), _ = run(0, 0, 0, [], [], out_len=1)
check('arg 0 (all sizes 0): status 1, 0 words', st == 1 and n == 0)
(st, n, out, steps), _ = run(2, 0, 2, [], [], out_len=4)
check('m = 0: C is r*c zeros', st == 1 and n == 4 and out == [0, 0, 0, 0])
# the panels do the tile sums: C tile (I,J) = sum over K of tile(A,I,K) x tile(B,K,J), as matrix_big does on the host
ok = True
for (N, n) in ((8, 2), (12, 3), (12, 4), (14, 7)):
    g = N // n; A = [[rnd.randint(0, 255) for _ in range(N)] for _ in range(N)]; B = [[rnd.randint(0, 255) for _ in range(N)] for _ in range(N)]
    for I in range(g):
        for Jc in range(g):
            a = [A[I * n + i][k] for i in range(n) for k in range(N)]            # row panel I: n rows of N words = one run of the row-by-row matrix
            b = [B[k][Jc * n + j] for k in range(N) for j in range(n)]           # column panel J: N rows of n words
            (st, cnt_, out, steps), arg = run(n, N, n, a, b)
            want = [0] * (n * n)
            for K in range(g):
                ta = [A[I * n + i][K * n + k] for i in range(n) for k in range(n)]; tb = [B[K * n + k][Jc * n + j] for k in range(n) for j in range(n)]
                t = E9.matmul_ref(ta + tb, n, n * n); want = [(x + y) & 0xFFFFFFFF for x, y in zip(want, t)]
            ok &= (st == 1 and out == want)
check('the panel product equals the host sum of the tile products (N x n = 8x2, 12x3, 12x4, 14x7, every C tile)', ok)
# cost against the tile program: interpreter steps for the same multiply-adds (N=14, n=7: 8 tile products of 7x7 against one 7x14x7... same MACs)
ta = [rnd.randint(0, 255) for _ in range(49)]; tb = [rnd.randint(0, 255) for _ in range(49)]
j = J.Job(0, 'mrect_t', ta + tb, 49, arg=E.pack(7, 7, 7)); lk = J.build_link([j], shared_words=8192, code_words=1024); s_rect = jobiss.reference(lk, j)[3]
progs.register('matmul_t7', os.path.join(HERE, 'programs', 'matmul.s'), expect='programs.examples_v9:matmul_ref', out=64, base_dir=HERE, imem=1024, dsh=8192, replace=True)
j2 = J.Job(0, 'matmul_t7', ta + tb, 49, arg=7); lk2 = J.build_link([j2], shared_words=8192, code_words=1024); s_old = jobiss.reference(lk2, j2)[3]
check('the same 7x7 product costs about the same on the interpreter as the tile program (steps within 10%)', abs(s_rect - s_old) <= 0.10 * s_old, 'rect %d, matmul %d steps' % (s_rect, s_old))
print('RESULT: %s' % ('PASS' if not bad else 'FAIL (%d)' % bad)); sys.exit(1 if bad else 0)
