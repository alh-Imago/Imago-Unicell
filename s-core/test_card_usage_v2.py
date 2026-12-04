#!/usr/bin/env python3
"""test_card_usage_v2.py (ledger #1813; v1 test plus the launch_err line): the usage read-out on a FAKE card (per-block status and busy counters).  It proves the program logic and the output lines, not the card."""
import os, sys, io, contextlib
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import card_usage_v2 as U
bad = 0
def check(name, cond):
    global bad
    print('%-110s %s' % (name, 'ok' if cond else 'FAIL')); bad += (not cond)
class Fake:
    def __init__(self, tables): self.t, self.sel = tables, 0
    def select(self, k): self.sel = k
    def status(self): return dict(waiting_critical=0, waiting_bulk=1, allocated=0, running=0, hold=False, slices=[])
    def usage(self): return dict(cyc=5000, busy=self.t[self.sel])
    def counters(self): return dict(launch_err=[0, 3][self.sel])
U.time.sleep = lambda s: None
def run(args, link):
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf): rc = U.main(args, link=link)
    return rc, buf.getvalue()
f = Fake([[300] * 16 + [0] * 8, [20] * 8 + [0] * 16])
rc, out = run(['2'], f)
check('rc 0', rc == 0)
check('block 0: 24 slices, 16 busy 300 clocks then 8 at 0', 'USAGE block=0 slices=24 cycles=5000 allocated=0 running=0 waiting=1 busy=' + ','.join(['300'] * 16 + ['0'] * 8) in out)
check('block 1 is read after selecting it', 'USAGE block=1 slices=24' in out and 'busy=' + ','.join(['20'] * 8 + ['0'] * 16) in out)
check('LAUNCHERR line per block (0 and 3)', 'LAUNCHERR block=0 launch_err=0' in out and 'LAUNCHERR block=1 launch_err=3' in out)
class NoC(Fake):
    def counters(self): raise RuntimeError('no C')
rc, o2 = run(['1'], NoC([[1] * 24])); check('a link without counters prints no LAUNCHERR line and still works', rc == 0 and 'LAUNCHERR' not in o2 and 'USAGE block=0' in o2)
check('closing line', out.strip().endswith('USAGES blocks=2'))
rc, out = run(['x'], f); check('a bad argument prints the help and returns 2', rc == 2 and 'Usage' in out)
rows = U.read(f, 1); check('read() returns the dicts', rows[0]['slices'] == 24 and rows[0]['busy'][0] == 300)
print('FAILED %d' % bad if bad else 'ALL PASSED'); sys.exit(1 if bad else 0)
