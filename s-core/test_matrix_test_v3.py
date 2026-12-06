"""test_matrix_test_v3.py (ledger #1858): matrix_test_v3 offline: the program against the Python answer on the reference interpreter (several n, small and full-size words, a bad out size), and the driver against a stand-in shell."""
import os, sys, random
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import matrix_test_v3 as M, progs, jobio as J, jobiss
import programs.examples_v9 as E
bad = 0
def check(name, cond, extra=''):
    global bad; print('%-118s %s %s' % (name, 'ok' if cond else 'FAIL', extra)); bad += (not cond)
# 1 the program
progs.register('matmul_t', os.path.join(HERE, 'programs', 'matmul.s'), expect='programs.examples_v9:matmul_ref', out=64, base_dir=HERE, imem=1024, dsh=8192, replace=True)
rnd = random.Random(11); allok = True; cnt = 0; worst = 0
for n in (1, 2, 3, 4, 5, 7, 8):
    for hi in (1, 255, 2 ** 32 - 1):
        a = [rnd.randint(0, hi) for _ in range(n * n)]; b = [rnd.randint(0, hi) for _ in range(n * n)]
        job = J.Job(0, 'matmul_t', a + b, n * n, arg=n); lk = J.build_link([job], shared_words=8192, code_words=1024)
        st, c, out, steps = jobiss.reference(lk, job); cnt += 1; worst = max(worst, steps)
        allok &= (st == 1 and c == n * n and out == E.matmul_ref(a + b, n, n * n))
