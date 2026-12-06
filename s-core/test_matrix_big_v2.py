"""test_matrix_big_v2.py (ledger #1863): matrix_big_v2 offline: the tiling and the host sum against plain Python (several sizes), and the driver against a stand-in shell that really computes every tile product and writes the result file."""
import os, sys, json, tempfile, types, random
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import matrix_big_v2 as G
import programs.examples_v9 as E
bad = 0
def check(name, cond, extra=''):
    global bad; print('%-118s %s %s' % (name, 'ok' if cond else 'FAIL', extra)); bad += (not cond)
# 1 the tiling itself: tile products added on the host equal the whole product
allok = True
for n, g, bits, seed in ((2, 2, 8, 1), (3, 3, 8, 2), (4, 2, 32, 3), (5, 4, 4, 4), (1, 5, 8, 5), (15, 2, 8, 6)):
    A, B = G.make_matrices(n * g, bits, seed); jobs = G.jobs_for(A, B, n, g); res = {i: E.matmul_ref(j[3], n, n * n) for i, j in enumerate(jobs)}
    C, missing = G.assemble(jobs, res, n, g); allok &= (C == G.full_product(A, B) and missing == 0 and len(jobs) == g ** 3)
check('tiling: tile products summed on the host equal the whole product (6 shapes, words below 2^4 to 2^32, tiles 1 to 15)', allok)
A, B = G.make_matrices(6, 8, 7); jobs = G.jobs_for(A, B, 3, 2); res = {i: E.matmul_ref(j[3], 3, 9) for i, j in enumerate(jobs)}; del res[5]
C, missing = G.assemble(jobs, res, 3, 2)
check('a missing tile product is counted and the product is then wrong', missing == 1 and C != G.full_product(A, B))
check('the jobs come in the order (I, J, K) with A tile (I,K) then B tile (K,J)', [(j[0], j[1], j[2]) for j in jobs[:3]] == [(0, 0, 0), (0, 0, 1), (0, 1, 0)] and jobs[1][3][:9] == G.tile(A, 0, 1, 3) and jobs[1][3][9:] == G.tile(B, 1, 0, 3))
# 2 the driver against a stand-in shell
class FakeRig:
    def __init__(s, corrupt=None, drop=None, waves=0, different=False, add_fail=False):
        s.k = 4; s.log = []; s.jobs = []; s.corrupt, s.drop, s.waves, s.different, s.add_fail = corrupt, drop, waves, different, add_fail
        s.sh = types.SimpleNamespace(set={'out': tempfile.mktemp(suffix='.json')}); s.runs = 0
    def do(s, line):
        s.log.append(line); w = line.split()
        if w[0] == 'set' and w[1] == 'blocks': s.k = int(w[2])
        if w[0] == 'clear': s.jobs = []
        if w[0] == 'add':
            if s.add_fail: return 'error: no', 1, []
            n = int(w[-1].split('=')[1]); s.jobs.append((n, [int(x) for x in w[2:-1]]))
        if w[0] == 'run':
            s.runs += 1; res = []
            for i, (n, d) in enumerate(s.jobs):
                if s.drop == i: continue
                r = E.matmul_ref(d, n, n * n)
                if s.corrupt == i: r = [r[0] ^ 1] + r[1:]
                res.append({'job': i, 'kind': 'matmul%d' % n, 'result': r})
            json.dump(res, open(s.sh.set['out'], 'w')); nj = len(s.jobs)
            if s.waves:
                sizes = [nj // s.waves + (1 if i < nj % s.waves else 0) for i in range(s.waves)]; lines = ['waves: %d jobs in %d waves' % (nj, s.waves)]; a0 = 0
                for i, z in enumerate(sizes, 1): lines.append('  wave %d: jobs %d-%d (%d): %d of %d jobs correct, slowest block %d clocks' % (i, a0, a0 + z - 1, z, z, z, z * 500000)); a0 += z
                lines.append('%d of %d jobs correct (all waves; each wave checked)' % (nj, nj)); lines += ['job %d: MATCH' % i for i in range(nj)]
                if s.different: lines.append('job 3: DIFFERENT')
                return '\n'.join(lines), 0, []
            per = [nj // s.k + (1 if i < nj % s.k else 0) for i in range(s.k)]
            t = ''.join('  block %d: %d jobs, %d steps, %d clocks = %.2f ms\n' % (i, p, 3 + p, p * 500000, p * 10.0) for i, p in enumerate(per))
            return t + '  %d of %d jobs correct, slowest block %d clocks\n' % (nj, nj, max(per) * 500000), 0, []
        return 'ok', 0, []
    def release_link(self, wait=0): pass
class FakeProbe:
    def __init__(s): s.marks = []; s.un = False
    def mark(s, label): s.marks.append((label,))
    def uninstall(s): s.un = True
    def phases(s, i0):
        d = lambda sec, sc, o, i, sl: dict(s=sec, scans=sc, out=o, inn=i, cmd=sec * 0.5, exch=sec * 0.6, sleep=sl)
        return [('add+checks', d(0.5, 0, 0, 0, 0.0)), ('load', d(2.0, 1000, 80000, 20000, 0.1)), ('wait', d(1.0, 50, 400, 100, 0.0)), ('readback', d(0.8, 400, 4000, 40000, 0.05))]
def go(argv, probe='fake', **kw):
    lines = []; holder = {}
    def fac(a, out): holder['r'] = FakeRig(**kw); return holder['r']
    pf = (lambda out: holder.setdefault('p', FakeProbe())) if probe == 'fake' else (lambda out: None)
    rc = G.main(['--build', 'ht4s8u32n2i1024d8192j128', '--n', '3', '--g', '3'] + argv, rig_factory=fac, out=lines.append, probe_factory=pf); r = holder.get('r'); r.probe = holder.get('p') if r else None; return rc, '\n'.join(lines), r
rc, t, r = go([])
check('driver: exit 0 and PASS: 27 jobs (3 x 3 x 3), the whole 9 x 9 product equals the Python answer on 1, 2 and 4 blocks', rc == 0 and 'RESULT: PASS' in t and t.count('EQUAL to the Python product') == 3 and r.runs == 3 and len(r.jobs) == 27, t.split('\n')[-1][:70])
check('driver: it registers matmul3 (out 9) once and adds 27 jobs, each with arg=3', sum(1 for l in r.log if l.startswith('register matmul3') and 'out=9' in l) == 1 and sum(1 for l in r.log if l.startswith('add matmul3') and l.endswith('arg=3')) == 27)
check('driver: the link figures are printed (27 x 18 = 486 words in, 243 out; one send of each tile would be 162 in, 81 out; 3.0 x fewer)', '486 in' in t and '243 out' in t and '162 in, 81 out' in t and '3.0 x fewer' in t)
check('driver: card time is the slowest block (27 jobs on 1 block = 27 x 500,000 clocks = 270 ms) and scaling lines are printed', '270.0' in t and 'card time with 4 blocks against 1 block' in t)
check('phases: a PHASES table for every run with the four phase names, and the probe was removed afterwards', t.count('PHASES, blocks') == 3 and all(n in t for n in ('add+checks', 'load', 'wait', 'readback')) and r.probe.un)
check('phases: the figures are the probe\'s (load: 2.00 s, 1000 scans) and the link rate is worked out (80,000 B in 2.00 s = 39.1 KB/s; readback 40,000 B in 0.80 s = 48.8 KB/s)', '1000' in t and '39.1 KB/s' in t and '48.8 KB/s' in t)
check('phases: a mark round_start and round_end around every run (6 marks for 3 runs)', len(r.probe.marks) == 6)
rc, t, r = go(['--blocks', '4'], probe=None)
check('without a probe the test runs as v1: PASS and no PHASES table', rc == 0 and 'PHASES' not in t and 'RESULT: PASS' in t)
rc, t, r = go(['--blocks', '4'], waves=2)
check('a wave run says the phases are those of the last wave only', 'the phases are those of the last wave only' in t)
rc, t, r = go(['--blocks', '4'], corrupt=11)
check('one wrong tile product: exit 1, WRONG, and the words that differ are counted (the product has words that differ)', rc == 1 and 'WRONG' in t and 'words differ' in t and 'RESULT: FAIL' in t)
rc, t, r = go(['--blocks', '4'], drop=4)
check('one result missing from the file: exit 1 and "1 tile products missing"', rc == 1 and '1 tile products missing' in t)
rc, t, r = go(['--blocks', '4'], waves=2)
check('a run in 2 waves: read as waves, whole C equal, exit 0', rc == 0 and '2 waves' in t and 'RESULT: PASS' in t)
rc, t, r = go(['--blocks', '4'], waves=2, different=True)
check('a DIFFERENT line in the shell\'s own comparison: exit 1 even when C is equal', rc == 1 and 'NOT all correct' in t)
rc, t, r = go(['--blocks', '4', '--text', os.path.join(tempfile.gettempdir(), 'mb_text_test.txt')])
check('--text FILE is written', os.path.exists(os.path.join(tempfile.gettempdir(), 'mb_text_test.txt')) and 'blocks 4 round 1' in open(os.path.join(tempfile.gettempdir(), 'mb_text_test.txt')).read())
rc, t, r = go(['--blocks', '4'], add_fail=True); check('an add the shell refuses: exit 2', rc == 2 and 'could not run' in t)
lines = []; rc = G.main(['--build', 'ht4s8u32n2i1024d8192j128', '--n', '16'], out=lines.append); check('--n 16: exit 2 with the 244-word limit explained', rc == 2 and '244' in '\n'.join(lines))
lines = []; rc = G.main(['--build', 'ht4s8u32n2i1024d8192j128', '--blocks', '1,9', '--n', '3'], out=lines.append); check('--blocks beyond the build: exit 2', rc == 2 and 'has 4 blocks' in '\n'.join(lines))
print('FAILED %d' % bad if bad else 'all ok'); sys.exit(1 if bad else 0)
