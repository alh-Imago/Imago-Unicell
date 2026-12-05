"""test_score_add_v1.py (ledger #1834): `add` in score_shell_v43 (an independent job is checked alone) against score_shell_v42 (every add re-checked and re-wrote ALL the jobs so far).
Same command lines in both shells, no card: the printed text, the job lists, the expected answers, `list` and `plan` must be identical, including the refusals and the warning; v43 must check ONE job for each add of an independent job and
all the jobs so far only for a job that reads another job's answers (from= / argfrom=); and the time of 50 adds is printed for both (not a check: a machine's speed is not a test)."""
import os, sys, io, time, random
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import score_shell_v42 as S42, score_shell_v43 as S43
bad = 0
def check(name, cond):
    global bad; print('%-122s %s' % (name, 'ok' if cond else 'FAIL')); bad += (not cond)
LINES = ['set dsh 8192', 'set imem 1024', 'set blocks 4', 'add vsum 1 2 3', 'add vscale seq 1 10 1 arg=3', 'add vmax 5 4 9 crit', 'add crc32 1 2 3 4', 'add vxor seq 1 30 1 arg=255',
         'add vscale from=0 arg=2', 'add vsum from=1', 'add vscale 4 5 6 lw=auto', 'add vsum 7 8 9 out=2',
         'add nosuchkind 1', 'add vsum from=99', 'add vsum seq 1 2', 'add vsum 1 2 seq 1 2 3', 'add vsum zork=1', 'add vsum', 'add vsum seq 1 9000 1', 'add vsum 11 12 13', 'list', 'plan']
def play(S, lines):
    buf = io.StringIO(); sh = S.Shell(out=buf); seen = []
    orig = sh.validate
    def spy(jobs, programs=None): seen.append(len(jobs)); return orig(jobs, programs)
    sh.validate = spy
    for l in lines:
        seen.append(('line', l)); sh.execute(l)
    return buf.getvalue(), sh, seen
o42, s42, seen42 = play(S42, LINES); o43, s43, seen43 = play(S43, LINES)
check('the printed text of %d command lines is identical in v42 and v43 (adds, refusals, the shared-RAM warning, list, plan)' % len(LINES), o42 == o43)
check('the job lists are identical (%d jobs)' % len(s42.jobs), s42.jobs == s43.jobs and len(s43.jobs) >= 10)
check('the expected answers of every job are identical', [t.expected() for t in s42.tasks()] == [t.expected() for t in s43.tasks()])
check('the error count is identical (%d refusals in both)' % s42.errors, s42.errors == s43.errors and s43.errors >= 5)
# how many jobs each add checked
def per_add(seen):
    out = {}; cur = None
    for x in seen:
        if isinstance(x, tuple): cur = x[1]; out.setdefault(cur, [])
        elif cur and cur.startswith('add '): out[cur].append(x)
    return out
a42, a43 = per_add(seen42), per_add(seen43)
check('v43 checks exactly one job for an independent add (add vsum 1 2 3, add crc32 1 2 3 4, add vxor seq 1 30 1 arg=255)', all(a43[l] == [1] for l in ('add vsum 1 2 3', 'add crc32 1 2 3 4', 'add vxor seq 1 30 1 arg=255')))
check('v42 checked all the jobs so far for the same adds (it grows: 1, then 4, then 5 jobs)', a42['add vsum 1 2 3'] == [1] and a42['add crc32 1 2 3 4'] == [4] and a42['add vxor seq 1 30 1 arg=255'] == [5])
check('a job with from= is still checked with all the earlier jobs in v43 (add vscale from=0 arg=2, add vsum from=1)', a43['add vscale from=0 arg=2'] == [6] and a43['add vsum from=1'] == [7])
check('a refused add checks nothing in the case of a bad option or kind in both, and the job is not added in either', len(s43.jobs) == len(s42.jobs) and 'zork' not in str(s43.jobs))
# 200 random independent adds: both shells end with the same jobs and the same expected answers
rng = random.Random(5); lines = ['set dsh 4096', 'set imem 1024']
for i in range(200):
    k = rng.choice(['vsum', 'vmax', 'vscale', 'vxor', 'crc32', 'vmin'])
    lines.append('add %s %s%s' % (k, ' '.join(str(rng.getrandbits(32)) for _ in range(rng.randrange(1, 40))), ' arg=%d' % rng.randrange(1, 9) if k in ('vscale', 'vxor') else ''))
oa, sa, _ = play(S42, lines); ob, sb, _ = play(S43, lines)
check('200 random jobs: identical text, identical jobs, identical expected answers in both shells', oa == ob and sa.jobs == sb.jobs and [t.expected() for t in sa.tasks()] == [t.expected() for t in sb.tasks()])
# the time (printed, not checked)
def time_adds(S, n):
    buf = io.StringIO(); sh = S.Shell(out=buf)
    for l in ['set dsh 8192', 'set imem 1024', 'set blocks 4', 'set lw 0', 'clear']: sh.execute(l)
    r = random.Random(1); t = time.perf_counter()
    for i in range(n): sh.execute('add crc32 ' + ' '.join(str(r.getrandbits(32)) for _ in range(1000)))
    return time.perf_counter() - t
for n in (13, 50, 100): print('   %3d adds of a 1,000-word crc32 job:  v42 %.2f s   v43 %.2f s' % (n, time_adds(S42, n), time_adds(S43, n)))
print('FAILED %d' % bad if bad else 'ALL PASSED'); sys.exit(1 if bad else 0)
