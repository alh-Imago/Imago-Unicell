#!/usr/bin/env python3
"""test_scale_t5_t6_v6.py (ledger #1781): scale_t5_t6_v6.py against the real shell (score_shell_v37) with a stand-in card behind `_call_scblocks`; the plan mode goes to the real host planner."""
import sys, os, io, json, tempfile, contextlib
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import score_shell_v37 as S, scale_t1_t2_v4 as T, scale_t5_t6_v6 as X
S.LINK_WAIT = 0
bad = 0
def check(name, ok):
    global bad
    print('%-130s %s' % (name[:130], 'ok' if ok else 'FAIL')); bad += 0 if ok else 1
def quiet(*a, **k): pass
SAME = X.SAME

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

# T5
lines = []; c = Card(); o = X.t5(rig(c), 5, put=lines.append)
check('T5 clean: 7 sizes x 4 kinds all correct with the right answer lengths, no wrong, no no-answer', o['wrong'] == 0 and o['noanswer'] == 0 and all(st == 'ok' for _, st, _ in o['a']) and [n for n, _, _ in o['a']] == X.SIZES)
check('T5 clean: 125 words refused by the planner ("cannot fit"), job without room refused with only job 0 wrong, and both good runs after correct', o['b'] is True and o['c'] is True and o['follow'] == [True, True])
check('T5 clean: the printed lines say what happened at 124 words and at the refusals', any('124 words x 4 kinds: 4 of 4 correct' in l for l in lines) and any('refused by the planner' in l for l in lines) and any('refused as expected: only job 0' in l for l in lines))
o = X.t5(rig(Card(short=(64, 'vprefix'))), 5, put=quiet)
check('T5 one answer one word short (vprefix at 64 words): counted wrong although the card says 4 of 4 correct', o['wrong'] == 1)
o = X.t5(rig(Card(neighbor=True)), 5, put=quiet)
check('T5 a refused job that also spoils job 2: (c) is NOT as expected', o['c'] is False)
o = X.t5(rig(Card(norefuse=True)), 5, put=quiet)
check('T5 a card that does not refuse the job without room: (c) is NOT as expected', o['c'] is False)
o = X.t5(rig(Card(limit=300)), 5, put=quiet)
check('T5 a planner that accepts 125 words: (b) is NOT as expected', o['b'] is False)
o = X.t5(rig(Card(noanswer_at=3)), 5, put=quiet)
check('T5 a run with no answer (board not found): counted as no answer (1), not wrong', o['noanswer'] == 1 and o['wrong'] == 0)
# T6
lines = []; o = X.t6(rig(Card()), 3, 40, 6, put=lines.append)
check('T6 clean: 3 rounds of 40 random jobs, all 120 correct, 0 wrong', o['wrong'] == 0 and o['jobs'] == 120 and o['correct'] == 120)
check('T6 prints the packing of each round from the real planner (block lines with jobs, batches, shared words)', sum(1 for l in lines if l.startswith('   packing: block 0:')) == 3 and any('shared words' in l and 'batches' in l for l in lines))
o = X.t6(rig(Card(wrong_at=2)), 3, 40, 6, put=quiet)
check('T6 a wrong job in round 2: that round counted wrong (1) and the others not', o['wrong'] == 1 and o['correct'] == 119)
o = X.t6(rig(Card(noanswer_at=1)), 2, 20, 6, put=quiet)
check('T6 a round with no answer: counted as no answer, the next round still runs', o['noanswer'] == 1 and len(o['rows']) == 2)
check('T6 the same seed gives the same job lines, another seed other ones', X.mix_lines(__import__('random').Random(6001), 10) == X.mix_lines(__import__('random').Random(6001), 10) and X.mix_lines(__import__('random').Random(6001), 10) != X.mix_lines(__import__('random').Random(6002), 10))
# main
_R = X.T.Rig
for args, rc_want, want in ((['t5', '--dry'], 0, 'dry run'), (['t6', '--dry', '--rounds', '2'], 0, '2 rounds of 40'), (['t6', '--rounds', '0'], 2, 'refused')):
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf): rc = X.main(args)
    check('main %s: exit %d, says %r' % (' '.join(args), rc_want, want), rc == rc_want and want in buf.getvalue())
