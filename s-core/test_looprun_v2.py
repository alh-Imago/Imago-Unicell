#!/usr/bin/env python3
"""test_looprun_v2.py (ledger #1757): the loop runner in Python only (no card, no tools)."""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import looprun_v2 as L
bad = 0
def check(n, ok):
    global bad; print('%-120s %s' % (n, 'ok' if ok else 'FAIL')); bad += (not ok)
def run(kind, data, arg, **kw): return L.run_loop(L.Loop(kind, data, arg=arg, **kw), L.reference_step(kind, arg))
r = run('vgain', [1000, 77, 5, 1], 128, stop=('same',), max_rounds=50)
check('scope 8.3 example 1: settles at round 11 with [0, 0, 0, 0]; round 10 was the first all-zero round', r['rounds'] == 11 and r['last'] == [0] * 4 and r['answers'][9] == [0] * 4 and r['answers'][8] == [1, 0, 0, 0] and r['settled'])
check('example 1 rounds 1 to 3 as written in the scope', r['answers'][:3] == [[500, 38, 2, 0], [250, 19, 1, 0], [125, 9, 0, 0]])
r = run('vgain', [4096, 1000, 256], 192, stop=('rounds', 4), max_rounds=10)
check('example 2: 4 rounds, the four answers of the scope', r['answers'] == [[3072, 750, 192], [2304, 562, 144], [1728, 421, 108], [1296, 315, 81]] and r['settled'])
r = run('vmax', [17, 4, 99, 42, 8], 0, stop=('rounds', 1), max_rounds=1)
check('example 3: one pass, [99]', r['rounds'] == 1 and r['last'] == [99])
r = run('vgain', [1000, 77, 5, 1], 128, stop=('same',), max_rounds=5)
check('not settled within the maximum: ends at 5 rounds and says it did not settle', r['rounds'] == 5 and not r['settled'] and 'maximum of 5' in r['stopped'])
r = run('vgain', [1000, 77, 5, 1], 128, stop=('same',), max_rounds=50, keep='last')
check('keep=last keeps only the last answer, and the loop still ran 11 rounds', r['answers'] == [[0, 0, 0, 0]] and r['rounds'] == 11)
r = run('vgain', [0, 0], 128, stop=('same',), max_rounds=9)
check('data that is already settled stops at round 2 (the first round has nothing to equal)', r['rounds'] == 2 and r['settled'])
seen = []
L.run_loop(L.Loop('vgain', [8, 4], arg=128, stop=('rounds', 3), max_rounds=3), L.reference_step('vgain', 128), on_round=lambda k, i, a: seen.append((k, i, a)))
check('on_round gets the round number, the data and the answer, and the answer is the next data', seen == [(1, [8, 4], [4, 2]), (2, [4, 2], [2, 1]), (3, [2, 1], [1, 0])])
def bad_args(**kw):
    try: L.run_loop(L.Loop(**kw), lambda x: x); return None
    except L.LoopError as e: return str(e)
check('no maximum is refused', 'maximum number of rounds is required' in (bad_args(kind='vgain', data=[1], stop=('same',)) or ''))
check('more than 1000 rounds is refused', 'from 1 to 1000' in (bad_args(kind='vgain', data=[1], stop=('same',), max_rounds=1001) or ''))
check('an empty data list is refused', 'no data' in (bad_args(kind='vgain', data=[], stop=('same',), max_rounds=3) or ''))
check('248 words is refused (one job holds 247)', 'more than one job holds' in (bad_args(kind='vgain', data=[1] * 248, stop=('same',), max_rounds=3) or ''))
check('a data word of 2**32 is refused', 'whole number from 0' in (bad_args(kind='vgain', data=[2 ** 32], stop=('same',), max_rounds=3) or ''))
check('a one-word kind in a loop of 2 rounds is refused before any round', 'cannot become the data' in (bad_args(kind='vsum', data=[1, 2], stop=('rounds', 2), max_rounds=3) or ''))
try: L.run_loop(L.Loop('vgain', [1, 2, 3], stop=('rounds', 2), max_rounds=3), lambda x: x[:-1]); e = ''
except L.LoopError as ex: e = str(ex)
check('the step returned 2 words for 3: refused with both counts in the sentence', 'round 1' in e and '2 words' in e and '3' in e)
try: L.reference_step('crc32'); e = ''
except L.LoopError as ex: e = str(ex)
check('reference_step for an unknown kind names the known kinds', 'known:' in e and 'vgain' in e)
check('one round says "1 round" and not "1 rounds"', run('vmax', [1, 2], 0, stop=('rounds', 1), max_rounds=3)['stopped'] == 'the 1 round asked for is done' and 'the maximum of 1 round was' in run('vgain', [1000], 128, stop=('same',), max_rounds=1)['stopped'])
print('FAILED %d' % bad if bad else 'ALL PASSED'); sys.exit(1 if bad else 0)
