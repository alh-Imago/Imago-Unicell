#!/usr/bin/env python3
"""test_card_trap_v1.py (ledger #1619): the trap scan on a FAKE card (a per-block table of tid -> (cause, address)).  It proves the program logic and the output lines,
not the card.  python3 test_card_trap_v1.py"""
import os, sys, io, contextlib
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import card_trap_v1 as T
bad = 0
def check(name, cond):
    global bad
    print('%-110s %s' % (name, 'ok' if cond else 'FAIL')); bad += (not cond)
class Fake:
    def __init__(self, nb, table): self.nb, self.table, self.sel = nb, table, 0
    def select(self, k):
        if k < self.nb: self.sel = k
    def trap(self, tid): return self.table.get((self.sel, tid), (0, 0))
def run(args, link):
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf): rc = T.main(args, link=link)
    return rc, buf.getvalue()
T.time.sleep = lambda s: None
f = Fake(8, {(0, 0): (6, 0x1234), (3, 3): (7, 0x20), (7, 7): (2, 0xFFFF)})
rc, out = run(['8', '16'], f)
check('rc 0', rc == 0)
check('block 0 tid 0 cause 6 reported with its address', 'TRAP block=0 tid=0 cause=6 why=misaligned_halfword_load_or_store_(sc_sys_v29) addr=0x00001234' in out)
check('block 3 tid 3 cause 7 reported', 'TRAP block=3 tid=3 cause=7' in out)
check('block 7 tid 7 cause 2 reported', 'TRAP block=7 tid=7 cause=2' in out)
check('summary line counts 3 of 8x16', 'TRAPS found=3 scanned=8x16' in out)
rc, out = run(['1', '4'], Fake(1, {}))
check('no trap: only the summary, found=0', out.strip() == 'TRAPS found=0 scanned=1x4')
rc, out = run(['2', '4'], Fake(2, {(1, 2): (99, 5)}))
check('an unknown cause number is shown as ?', 'cause=99 why=?' in out)
rc, out = run(['x'], Fake(1, {}))
check('bad argument gives usage and rc 2', rc == 2 and 'card_trap_v1.py' in out)
check('causes 1 to 7 all named', all(T.CAUSES.get(i, '?') != '?' for i in range(1, 8)))
print('RESULT: all passed' if not bad else 'RESULT: %d FAILED' % bad); sys.exit(1 if bad else 0)
