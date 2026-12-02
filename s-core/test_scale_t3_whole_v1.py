#!/usr/bin/env python3
"""test_scale_t3_whole_v1.py (ledger #1768): scale_t3_whole_v1.py against a stand-in far RAM that can lose words to aliasing and can drop the link at chosen moments."""
import sys, os, random, tempfile, io, contextlib, json
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import scale_t3_whole_v1 as W
bad = 0
def check(name, ok):
    global bad
    print('%-130s %s' % (name[:130], 'ok' if ok else 'FAIL')); bad += 0 if ok else 1
def quiet(*a, **k): pass

class Card:
    """the far RAM (65,536 words) and the faults; mask = which address bits the memory really uses (a missing bit makes two addresses share a cell)"""
    def __init__(self, seed=1, mask=0xFFFF):
        r = random.Random(seed); self.mem = [r.getrandbits(32) for _ in range(0x10000)]; self.orig = list(self.mem); self.mask = mask
        self.ops = 0; self.fail_at = set(); self.make_fail = 0; self.made = 0; self.always_fail = False
class Acc:
    def __init__(self, card): self.c, self.q = card, []
    def _tick(self, half=None):
        self.c.ops += 1
        if self.c.always_fail or self.c.ops in self.c.fail_at: raise IOError('drscan: jtag execute failed')
    def write(self, a, v): self.q.append((a, v))
    def flush(self):
        try: self._tick()
        except IOError:
            for a, v in self.q[:len(self.q) // 2]: self.c.mem[a & self.c.mask] = v          # a drop in the middle of a write stream: half arrived
            self.q = []; raise
        for a, v in self.q: self.c.mem[a & self.c.mask] = v
        self.q = []
    def read_many(self, a, n, pipe=64): self._tick(); return [self.c.mem[(a + i) & self.c.mask] for i in range(n)]
def maker(card):
    def make():
        card.made += 1
        if card.make_fail > 0: card.make_fail -= 1; raise IOError('openocd exited')
        return Acc(card)
    return make
def run(card, d, **k): return W.run_whole(maker(card), d, say=k.pop('say', quiet), sleep=lambda x: None, wait=2.0, **k)

# 1 clean
c = Card(); d = tempfile.mkdtemp(); lines = []
r = run(c, d, say=lines.append)
check('clean run: status done, ok, 0 wrong with A, 0 with C, 0 not put back, no reconnects', r['status'] == 'done' and r['ok'] and r['st']['wrongA'] == r['st']['wrongC'] == r['st']['restore_bad'] == 0 and r['st']['reconnects'] == 0)
check('clean run: the far RAM is word for word as it was', c.mem == c.orig)
check('clean run: state file and originals file are gone, seven phase lines printed, readA and readC results among them', not os.path.exists(os.path.join(d, W.STATE)) and not os.path.exists(os.path.join(d, W.ORIG)) and sum(1 for l in lines if l.startswith('phase ')) == 7 and any('pattern A written everywhere' in l for l in lines) and any('pattern C written everywhere' in l for l in lines))
# 2 aliasing: bit 15 missing, 0x8000+x shares the cell of x
c = Card(mask=0x7FFF); d = tempfile.mkdtemp(); r = run(c, d)
check('aliasing (bit 15 missing): both patterns find it (32,768 words wrong each), the run says FAULT', r['status'] == 'done' and not r['ok'] and r['st']['wrongA'] == 32768 and r['st']['wrongC'] == 32768 and r['st']['first'])
check('aliasing: every real cell is put back to what it held (the saved originals are what the cells returned), so 0 not put back and the card is as it was', r['st']['restore_bad'] == 0 and c.mem == c.orig)
# 3 drops at several moments, each recovered by the block retry
for label, fails in (('the very first read', {1}), ('a write flush in phase writeA', {64 + 3}), ('a read in readA', {64 + 64 + 5}), ('three different moments in a row', {2, 70, 140}), ('the restore', {64 * 5 + 7}), ('the verify', {64 * 6 + 9})):
    c = Card(); c.fail_at = set(fails); d = tempfile.mkdtemp(); lines = []; r = run(c, d, say=lines.append)
    check('one-off drop at %s: retried, finished, ok, far RAM as it was, reconnects counted (%d)' % (label, r['st']['reconnects'] if r['status'] == 'done' else -1), r['status'] == 'done' and r['ok'] and c.mem == c.orig and r['st']['reconnects'] == len(fails) and sum(1 for l in lines if l.startswith('#')) >= len(fails))
# 4 the link will not open twice, then does
c = Card(); c.make_fail = 3; d = tempfile.mkdtemp(); r = run(c, d)
check('three failed link openings at the start are retried on the same block and the run finishes ok', r['status'] == 'done' and r['ok'] and c.mem == c.orig and r['st']['reconnects'] == 3)
# 5 the link fails for good in the middle of the writes: stops, state kept; restore-only puts the originals back
c = Card(); d = tempfile.mkdtemp(); c.fail_at = set(range(64 + 10, 64 + 10 + 40)); r = run(c, d, tries=4)
check('a link that stays down for 4 tries in writeA: status interrupted, phase writeA, the place and the originals file are kept', r['status'] == 'interrupted' and r['phase'] == 'writeA' and r['written'] and os.path.exists(os.path.join(d, W.STATE)) and os.path.exists(os.path.join(d, W.ORIG)))
check('...and the far RAM does differ from the original now (test pattern in part of it)', c.mem != c.orig)
r2 = run(c, d)
check('...a new run refuses while the place is saved', r2['status'] == 'refused' and '--resume' in r2['why'])
c.fail_at = set(); r3 = run(c, d, restore_only=True)
check('...--restore-only puts every original back from the file, says the whole-range check was not completed (partial), removes the files', r3['status'] == 'done' and not r3['ok'] and r3['st']['partial'] and r3['st']['restore_bad'] == 0 and c.mem == c.orig and not os.path.exists(os.path.join(d, W.STATE)))
# 6 resume
c = Card(); d = tempfile.mkdtemp(); c.fail_at = set(range(64 * 2 + 20, 64 * 2 + 20 + 40)); r = run(c, d, tries=4)
check('a link down for good in readA: interrupted in readA', r['status'] == 'interrupted' and r['phase'] == 'readA')
c.fail_at = set(); r = run(c, d, resume=True)
check('--resume finishes the run from the saved block: ok, far RAM as it was, results of the whole run counted once (0 wrong)', r['status'] == 'done' and r['ok'] and c.mem == c.orig and r['st']['wrongA'] == 0)
# 7 resume keeps counting a fault found before the stop
c = Card(mask=0x7FFF); d = tempfile.mkdtemp(); c.fail_at = set(range(64 * 3 + 20, 64 * 3 + 60)); r = run(c, d, tries=4)
check('aliasing card, link lost in writeC: interrupted; readA already found its 32,768', r['status'] == 'interrupted' and r['phase'] == 'writeC' and r['st']['wrongA'] == 32768)
c.fail_at = set(); r = run(c, d, resume=True)
check('...resume: wrongA stays 32,768 (not counted twice), wrongC 32,768', r['status'] == 'done' and r['st']['wrongA'] == 32768 and r['st']['wrongC'] == 32768 and not r['ok'])
# 8 stop while only reading the originals
c = Card(); d = tempfile.mkdtemp(); c.always_fail = True; r = run(c, d)
check('the link never works: interrupted in phase save, written False (the far RAM is as it was)', r['status'] == 'interrupted' and r['phase'] == 'save' and not r['written'] and c.mem == c.orig)
c.always_fail = False; r = run(c, d, restore_only=True)
check('--restore-only after that says nothing had been written and removes the saved place', r['status'] == 'nothing' and not os.path.exists(os.path.join(d, W.STATE)))
# 9 refusals and a different range
c = Card(); d = tempfile.mkdtemp(); run(c, d, restore_only=False)
r = run(c, d, restore_only=True)
check('--restore-only with no saved place is refused', r['status'] == 'refused')
c = Card(); d = tempfile.mkdtemp(); c.always_fail = True; run(c, d, tries=2); c.always_fail = False
r = W.run_whole(maker(c), d, 0, 0x8000, say=quiet, sleep=lambda x: None, resume=True)
check('--resume with another range than the saved place is refused', r['status'] == 'refused' and 'not this range' in r['why'])
r = run(c, d, discard=True)
check('--discard throws the saved place away and the run then starts and finishes', r['status'] == 'done' and r['ok'])
# 10 main: dry and refusal exit codes
buf = io.StringIO()
with contextlib.redirect_stdout(buf): rc = W.main(['--dry'])
check('main --dry: exit 0, says 64 blocks and the phases, nothing written', rc == 0 and '64 blocks' in buf.getvalue() and 'save -> writeA' in buf.getvalue())
import scale_t3_v3 as T3
_ba = T3.BoardAccess; c = Card(); T3.BoardAccess = lambda port: Acc(c); d = tempfile.mkdtemp()
try:
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf): rc = W.main(['--dir', d])
    check('main on the stand-in card: exit 0 and one RESULT line "no two far RAM addresses share a cell"', rc == 0 and buf.getvalue().count('RESULT:') == 1 and 'no two far RAM addresses share a cell' in buf.getvalue())
    c = Card(mask=0x7FFF); buf = io.StringIO()
    with contextlib.redirect_stdout(buf): rc = W.main(['--dir', tempfile.mkdtemp()])
    check('main on a card with a missing address bit: exit 1, RESULT says FAULT FOUND and lists first mismatches', rc == 1 and 'FAULT FOUND' in buf.getvalue() and 'whole-range pattern A wrote' in buf.getvalue())
    c = Card(); c.always_fail = True; buf = io.StringIO()
    import time as _t; _rs = W.Steady.__init__
    W.time.sleep = lambda x: None
    with contextlib.redirect_stdout(buf): rc = W.main(['--dir', tempfile.mkdtemp(), '--tries', '2'])
    check('main with the link always failing: exit 3, STOPPED, says `--resume`, says nothing had been written', rc == 3 and 'STOPPED in phase save' in buf.getvalue() and '--resume' in buf.getvalue() and 'Nothing had been written yet' in buf.getvalue())
finally: T3.BoardAccess = _ba
print('FAILED %d' % bad if bad else 'ALL PASSED'); sys.exit(1 if bad else 0)
