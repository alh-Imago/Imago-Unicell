#!/usr/bin/env python3
"""test_scale_t9_v1.py (ledger #1790): scale_t9_v1.py against the real shell (score_shell_v38) with a stand-in card behind `_call_scblocks`; the plan mode goes to the real host planner."""
import sys, os, io, json, tempfile, contextlib
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import score_shell_v38 as S, scale_t1_t2_v4 as T, scale_t9_v1 as X, scale_t5_t6_v3 as M
S.LINK_WAIT = 0
bad = 0
def check(name, ok):
    global bad
    print('%-130s %s' % (name[:130], 'ok' if ok else 'FAIL')); bad += 0 if ok else 1
def quiet(*a, **k): pass
SAME = M.SAME


import random, re
from programs.examples import vmax_ref, vprefix_ref, vgain_ref, crc32_ref
from programs.examples_v2 import vmin_ref, vxor_ref
from programs.examples_v3 import vcount_ref
def answer(kind, inp, arg):
    arg = arg or 0
    if kind == 'vsum': return [sum(inp) & 0xffffffff]
    if kind == 'vscale': return [(2 * x + 1) & 0xffffffff for x in inp]
    f = dict(vmax=vmax_ref, vprefix=vprefix_ref, vgain=vgain_ref, crc32=crc32_ref, vmin=vmin_ref, vxor=vxor_ref, vcount=vcount_ref)[kind]
    return list(f(inp, arg, 1))
class Card:
    """a stand-in card that gives the TRUE answers (so pipelines and merges can be checked); faults: wrong_partial = add 1 to the answer of the n-th job of the n-th run on a chunk run (no rc change: the shell cannot see it, the host must), bad_job = (run number, job) reported wrong with rc 1, noanswer_at = run number"""
    def __init__(self, wrong_partial=None, bad_job=None, noanswer_at=None): self.n = 0; self.wrong_partial = wrong_partial; self.bad_job = bad_job; self.noanswer_at = noanswer_at; self.real = None
    def __call__(self, args):
        if args[0] == '--plan': return self.real(args)
        self.n += 1
        path = [a for a in args if isinstance(a, str) and a.endswith('.json') and a != args[args.index('--out') + 1]][0]; jobs = json.load(open(path))['jobs']
        if self.n == self.noanswer_at: return 1, 'board not found\n'
        res = []; badj = []
        for i, j in enumerate(jobs):
            inp = j['inputs']; inp = inp if isinstance(inp, list) else list(range(inp['seq'][0], inp['seq'][0] + inp['seq'][1] * inp['seq'][2], inp['seq'][2]))
            r = answer(j['kind'], inp, j.get('arg'))
            if self.wrong_partial and self.wrong_partial[0] == self.n and self.wrong_partial[1] == i: r = [(r[0] + 1) & 0xffffffff]
            res.append({'job': i, 'kind': j['kind'], 'result': r})
            if self.bad_job == (self.n, i): badj.append(i)
        json.dump(res, open(args[args.index('--out') + 1], 'w'))
        txt = 'all 8 blocks finished in 0.1 s\n  block 0: 2 jobs, 10 steps, 5000 clocks = 0.1 ms\n' + ''.join('  job %d (%s): status 3 n_out 4 (want 4 words) (stand-in)\n' % (i, jobs[i]['kind']) for i in badj)
        return (1 if badj else 0), txt + '%d of %d jobs correct\n' % (len(jobs) - len(badj), len(jobs))
REAL_RIG = T.Rig
def rig(card):
    r = REAL_RIG(say=quiet); r.sh.set['linkcheck'] = False; card.real = r.sh._call_scblocks; r.sh._call_scblocks = card; r.sh.set['out'] = os.path.join(tempfile.mkdtemp(), 'res.json')
    for l in ['set blocks 8', 'set slices 8', 'set unit-lw 5', 'set imem 1024', 'set lw 0']: r.do(l)
    return r
