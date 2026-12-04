#!/usr/bin/env python3
"""test_scale_t10_v1.py (ledger #1792): scale_t10_v1.py against the real shell (score_shell_v38) with a stand-in card behind `_call_scblocks`; the plan mode goes to the real host planner."""
import sys, os, io, json, tempfile, contextlib
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import score_shell_v38 as S, scale_t1_t2_v4 as T, scale_t10_v1 as X, scale_t9_v1 as N9, scale_t5_t6_v3 as M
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

lines = []
c = Card(); o = X.t10a(rig(c), 8, 12, 10, put=lines.append)
check('T10a clean: 8 chains of 12 stages (96 jobs) in 12 waves, every job correct', o['status'] == 'ok' and o['jobs'] == 96 and o['correct'] == 96 and o['waves'] == 12)
check('T10a prints how the stage programs add up against the code store', any('code words against a code store of 1024' in l for l in lines))
o = X.t10a(rig(Card(bad_job=(3, 0))), 8, 12, 10, put=lines.append)
check('T10a a wrong job in wave 3: reported wrong (the shell stops there), not no answer', o['status'] == 'wrong')
o = X.t10a(rig(Card(noanswer_at=4)), 8, 12, 10, put=lines.append)
check('T10a a wave with no answer: reported no answer, not wrong', o['status'] == 'noanswer')
for kind in ('vsum', 'vmax', 'vmin', 'vcount'):
    ls = []; o = X.t10b(rig(Card()), kind, 130, 100, 20, 11, put=ls.append)
    check('T10b %s: 130 chunks of 100 words, merged in 3 levels (130 -> 7 -> 1) equals the Python answer over all 13,000 words' % kind, o['status'] == 'ok' and o['got'] == o['want'] and o['levels'] == 3 and o['jobs'] == 130 + 7 + 1)
ls = []; o = X.t10b(rig(Card()), 'vcount', 130, 100, 100, 11, put=ls.append)
check('T10b vcount counts words above 2**31: about half, not all (a wrong comparison would show)', o['status'] == 'ok' and 0.4 * 13000 < o['got'] < 0.6 * 13000)
ls = []; o = X.t10b(rig(Card(wrong_partial=(2, 0))), 'vsum', 130, 100, 20, 11, put=ls.append)
check('T10b a merge-level answer 1 too big: the shell flags the job (DIFFERENT), reported wrong at the merge level, no final answer taken', o['status'] == 'wrong' and o['got'] is None)
ls = []; o = X.t10b(rig(Card(noanswer_at=2)), 'vsum', 130, 100, 20, 11, put=ls.append)
check('T10b no answer in a merge level: no answer', o['status'] == 'noanswer')
ls = []; o = X.t10b(rig(Card(bad_job=(1, 5))), 'vsum', 130, 100, 20, 11, put=ls.append)
check('T10b a wrong chunk job: reported wrong in the chunk run, merge not tried', o['status'] == 'wrong' and any('chunk run' in l for l in ls))
a = X.chain_lines(random.Random(10), 8, 12); b = X.chain_lines(random.Random(10), 8, 12)
check('T10 the same seed gives the same lines; every stage after the first names its source with from=', a == b and sum(1 for l in a if ' from=' in l) == 8 * 11)
for args, rc_want, want in ((['--dry'], 0, 'dry run'), (['--depth', '1'], 2, 'refused'), (['--chunks', '2000'], 2, 'refused'), (['--fan', '200'], 2, 'refused'), (['--parts', 'c'], 2, 'refused')):
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf): rc = X.main(args)
    check('main %s: exit %d, says %r' % (' '.join(args), rc_want, want), rc == rc_want and want in buf.getvalue())
for name, card, rc_want, want in (('clean', Card(), 0, 'every answer correct'), ('a wrong merge answer', Card(wrong_partial=(5, 0)), 1, 'FAULT FOUND'), ('no answer', Card(noanswer_at=1), 3, 'no wrong answer, but')):
    X.T.Rig = lambda build='x', say=quiet, blocks=8, c=card: rig(c); buf = io.StringIO()
    with contextlib.redirect_stdout(buf): rc = X.main(['--chains', '2', '--depth', '3', '--chunks', '6', '--chunk-words', '10', '--fan', '3', '--build', 'ht4s8u32n2i1024', '--blocks', '4'])
    X.T.Rig = REAL_RIG
    check('main with a stand-in card, %s: exit %d and one RESULT line saying %r' % (name, rc_want, want), rc == rc_want and want in buf.getvalue() and buf.getvalue().count('RESULT:') == 1)
print('FAILED %d' % bad if bad else 'ALL PASSED'); sys.exit(1 if bad else 0)
