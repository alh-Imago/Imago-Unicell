#!/usr/bin/env python3
"""test_scale_t1_t2_v4.py (ledger #1781): scale_t1_t2_v4.py against the real shell (score_shell_v37) with a stand-in card behind `_call_scblocks` and `load`."""
import sys, os, io, json, tempfile, contextlib
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import score_shell_v37 as S, scale_t1_t2_v4 as T
S.LINK_WAIT = 0
bad = 0
def check(name, ok):
    global bad
    print('%-128s %s' % (name[:128], 'ok' if ok else 'FAIL')); bad += 0 if ok else 1
def quiet(*a, **k): pass

class Card:
    """the job file it is given decides the answers; faults by run number (1 = first run of the test)"""
    def __init__(self, leak_from=None, differ_run=None, drift_run=None, noanswer_run=None, base=5000, rise=0):
        self.base, self.rise = base, rise; self.n = 0; self.sets = []; self.leak_from, self.differ_run, self.drift_run, self.noanswer_run = leak_from, differ_run, drift_run, noanswer_run
    def __call__(self, args):
        self.n += 1; n = self.n
        d = json.load(open(args[1] if not args[1].startswith('--') else args[args.index('--jobs') + 1])) if False else None
        # the job file is the argument that ends in .json and is not the --out file
        path = [a for a in args if isinstance(a, str) and a.endswith('.json') and a != args[args.index('--out') + 1]][0]
        jobs = json.load(open(path))['jobs']; first = jobs[0]['inputs']; self.sets.append(first['seq'][0] if isinstance(first, dict) else first[0])
        if n == self.noanswer_run: return 1, 'board not found\n'
        res = []
        for i, j in enumerate(jobs):
            inp = j['inputs']; v = (sum(range(inp['seq'][0], inp['seq'][0] + inp['seq'][1] * inp['seq'][2], inp['seq'][2])) if isinstance(inp, dict) else sum(inp)) & 0xFFFFFFFF
            if n == self.differ_run and i == 2: v ^= 1
            res.append({'job': i, 'kind': j['kind'], 'result': [v]})
        json.dump(res, open(args[args.index('--out') + 1], 'w'))
        ok = 8 - (1 if (self.leak_from and n >= self.leak_from) else 0); clk = self.base + (7 if n == self.drift_run else 0) + self.rise * n
        return (0 if ok == 8 else 1), 'all 4 blocks finished in 0.1 s\n  block 0: 2 jobs, 10 steps, %d clocks = 1.0 ms\n  block 1: 2 jobs, 10 steps, %d clocks = 1.0 ms\n%d of 8 jobs correct\n' % (clk - 100, clk, ok)

REAL_RIG = T.Rig
def rig(card, loadfail=()):
    r = REAL_RIG(say=quiet); r.sh.set['linkcheck'] = False; r.sh._call_scblocks = card; r.sh.set['out'] = os.path.join(tempfile.mkdtemp(), 'r.json')
    r.sh.card_build = None; r.sh._learned = False
    r.loads = []; r.at_load = []; r.fake_links = []
    inner = r.sh._call_scblocks
    class FL:
        def __init__(s): s.closed = False
        def close(s): s.closed = True
    def with_link(args):
        l = FL(); r.fake_links.append(l); r.scanners.append(l); return inner(args)
    r.sh._call_scblocks = with_link
    def fakeload(a):
        r.loads.append(a); r.at_load.append(len(r.scanners)); k = len(r.loads)
        if k in loadfail: r.sh.err('usb bulk write failed'); return
        r.sh.say('loaded %s' % a[0]); r.sh.say('first-read test healthy; the board reports 8 slices per block and 1024 code words, as the build says'); r.sh.say('label written on the card (far RAM 0x0100): %s' % a[0]); r.sh.card_build = a[0]
    r.sh.cmds['load'] = (fakeload, 'load BUILD', '')
    return r
def go(test, runs, card, pause=0.0, loadfail=()):
    sl = []; r = rig(card, loadfail); st = T.execute(test, r, runs, pause, say=quiet, sleep=lambda x: sl.append(x)); return st, r, sl

