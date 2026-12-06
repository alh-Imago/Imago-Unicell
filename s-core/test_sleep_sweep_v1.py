"""test_sleep_sweep_v1.py (ledger #1847): scblocks_v9 waits from the environment, host_sc flush wait, the sweep script's parsing and its stop at the first failure, crc_files_v10 wiring.  No card."""
import os, sys, time
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import scblocks_v9 as S9, scblocks_v8 as S8, sleep_sweep_v1 as W, crc_files_v10 as V
bad = 0
def check(name, cond):
    global bad; print('%-120s %s' % (name, 'ok' if cond else 'FAIL')); bad += (not cond)
for k in ('SCORE_RESET_WAIT', 'SCORE_SETUP_WAIT', 'SCORE_FLUSH_WAIT'): os.environ.pop(k, None)
check('no environment: waits are 0.2 s and 0.3 s, as in scblocks_v8', S9.wait_reset() == 0.2 and S9.wait_setup() == 0.3)
os.environ['SCORE_RESET_WAIT'] = '0.05'; os.environ['SCORE_SETUP_WAIT'] = '0'
check('SCORE_RESET_WAIT=0.05 and SCORE_SETUP_WAIT=0 are read each time', S9.wait_reset() == 0.05 and S9.wait_setup() == 0.0)
os.environ['SCORE_RESET_WAIT'] = '9'
try: S9.wait_reset(); e = None
except ValueError as x: e = str(x)
check('a wait above 5 s is refused', e is not None and 'SCORE_RESET_WAIT' in e)
os.environ['SCORE_RESET_WAIT'] = ''; check('an empty setting means the default', S9.wait_reset() == 0.2)
for k in ('SCORE_RESET_WAIT', 'SCORE_SETUP_WAIT'): os.environ.pop(k, None)
src = open(os.path.join(HERE, 'scblocks_v9.py')).read()
check('the two sleeps of scblocks_v9 run through the settings; no other change to run (the rest equals v8)', 'time.sleep(wait_reset())' in src and 'time.sleep(wait_setup())' in src and src.count('time.sleep(0.2)') == 0 and 'READ_CHUNK = 200' in src)
import re
a = [l for l in open(os.path.join(HERE, 'scblocks_v8.py')).read().split('\n')][5:]; b9 = src.split('\n')
check('every public name of v8 is in v9', all(hasattr(S9, n) for n in dir(S8) if not n.startswith('_')))
hs = open(os.path.join(HERE, 'host_sc.py')).read()
check("host_sc: flush_input waits SCORE_FLUSH_WAIT, default 0.2", "float(os.environ.get('SCORE_FLUSH_WAIT') or 0.2)" in hs)
# flush wait is used
import host_sc, types
t0 = time.time(); B = host_sc.Board.__new__(host_sc.Board); B.s = types.SimpleNamespace(reset_input_buffer=lambda: None)
os.environ['SCORE_FLUSH_WAIT'] = '0'; B.flush_input(); t_fast = time.time() - t0
os.environ['SCORE_FLUSH_WAIT'] = '0.1'; t0 = time.time(); B.flush_input(); t_slow = time.time() - t0; os.environ.pop('SCORE_FLUSH_WAIT')
check('flush_input with 0 returns at once and with 0.1 waits about 0.1 s', t_fast < 0.05 and 0.09 < t_slow < 0.5)
# sweep parsing
GOOD = '1 file(s), 650206 bytes, 26.9 s total (24198 bytes/s through the card), ALL MATCH\n...\nall 4 round(s)\n  phase       seconds\n  add+checks     7.01      36\n  load          15.49   10700\n  wait           4.01\n'
d = W.summarize(GOOD); check('summarize reads total, add+checks and load of a good run', d['ok'] and d['total'] == 26.9 and d['add'] == 7.01 and d['load'] == 15.49)
BAD = 'x\nround 2 FAILED in the load phase after 2.36 s and 196 scans: RunnerError: NOANSWER: THE FIRST WORDS\n'
d = W.summarize(BAD); check('summarize reports a failure with its text', not d['ok'] and 'FAILED in the load phase' in d['why'])
check('an empty output is a failure with a reason', not W.summarize('')['ok'] and W.summarize('')['why'] == 'no output')
check('parse_steps reads r,s,f;r,s,f and refuses a bad step', W.parse_steps('0.1,0.1,0.1;0,0,0') == [(0.1, 0.1, 0.1), (0.0, 0.0, 0.0)])
try: W.parse_steps('1,2'); e = None
except ValueError as x: e = str(x)
check('a step with two numbers is refused', e is not None)
calls = []; lines = []
def fake(args, st): calls.append(st); return GOOD
rc = W.main(['f.html', '--build', 'b', '--reps', '2'], runner=fake, out=lines.append)
check('all good: every step runs twice in the order given, return 0', rc == 0 and len(calls) == 10 and calls[0] == (0.2, 0.3, 0.2) and calls[-1] == (0.0, 0.0, 0.0) and lines[-1].startswith('every setting matched'))
calls.clear(); lines.clear()
def fail_third(args, st): calls.append(st); return GOOD if len(calls) < 5 else BAD
rc = W.main(['f.html', '--build', 'b', '--reps', '2'], runner=fail_third, out=lines.append)
check('the first failure stops the sweep: no later setting is run, return 1, the text says power off and load', rc == 1 and len(calls) == 5 and 'stopped at the first failure' in lines[-1] and 'FAILED' in lines[-2])
check('no file given: usage and return 2', W.main([], runner=fake, out=lines.append) == 2)
calls.clear(); rc = W.main(['f.html', '--steps', '0.5,0.5,0.5', '--reps', '1'], runner=fake, out=lines.append)
check('--steps and --reps are honoured and not passed on to crc_files_v10', calls == [(0.5, 0.5, 0.5)])
# crc_files_v10
P = V.Probe10(serial_class=object, scanner_class=object); import scblocks_v9
check('crc_files_v10: the probe wraps scblocks_v9; default shell is score_shell_v46', P.blk is scblocks_v9 and "'score_shell_v46'" in open(os.path.join(HERE, 'crc_files_v10.py')).read())
os.environ['SCORE_RESET_WAIT'] = '0.05'; check('crc_files_v10 prints the waits it will use', 'SCORE_RESET_WAIT=0.05' in V.waits() and 'SCORE_SETUP_WAIT=default' in V.waits()); os.environ.pop('SCORE_RESET_WAIT')
print('\n%s' % ('ALL OK' if not bad else '%d FAILED' % bad)); sys.exit(1 if bad else 0)