lines = []; o = X.t9a(rig(Card()), 12, 9, put=lines.append)
check('T9a clean: 12 pipelines (40 or so jobs) in 4 stages, all correct, nothing wrong or unanswered', o['wrong'] == 0 and o['noanswer'] == 0 and o['jobs'] == 41 and o['correct'] == 41 and o['stages'] == 4)
o = X.t9a(rig(Card(bad_job=(1, 5))), 12, 9, put=lines.append)
check('T9a a wrong job (rc 1): counted as wrong, not as no answer', o['wrong'] == 1 and o['noanswer'] == 0 and any('WRONG' in l for l in lines))
o = X.t9a(rig(Card(noanswer_at=1)), 12, 9, put=lines.append)
check('T9a no answer: counted as no answer, not wrong', o['noanswer'] == 1 and o['wrong'] == 0)
for kind in ('vsum', 'vmax', 'vmin', 'vcount'):
    ls = []; o = X.t9b(rig(Card()), kind, 16, 100, 5, put=ls.append)
    check('T9b %s: 16 chunks of 100 words, merged answer equals the Python answer over all 1,600 words' % kind, o['status'] == 'ok' and o['got'] == o['want'] and o['jobs'] == 17 and o['correct'] == 17)
ls = []; o = X.t9b(rig(Card()), 'vsum', 120, 100, 5, put=ls.append)
check('T9b vsum: 120 chunks of 100 words (12,000 words), merged answer equals the Python answer', o['status'] == 'ok' and o['got'] == o['want'] and o['jobs'] == 121)
ls = []; o = X.t9b(rig(Card(wrong_partial=(1, 3))), 'vsum', 16, 100, 5, put=ls.append)
check('T9b a partial answer 1 too big (vsum): the merged answer differs from the Python answer over all the words: reported WRONG', o['status'] == 'wrong' and o['got'] != o['want'] and any('WRONG' in l for l in ls))
ls = []; o = X.t9b(rig(Card(noanswer_at=2)), 'vsum', 16, 100, 5, put=ls.append)
check('T9b no answer in the merge run: counted as no answer', o['status'] == 'noanswer')
ls = []; o = X.t9b(rig(Card(bad_job=(1, 2))), 'vsum', 16, 100, 5, put=ls.append)
check('T9b a wrong chunk job (rc 1): reported wrong at the chunk run, merge not tried', o['status'] == 'wrong' and any('chunk run' in l for l in ls))
a, _ = X.build_pipelines(random.Random(9), 12); b, _ = X.build_pipelines(random.Random(9), 12)
check('T9 the same seed gives the same lines; every stage 2 and 3 line names its source with from=', a == b and sum(1 for l in a if ' from=' in l) >= 24)
for args, rc_want, want in ((['--dry'], 0, 'dry run'), (['--pipes', '0'], 2, 'refused'), (['--chunks', '200'], 2, 'refused'), (['--chunk-words', '101'], 2, 'refused')):
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf): rc = X.main(args)
    check('main %s: exit %d, says %r' % (' '.join(args), rc_want, want), rc == rc_want and want in buf.getvalue())
for name, card, rc_want, want in (('clean', Card(), 0, 'every pipeline answer correct and every merged answer equals'), ('a wrong chunk answer', Card(wrong_partial=(5, 0)), 1, 'FAULT FOUND'), ('no answer', Card(noanswer_at=1), 3, 'no wrong answer, but')):
    X.T.Rig = lambda build='x', say=quiet, blocks=8, c=card: rig(c); buf = io.StringIO()
    with contextlib.redirect_stdout(buf): rc = X.main(['--pipes', '3', '--chunks', '4', '--build', 'ht4s8u32n2i1024', '--blocks', '4'])
    X.T.Rig = REAL_RIG
    check('main with a stand-in card, %s: exit %d and one RESULT line saying %r' % (name, rc_want, want), rc == rc_want and want in buf.getvalue() and buf.getvalue().count('RESULT:') == 1)
print('FAILED %d' % bad if bad else 'ALL PASSED'); sys.exit(1 if bad else 0)
