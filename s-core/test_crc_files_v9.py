"""test_crc_files_v9.py (ledger #1846): the NO ANSWER error keeps the whole tail (1,500 characters) of the failed run; runs that work are untouched.  Stand-in rig, no card."""
import os, sys, types
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import crc_files_v9 as V, crc_files_v3 as C3
bad = 0
def check(name, cond):
    global bad; print('%-110s %s' % (name, 'ok' if cond else 'FAIL')); bad += (not cond)

LONG = 'THE FIRST WORDS board did not answer; ' + 'x' * 700 + ' ' + 'y' * 100 + ' the JTAG link answered with a wrong marker (0xf): is the Kintex S-Core bitstream loaded, and is its scan window 128 bytes? what to check: seat the header board'
class Rig:
    def __init__(self, text): self.text = text; self.sh = types.SimpleNamespace(set={'out': '/nonexistent'})
    def do(self, cmd):
        if cmd == 'run': return self.text, '', 0
        return '', '', 0
def runner(text):
    r = V.TimedRunner9.__new__(V.TimedRunner9); r.rig = Rig(text); r.failed = []; r.rounds = []; r.probe = types.SimpleNamespace(running='load'); r.say = lambda *a: None
    orig = r.rig.do; r.last_run_text = None
    def do(cmd, *x, **k):
        v = orig(cmd, *x, **k)
        if cmd == 'run': r.last_run_text = v[0]
        return v
    r.rig.do = do
    # the part of the chain below v9 is v3's CardRunner.run: call it straight
    V.V8.TimedRunner8.run = lambda self, chunks: C3.CardRunner.run(self, chunks)
    return r
r = runner(LONG)
try: r.run([[1, 2]]); e = None
except C3.RunnerError as x: e = str(x)
check('the error text starts with NOANSWER and contains the first words that v3 would have cut off', e and e.startswith('NOANSWER: ') and 'THE FIRST WORDS' in e)
check('and ends with the full last sentence', e and e.endswith('seat the header board'))
check('at most 1,500 characters of the run text are kept', e and len(e) <= len('NOANSWER: ') + V.KEEP)
v3 = None
try: C3.CardRunner.run(runner(LONG), [[1, 2]])
except C3.RunnerError as x: v3 = str(x)
check('v3 alone would have cut it at 400 characters and lost THE FIRST WORDS (the defect this fixes)', v3 and 'THE FIRST WORDS' not in v3 and len(v3) <= 420)
r = runner(LONG); r.failed.append((1, 'load', 1.5, 2149, 'RunnerError: NOANSWER: old short text'))
try: r.run([[1, 2]])
except C3.RunnerError: pass
check('the failure record of the round carries the same full text', r.failed[-1][-1].startswith('RunnerError: NOANSWER: ') and 'THE FIRST WORDS' in r.failed[-1][-1] and r.failed[-1][:4] == (1, 'load', 1.5, 2149))
r = runner('')
try: r.run([[1, 2]])
except C3.RunnerError as x: e2 = str(x)
check('an empty run output keeps v3\'s own message', e2.startswith('NOANSWER: '))
check('default shell of main is score_shell_v45', 'score_shell_v45' in open(os.path.join(HERE, 'crc_files_v9.py')).read())
print('\n%s' % ('ALL OK' if not bad else '%d FAILED' % bad)); sys.exit(1 if bad else 0)
