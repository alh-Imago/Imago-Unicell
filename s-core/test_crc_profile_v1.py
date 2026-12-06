"""test_crc_profile_v1.py (ledger #1848): the profile hook starts at round_start, stops at load_start, keeps one profile per round, and the report ranks a function that is slower in round 1 first in 'ROUND 1 MINUS ROUND 2'.  No card."""
import os, sys, time
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import crc_profile_v1 as P
bad = 0
def check(name, cond):
    global bad; print('%-110s %s' % (name, 'ok' if cond else 'FAIL')); bad += (not cond)
def first_time_only(state={'done': False}):
    if not state['done']: state['done'] = True; time.sleep(0.12)
def common(): time.sleep(0.01); first_time_only()
def never_in_phase(): time.sleep(0.05)
pr = P.ProfProbe(serial_class=object, scanner_class=object, blocks_module=object)
for rnd in range(3):
    pr.mark('round_start'); common(); common(); pr.mark('load_start'); never_in_phase(); pr.mark('round_end')
check('three rounds give three profiles', len(pr.profiles) == 3)
check('the marks are still recorded as before (round_start, load_start, round_end x3)', [m[0] for m in pr.marks] == ['round_start', 'load_start', 'round_end'] * 3)
t = [P.table(p) for p in pr.profiles]
names = lambda tab: {k[2] for k in tab}
check('work between round_start and load_start is in the profile, work after load_start is not', 'common' in names(t[0]) and 'never_in_phase' not in names(t[0]))
lines = []; P.profile_report(pr.profiles, lines.append, top=6)
check('the report has round 1, round 2 and the difference table', sum('PROFILE of the add+checks phase, round' in l for l in lines) == 2 and any('ROUND 1 MINUS ROUND 2' in l for l in lines))
i = next(k for k, l in enumerate(lines) if 'ROUND 1 MINUS ROUND 2' in l)
big = [l for l in lines[i + 2:i + 6] if float(l.split()[0]) > 0.09]
check('the function that is slow only the first time is among the rows with the largest extra time (the sleep inside it and its callers tie with it)', any('first_time_only' in l for l in big) and any('time.sleep' in l for l in big))
check('an unprofiled run says so', (lambda o: (P.profile_report([], o.append), o)[1])([])[0].startswith('PROFILE: no round'))
pr.mark('round_start'); pr.uninstall()
check('uninstall while a round is open stops the profiler without error', pr._cur is None)
# main wiring: a runner factory stand-in returns an object with a probe that has profiles
import types
made = []
class FakeRunner:
    rounds = []; failed = []
    def __init__(self): self.probe = pr
orig = P.C3.main
P.C3.main = lambda argv, runner_factory=None, out=print: (runner_factory(types.SimpleNamespace(build='b', blocks=1, lw=0)), 0)[1]
buf = []
try: rc = P.main(['f.html', '--top', '3'], runner_factory=lambda a: FakeRunner(), out=buf.append)
finally: P.C3.main = orig
check('main with --top 3 prints the profile after the report and returns the exit code', rc == 0 and any('ROUND 1 MINUS ROUND 2' in l for l in buf) and sum(1 for l in buf if l.startswith('  ') and ' common' in l) >= 1)
print('\n%s' % ('ALL OK' if not bad else '%d FAILED' % bad)); sys.exit(1 if bad else 0)
