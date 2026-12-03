#!/usr/bin/env python3
"""test_scale_t7_v2.py (ledger #1780): scale_t7_v2.py against the real shell (score_shell_v37) with a stand-in card behind `_call_scblocks`; the plan mode goes to the real host planner."""
import sys, os, io, json, tempfile, contextlib
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import score_shell_v37 as S, scale_t1_t2_v3 as T, scale_t7_v2 as X, scale_t5_t6_v2 as M
S.LINK_WAIT = 0
bad = 0
def check(name, ok):
    global bad
    print('%-130s %s' % (name[:130], 'ok' if ok else 'FAIL')); bad += 0 if ok else 1
def quiet(*a, **k): pass
SAME = M.SAME

class Card:
    """the answers the card would give: lengths by kind; faults: short = (size, kind) gives one word too few, norefuse = never refuses a job without room, neighbor = a refused job also spoils job 2, limit = window words the host accepts, noanswer_at = run number with no answer"""
    def __init__(self, short=None, norefuse=False, neighbor=False, limit=256, noanswer_at=None, wrong_at=None):
        self.n = 0; self.short, self.norefuse, self.neighbor, self.limit, self.noanswer_at, self.wrong_at = short, norefuse, neighbor, limit, noanswer_at, wrong_at; self.real = None
    def __call__(self, args):
        if args[0] == '--plan': return self.real(args)
        self.n += 1
        path = [a for a in args if isinstance(a, str) and a.endswith('.json') and a != args[args.index('--out') + 1]][0]; jobs = json.load(open(path))['jobs']
        if self.n == self.noanswer_at: return 1, 'board not found\n'
        res, badj = [], []
        for i, j in enumerate(jobs):
            inp = j['inputs']; n = len(inp) if isinstance(inp, list) else inp['seq'][1]; need = n if j['kind'] in SAME else 1; out = j.get('out_len') or need
            if 8 + n + out > self.limit: return 1, 'task %d (%s, %d window words) cannot fit the board on its own: needs 60 code words (store 1024) and %d shared words (RAM 256)\n' % (i, j['kind'], 8 + n + out, 8 + n + out)
            L = need if not (self.short and self.short == (n, j['kind'])) else need - 1
            res.append({'job': i, 'kind': j['kind'], 'result': [0] * L})
            if out < need and not self.norefuse: badj.append(i)
        if badj and self.neighbor and len(jobs) > 2: badj.append(2)
        if self.wrong_at == self.n: badj.append(len(jobs) - 1)
        json.dump(res, open(args[args.index('--out') + 1], 'w'))
        txt = 'all 4 blocks finished in 0.1 s\n  block 0: 2 jobs, 10 steps, 5000 clocks = 1.0 ms\n' + ''.join('  job %d (%s): status 2 n_out 0 (want %d words) (stand-in)\n' % (i, jobs[i]['kind'], 1) for i in sorted(set(badj)))
        return (1 if badj else 0), txt + '%d of %d jobs correct\n' % (len(jobs) - len(set(badj)), len(jobs))

REAL_RIG = T.Rig
def rig(card):
    r = REAL_RIG(say=quiet); r.sh.set['linkcheck'] = False; card.real = r.sh._call_scblocks; r.sh._call_scblocks = card; r.sh.set['out'] = os.path.join(tempfile.mkdtemp(), 'r.json'); r.sh.card_build = None; r.sh._learned = False
    for l in ['use ht4s8u32n2i1024', 'set blocks 4', 'set lw 0']: r.do(l)
    return r
import glob, shutil
def clk():
    t = [0.0]
    def now(): t[0] += 10.0; return t[0]
    return now