check('matmul.s: %d trials (n 1..8, words below 2, 256, 2^32) equal the Python answer on the reference interpreter, status 1' % cnt, allok, 'most steps %d' % worst)
job = J.Job(0, 'matmul_t', [1, 2, 3, 4] * 2, 3, arg=2); lk = J.build_link([job], shared_words=8192, code_words=1024); st, c, out, steps = jobiss.reference(lk, job)
check('an output area smaller than n*n is refused (status 2)', st == 2 and c == 0, 'status %d' % st)
a = [3, 5, 7, 9]; b = [2, 0, 1, 4]
check('a worked 2x2 example: [[3,5],[7,9]] x [[2,0],[1,4]] = [[11,20],[23,36]]', E.matmul_ref(a + b, 2, 4) == [11, 20, 23, 36])
# 2 the driver against a stand-in shell
class FakeRig:
    def __init__(s, wrong=False, add_fail=False, waves=0, short=0, different=False): s.waves, s.short, s.different = waves, short, different; s.k = 4; s.jobs = 0; s.log = []; s.wrong = wrong; s.add_fail = add_fail; s.runs = 0
    def do(s, line):
        s.log.append(line); w = line.split()
        if w[0] == 'set' and w[1] == 'blocks': s.k = int(w[2])
        if w[0] == 'clear': s.jobs = 0
        if w[0] == 'add':
            if s.add_fail: return 'error: too many words', 1, []
            s.jobs += 1
        if w[0] == 'run' and s.waves:
            s.runs += 1; sizes = [(s.jobs - s.short) // s.waves + (1 if i < (s.jobs - s.short) % s.waves else 0) for i in range(s.waves)]; a0 = 0; lines = ['\x1b[33mwaves:\x1b[0m %d jobs in %d waves (too big for one run)' % (s.jobs, s.waves)]
            for i, z in enumerate(sizes, 1): lines.append('  wave %d: jobs %d-%d (%d): %d of %d jobs correct, slowest block %d clocks' % (i, a0, a0 + z - 1, z, z, z, z * 1000000)); a0 += z
            lines.append('results of all %d jobs written to shell_results.json' % s.jobs); lines.append('%d of %d jobs correct (all waves; each wave checked against the answers of the data it was fed)' % (s.jobs - 1, s.jobs - 1))
            lines.append('job 0: ' + ('DIFFERENT' if s.different else 'MATCH')); return '\n'.join(lines), 0, []
        if w[0] == 'run':
            s.runs += 1; per = [s.jobs // s.k + (1 if i < s.jobs % s.k else 0) for i in range(s.k)]
            t = ''.join('  block %d: %d jobs, %d steps, %d clocks = %.2f ms\n' % (i, p, 3 + p, p * 400000, p * 8.0) for i, p in enumerate(per))
            return t + '  %d of %d jobs correct, slowest block %d clocks\n' % (s.jobs - (1 if s.wrong else 0), s.jobs, max(per) * 400000), 0, []
        return 'ok', 0, []
    def release_link(self, wait=0): pass
def go(argv, **kw):
    lines = []; holder = {}
    def fac(a, out): holder['r'] = FakeRig(**kw); return holder['r']
    rc = M.main(['--build', 'ht4s8u32n2i1024d8192j128'] + argv, rig_factory=fac, out=lines.append); return rc, '\n'.join(lines), holder.get('r')
rc, t, r = go(['--tiles', '8', '--rounds', '2'])
check('driver: exit 0, PASS, 6 runs (blocks 1,2,4 x 2 rounds)', rc == 0 and 'RESULT: PASS' in t and r.runs == 6, 'runs %d' % r.runs)
check('driver: registers matmul8 once, adds 8 jobs each with arg=8', sum(1 for l in r.log if l.startswith('register matmul8')) == 1 and sum(1 for l in r.log if l.startswith('add matmul8') and l.endswith('arg=8')) == 8)
check('driver: the table has blocks, wall, card, spread, MAC/s and the scaling lines (1 -> 2: 2.00 x, 1 -> 4: 4.00 x)', 'MAC/s card' in t and 'card time with 2 blocks against 1 block: 2.00 x' in t and 'card time with 4 blocks against 1 block: 4.00 x' in t)
check('driver: the new columns are there and the old Python column is gone', 'card share' in t and 'ms a tile' in t and 'vs Python' not in t)
check('driver: only the first run is marked as carrying the one-off card check', t.count('one-off card check') == 1)
check('driver: card ms of the slowest block comes from the block lines (8 tiles on 1 block = 64.00 ms)', 'card time 64.00 ms' in t)
rc, t, r = go(['--tiles', '8', '--rounds', '1', '--blocks', '4'], wrong=True)
check('a run with a wrong tile: exit 1 and FAIL', rc == 1 and 'NOT ALL CORRECT' in t and 'RESULT: FAIL' in t)
rc, t, r = go(['--tiles', '4'], add_fail=True)
check('an add the shell refuses: exit 2 with the shell\'s message', rc == 2 and 'too many words' in t)
rc, t, _ = go(['--blocks', '1,9']); check('--blocks beyond the build: exit 2', rc == 2 and 'has 4 blocks' in t)
rc, t, _ = go(['--n', '60']); check('a tile that does not fit the shared RAM: exit 2', rc == 2 and 'shared words' in t)
rc, t, _ = go(['--bits', '40']); check('--bits above 32: exit 2', rc == 2)
check('make_tiles is repeatable and within the bit limit', M.make_tiles(3, 4, 6, 1) == M.make_tiles(3, 4, 6, 1) and max(max(x) for x in M.make_tiles(5, 4, 6, 1)) < 64 and len(M.make_tiles(3, 4, 6, 1)[0]) == 32)
rr = M.parse_run('  block 0: 4 jobs, 7 steps, 1600000 clocks = 32.00 ms\n  64 of 64 jobs correct, slowest block 1600000 clocks\n')
check('parse_run reads the block lines and the correct count', rr['correct'] == 64 and rr['total'] == 64 and rr['blocks'] == [dict(blk=0, jobs=4, steps=7, clocks=1600000, ms=32.0)])
# wave mode (a run too big for one run, as 15x15 tiles on the card)
rc, t, r = go(['--tiles', '8', '--rounds', '1', '--blocks', '4'], waves=3)
check('waves: 8 jobs in 3 waves are read (no block lines needed): exit 0, PASS, the wave sizes add up to 8', rc == 0 and 'RESULT: PASS' in t and '3 waves, 8 jobs run of 8' in t and 'waves: 3 jobs, 3 jobs, 2 jobs' in t, t.split('\n')[1][:90])
check('waves: card time is the sum of the slowest block of each wave (3+3+2 jobs x 1,000,000 clocks = 8,000,000 clocks = 160 ms at 50 MHz)', 'card time 160.00 ms' in t)
check('waves: spread is shown as n/a and the shell\'s own total line is shown (it may differ from the jobs run)', 'n/a' in t and 'shell total line: 7 of 7' in t)
rc, t, r = go(['--tiles', '8', '--rounds', '1', '--blocks', '4'], waves=3, short=4)
check('waves: only 4 of 8 jobs in the waves: exit 1 and the shortfall is visible (4 jobs run of 8)', rc == 1 and '4 jobs run of 8' in t and 'NOT ALL CORRECT' in t)
rc, t, r = go(['--tiles', '8', '--rounds', '1', '--blocks', '4'], waves=2, different=True)
check('waves: a DIFFERENT line in the shell\'s final comparison: exit 1', rc == 1 and 'DIFFERENT lines 1' in t)
import tempfile; _tf = tempfile.mktemp(suffix='.txt'); rc, t, r = go(['--tiles', '4', '--rounds', '1', '--blocks', '2', '--text', _tf], waves=2)
check('--text FILE writes the whole text of the runs', os.path.exists(_tf) and 'blocks 2 round 1' in open(_tf).read() and 'wave 1' in open(_tf).read()); os.path.exists(_tf) and os.remove(_tf)
print('FAILED %d' % bad if bad else 'all ok'); sys.exit(1 if bad else 0)