for name, card, a, rc_want, want in (('clean', Card(), ['t5'], 0, 'long answers correct at every size'), ('a wrong answer', Card(short=(100, 'vgain')), ['t5'], 1, 'FAULT FOUND'), ('no answer', Card(noanswer_at=2), ['t5'], 3, 'no wrong answer, but 1 run'),
                                     ('clean', Card(), ['t6', '--rounds', '2', '--jobs', '20'], 0, 'every answer correct in 2 rounds')):
    X.T.Rig = lambda shell_module=None, build='x', say=quiet, c=card, blocks=4: rig(c); buf = io.StringIO()
    with contextlib.redirect_stdout(buf): rc = X.main(a)
    check('main %s with a stand-in card, %s: exit %d and one RESULT line saying %r' % (a[0], name, rc_want, want), rc == rc_want and want in buf.getvalue() and buf.getvalue().count('RESULT:') == 1)
X.T.Rig = _R
# ---- ledger #1804: the window comes from the build (v3 had 256 written in)
for dsh in (256, 1024, 4096):
    sizes, mx = X.set_window(dsh)
    check('set_window(%d): largest %d words, every size fits (8 + 2n <= %d), the largest fills the window, one word more does not' % (dsh, mx, dsh),
          mx == (dsh - 8) // 2 and all(8 + 2 * n <= dsh for n in sizes) and 8 + 2 * mx >= dsh - 1 and 8 + 2 * (mx + 1) > dsh and max(sizes) == mx and sizes == sorted(set(sizes)))
sizes, mx = X.set_window(256)
check('set_window(256) gives the sizes and the largest job of v3 (1 2 31 64 100 123 124, 124)', sizes == [1, 2, 31, 64, 100, 123, 124] and mx == 124)
X.set_window(4096)
buf = io.StringIO()
with contextlib.redirect_stdout(buf): rc = X.main(['t5', '--build', 'ht8s8u32n2i1024d4096', '--blocks', '8', '--dry'])
check('dry run of ht8s8u32n2i1024d4096 takes the window from the name: 2044 words largest, 2045 must be refused', rc == 0 and '2044 words' in buf.getvalue() and '2045 words (must be refused)' in buf.getvalue())
# ---- ledger #1806: the packing line names the size the plan names
plan = 'block 0: 2 jobs (0 1), far RAM 0x2000 to 0x2090, entry 0x2000\n    batch 0:  2 jobs (vsum), code 56/1024 words, shared 90/256 words\nblock 1: 1 jobs (2), far RAM 0x2090 to 0x2120, entry 0x2090\n    batch 0:  1 jobs (vsum), code 56/1024 words, shared 40/256 words\n'
X.PLANNED_DSH.clear(); pk = X.packing(plan)
check('packing() reads the shared RAM size from the plan text (256 here, whatever the setting says)', pk == [(0, 2, [90]), (1, 1, [40])] and X.PLANNED_DSH == {256})
# ---- ledger #1806: the rig is started with the current shell (v37 planned with 256 words)
seen = []
def spy(shell_module=None, build='x', say=quiet, c=card, blocks=4):
    seen.append(getattr(shell_module, '__name__', shell_module)); return rig(c)
X.T.Rig = spy; buf = io.StringIO()
with contextlib.redirect_stdout(buf): X.main(['t6', '--rounds', '1', '--jobs', '3'])
check('main starts the rig with score_shell_v39 by default (not the rig\'s own default, score_shell_v37)', seen == ['score_shell_v39'])
X.T.Rig = _R
print('FAILED %d' % bad if bad else 'ALL PASSED'); sys.exit(1 if bad else 0)