# T1 clean
c = Card(); st, r, sl = go('t1', 10, c)
check('T1 clean: 10 runs, all ok, 0 wrong, 0 no answer, 0 different, no drift', st['ok'] == 10 and st['wrong'] == st['noanswer'] == st['different'] == 0 and not st['drift'] and st['clock_values'] == {'A': [5000], 'B': [5000]})
check('T1 clean: the data alternates between set A (first input 3) and set B (first input 1000) run by run', c.sets == [3, 1000] * 5)
check('T1 clean: no pause between runs (pause 0)', sl == [])
st, r, sl = go('t1', 4, Card(), pause=2.5)
check('T1 with --pause 2.5: it waits 2.5 s between runs (3 times for 4 runs), not after the last', sl == [2.5, 2.5, 2.5])
# faults
st, r, sl = go('t1', 10, Card(leak_from=4))
check('T1 leak (7 of 8 correct from run 4): 7 wrong runs counted, the others ok', st['wrong'] == 7 and st['ok'] == 3)
st, r, sl = go('t1', 10, Card(differ_run=7))
check('T1 one answer differs from the first run on the same data though the card says 8 of 8: counted as different (1)', st['different'] == 1 and st['wrong'] == 0)
st, r, sl = go('t1', 10, Card(drift_run=6))
check('T1 one run with other clocks (5007 against 5000): drift reported, with the values listed for that set', st['drift'] and 5007 in sum(st['clock_values'].values(), []))
st, r, sl = go('t1', 10, Card(noanswer_run=3))
check('T1 a run with no answer (board not found): counted as NO ANSWER, not wrong, and the test goes on to run 10', st['noanswer'] == 1 and st['ok'] == 9 and st['wrong'] == 0 and len(st['rows']) == 10)
# T2
st, r, sl = go('t2', 5, Card(), pause=3.0)
check('T2 clean: 5 cycles, 5 loads (each `load ht4s8u32n2i1024`), all ok, same answers and clocks every cycle, pause 3 s between cycles', st['ok'] == 5 and len(r.loads) == 5 and r.loads[0] == ['ht4s8u32n2i1024'] and st['load_bad'] == 0 and not st['drift'] and sl == [3.0] * 4)
st, r, sl = go('t2', 5, Card(), loadfail={2})
check('T2 one load fails once (usb bulk write failed): it is tried again after 5 s, the cycle is clean, counted as a retry (1), 6 loads in all, no load_bad', st['load_bad'] == 0 and st['load_retries'] == 1 and st['ok'] == 5 and len(r.loads) == 6 and 5.0 in sl)
st, r, sl = go('t2', 5, Card(), loadfail={2, 3})
check('T2 a load that fails twice in a row: that cycle is NOT CLEAN (load_bad 1), no run on it, the other 4 cycles ok', st['load_bad'] == 1 and st['ok'] == 4 and len(st['rows']) == 4)
st, r, sl = go('t2', 4, Card())
check('T2 the links the runs left open are closed BEFORE every load: none open at any of the 4 loads, and every stand-in link closed at the end except the last run\'s', r.at_load == [0, 0, 0, 0] and all(l.closed for l in r.fake_links[:-1]) and len(r.fake_links) == 4)
st, r, sl = go('t1', 5, Card())
check('T1 does not close the links between runs (no load): the five stand-in links stay open', r.at_load == [] and not any(l.closed for l in r.fake_links))
# clocks: jitter is not drift, a trend is
st, r, sl = go('t1', 12, Card(base=393540, drift_run=5))
s = st['clock_stats']['A']
check('clocks: a 7-clock jitter in 393,540 (0.0018 %) is reported as spread but is NOT drift', not st['drift'] and s['hi'] - s['lo'] == 7 and s['spread_pct'] < 0.05)
st, r, sl = go('t1', 12, Card(base=393540, rise=40))
check('clocks: a steady rise of 40 clocks a run (a trend of about 0.2 % over the run) IS reported as drift', st['drift'] and st['clock_stats']['A']['trend_pct'] > 0.05)
import scale_t1_t2_v4 as _m
check('clock_stats: Alan\'s first card run (A 393536 to 393542, B 509888 to 509894 in the order seen) gives spreads of 0.0015 % and 0.0012 % and no trend above 0.05 %',
      all(s['spread_pct'] < 0.002 and abs(s['trend_pct']) < 0.002 for s in _m.clock_stats([(1, 'A', 393541), (3, 'A', 393537), (5, 'A', 393536), (7, 'A', 393539), (9, 'A', 393538), (11, 'A', 393541), (13, 'A', 393541), (15, 'A', 393536), (17, 'A', 393540), (19, 'A', 393542), (21, 'A', 393536), (23, 'A', 393540),
                                                                                  (2, 'B', 509890), (4, 'B', 509894), (6, 'B', 509892), (8, 'B', 509889), (10, 'B', 509892), (12, 'B', 509891), (14, 'B', 509889), (16, 'B', 509890), (18, 'B', 509890), (20, 'B', 509893), (22, 'B', 509890), (24, 'B', 509890)]).values()))
# main
import scale_t1_t2_v4 as M
_R = M.Rig
for args, want_rc, want in ((['t1', '--runs', '0'], 2, 'refused'), (['t1', '--dry'], 0, 'dry run, nothing sent'), (['t2', '--dry', '--runs', '3'], 0, '3 cycles')):
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf): rc = M.main(args)
    check('main %s: exit %d, says %r' % (' '.join(args), want_rc, want), rc == want_rc and want in buf.getvalue() and (want_rc == 2 or 'JTAG clock: 6000 kHz' in buf.getvalue()))
for name, card, want_rc, want in (('clean', Card(), 0, 'every answer correct, identical on repeat, clocks steady'), ('a wrong answer', Card(leak_from=3), 1, 'FAULT FOUND'), ('no answer', Card(noanswer_run=2), 3, 'no wrong answer, but 1 run')):
    M.Rig = lambda build='x', say=quiet, c=card, blocks=4: rig(c); buf = io.StringIO()
    with contextlib.redirect_stdout(buf): rc = M.main(['t1', '--runs', '6'])
    check('main t1 with a stand-in card, %s: exit %d and RESULT says %r (one RESULT line)' % (name, want_rc, want), rc == want_rc and want in buf.getvalue() and buf.getvalue().count('RESULT:') == 1)
M.Rig = _R
print('FAILED %d' % bad if bad else 'ALL PASSED'); sys.exit(1 if bad else 0)
