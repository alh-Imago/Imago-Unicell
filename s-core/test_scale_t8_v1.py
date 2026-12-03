#!/usr/bin/env python3
"""test_scale_t8_v1.py (ledger #1787): scale_t8_v1.py against the real shell (score_shell_v37) with a stand-in card behind `_call_scblocks`; the plan mode goes to the real host planner."""
import sys, os, io, json, tempfile, contextlib
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import score_shell_v37 as S, scale_t1_t2_v4 as T, scale_t8_v1 as X, scale_t5_t6_v3 as M
S.LINK_WAIT = 0
bad = 0
def check(name, ok):
    global bad
    print('%-130s %s' % (name[:130], 'ok' if ok else 'FAIL')); bad += 0 if ok else 1
def quiet(*a, **k): pass
SAME = M.SAME

class Card:
    """a stand-in card: every job answers; bad_cell = (kind, lw) makes that kind at that width wrong (rc 1 and the real line format, as scblocks does); noanswer_at = run number with no answer"""
    def __init__(self, bad_cell=None, noanswer_at=None): self.n = 0; self.bad_cell = bad_cell; self.noanswer_at = noanswer_at; self.real = None; self.seen = []
    def __call__(self, args):
        if args[0] == '--plan': return self.real(args)
        self.n += 1
        path = [a for a in args if isinstance(a, str) and a.endswith('.json') and a != args[args.index('--out') + 1]][0]; jobs = json.load(open(path))['jobs']
        if self.n == self.noanswer_at: return 1, 'board not found\n'
        res, badj = [], []
        for i, j in enumerate(jobs):
            inp = j['inputs']; n = len(inp) if isinstance(inp, list) else inp['seq'][1]; need = n if j['kind'] in SAME else 1
            self.seen.append((j['kind'], j.get('lw'))); res.append({'job': i, 'kind': j['kind'], 'result': [0] * need})
            if self.bad_cell == (j['kind'], j.get('lw')): badj.append(i)
        json.dump(res, open(args[args.index('--out') + 1], 'w'))
        txt = 'all 8 blocks finished in 0.1 s\n  block 0: 2 jobs, 10 steps, 5000 clocks = 0.1 ms\n' + ''.join('  job %d (%s): status 3 n_out 4 (want 4 words) (stand-in)\n' % (i, jobs[i]['kind']) for i in badj)
        return (1 if badj else 0), txt + '%d of %d jobs correct\n' % (len(jobs) - len(badj), len(jobs))

REAL_RIG = T.Rig
def rig(card):
    r = REAL_RIG(say=quiet); r.sh.set['linkcheck'] = False; card.real = r.sh._call_scblocks; r.sh._call_scblocks = card; r.sh.set['out'] = os.path.join(tempfile.mkdtemp(), 'r.json'); r.sh.card_build = None; r.sh._learned = False
    for l in ['set blocks 8', 'set slices 8', 'set unit-lw 5', 'set imem 1024', 'set lw none']: r.do(l)
    return r

import random, re
def lines_of(rig): return rig
# the ladder and the mixed rounds
c = Card(); lines = []; o = X.t8(rig(c), 3, 40, 8, put=lines.append)
check('T8 clean: 6 ladder runs (lw 0 to 5) all correct, 3 mixed rounds of 40 jobs all correct, nothing wrong or unanswered', o['wrong'] == 0 and o['noanswer'] == 0 and [s for _, s in o['ladder']] == ['ok'] * 6 and [s for _, s in o['rows']] == ['ok'] * 3 and o['jobs'] == 6 * 9 + 120 and o['correct'] == o['jobs'])
check('T8 the ladder sends every kind at every width (9 kinds x 6 widths) and the mixed rounds use all six widths', {(k, w) for k, w in c.seen[:54]} == {(k, w) for k, _ in M.MIX for w in range(6)} and {w for _, w in c.seen[54:]} == set(range(6)))
check('T8 prints one line per width and the packing of every mixed round from the real planner', sum(1 for l in lines if l.startswith('lw ')) == 6 and sum(1 for l in lines if l.startswith('   packing: block 0:')) == 3 and any('lw0:' in l and 'lw5:' in l for l in lines))
o = X.t8(rig(Card(bad_cell=('vprefix', 3))), 2, 40, 8, put=quiet)
check('T8 one kind wrong at one width (vprefix at lw 3): found by name in the ladder and counted wrong, others correct', o['wrong'] >= 1 and 'vprefix@lw3' in o['bad_cells'] and dict(o['ladder'])[3] == 'wrong' and dict(o['ladder'])[2] == 'ok')
o = X.t8(rig(Card(noanswer_at=2)), 1, 20, 8, put=quiet)
check('T8 a run with no answer (the ladder run for lw 1): counted as no answer, the other runs still go on', o['noanswer'] == 1 and o['wrong'] == 0 and dict(o['ladder'])[1] == 'noanswer' and dict(o['ladder'])[5] == 'ok')
a = X.mixed_lines(random.Random(8), 12); b = X.mixed_lines(random.Random(8), 12); d = X.mixed_lines(random.Random(9), 12)
check('T8 the same seed gives the same job lines, another seed other ones; every add line carries lw=N', a == b and a != d and all(re.search(r'lw=[0-5]$', l) for l in a[1:]))
import re
for args, rc_want, want in ((['--dry'], 0, 'dry run'), (['--rounds', '0'], 2, 'refused'), (['--jobs', '500'], 2, 'refused')):
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf): rc = X.main(args)
    check('main %s: exit %d, says %r' % (' '.join(args), rc_want, want), rc == rc_want and want in buf.getvalue())
for name, card, rc_want, want in (('clean', Card(), 0, 'every answer correct at every width'), ('a wrong cell', Card(bad_cell=('vmax', 5)), 1, 'FAULT FOUND in vmax@lw5'), ('no answer', Card(noanswer_at=1), 3, 'no wrong answer, but 1 run')):
    X.T.Rig = lambda build='x', say=quiet, blocks=8, c=card: rig(c); buf = io.StringIO()
    with contextlib.redirect_stdout(buf): rc = X.main(['--rounds', '1', '--jobs', '10', '--build', 'ht4s8u32n2i1024', '--blocks', '4'])
    X.T.Rig = REAL_RIG
    check('main with a stand-in card, %s: exit %d and one RESULT line saying %r' % (name, rc_want, want), rc == rc_want and want in buf.getvalue() and buf.getvalue().count('RESULT:') == 1)
print('FAILED %d' % bad if bad else 'ALL PASSED'); sys.exit(1 if bad else 0)