D = tempfile.mkdtemp()
lines = []; st = X.soak(rig(Card()), 3, 40, 7, probe_every=3, report=60, say=lines.append, now=clk(), sleep=lambda s: None, dump_dir=D)
check('T7 clean: runs go on until the time is up, every job correct, no wrong, no dump', st['runs'] >= 3 and st['wrong_run'] is None and st['noanswer'] == 0 and st['correct'] == st['jobs'] and st['jobs'] > 0 and not glob.glob(D + '/t7_dump_*'))
check('T7 clean: the fixed probe set A runs every 3rd run, answers equal each time, clocks reported', st['probes'] >= 1 and st['probe_differ'] == 0 and 'A' in st['clock_stats'])
check('T7 clean: progress lines were printed', any(l.startswith('--- ') for l in lines))
lines = []; st = X.soak(rig(Card(wrong_at=2)), 3, 40, 7, probe_every=0, say=lines.append, now=clk(), sleep=lambda s: None, dump_dir=D)
dumps = glob.glob(D + '/t7_dump_*')
check('T7 a wrong job in run 2 (card returns rc 1, as the real one): stops at once, wrong_run 2, a dump file is written', st['wrong_run'] == 2 and st['runs'] == 2 and len(dumps) == 1)
txt = open(dumps[0]).read() if dumps else ''
check('T7 the dump holds the seed, the job lines to repeat and the shell text', 'seed 7' in txt and 'add ' in txt and 'jobs correct' in txt)
lines = []; st = X.soak(rig(Card(noanswer_at=2)), 3, 40, 7, probe_every=0, say=lines.append, now=clk(), sleep=lambda s: None, dump_dir=D)
check('T7 one run with no answer: counted, the test goes on, later runs correct', st['noanswer'] == 1 and st['runs'] >= 3 and st['wrong_run'] is None and not st['gave_up'])
class Dead(Card):
    def __call__(self, args):
        if args[0] == '--plan': return self.real(args)
        return 1, 'board not found\n'
waits = []; lines = []; st = X.soak(rig(Dead()), 30, 40, 7, probe_every=0, say=lines.append, now=clk(), sleep=waits.append, dump_dir=D)
check('T7 the link never comes back: gives up after 10 in a row with growing waits (about 3 min), not 30 minutes of retries', st['gave_up'] is True and st['noanswer'] == X.GIVE_UP and st['runs'] == X.GIVE_UP and sum(waits) == sum(X.BACKOFF[:-1]))
class Ctrl(Card):
    def __call__(self, args):
        if args[0] != '--plan' and self.n >= 1: raise KeyboardInterrupt
        return Card.__call__(self, args)
st = X.soak(rig(Ctrl()), 30, 40, 7, probe_every=0, say=quiet, now=clk(), sleep=lambda s: None, dump_dir=D)
check('T7 Ctrl-C ends the test cleanly with the summary kept', st['interrupted'] is True and st['runs'] == 1)
a = X.M.mix_lines(__import__('random').Random(7), 10); b = X.M.mix_lines(__import__('random').Random(7), 10)
check('T7 the same seed gives the same job lines', a == b)
for args, rc_want, want in ((['--dry'], 0, 'dry run'), (['--minutes', '0'], 2, 'refused'), (['--jobs', '500'], 2, 'refused'), (['--dry', '--blocks', '8', '--minutes', '5'], 0, '5 minutes of random mixes of 40 jobs')):
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf): rc = X.main(args)
    check('main %s: exit %d, says %r' % (' '.join(args), rc_want, want), rc == rc_want and want in buf.getvalue())
for args, rc_want, want in ((['--minutes', '0.05', '--jobs', '10', '--probe-every', '2', '--report', '1'], 0, 'no wrong answer for the whole time'),):
    X.T.Rig = lambda **k: rig(Card()); buf = io.StringIO()
    os.chdir(D)
    with contextlib.redirect_stdout(buf): rc = X.main(args)
    X.T.Rig = REAL_RIG
    check('main with a stand-in card: exit %d, one RESULT line saying %r' % (rc_want, want), rc == rc_want and want in buf.getvalue() and buf.getvalue().count('RESULT:') == 1)
print('ALL PASSED' if not bad else '%d FAILED' % bad); sys.exit(1 if bad else 0)
