"""test_ram_kept_v2.py (ledger #1851; test_ram_kept_v1 with a stand-in bridge that keeps ONE COPY WINDOW A BLOCK, as host_bridge_v11 does, and one extra check that ram_kept_v1 stumbles on it): ram_kept_v1 offline, on the link model of test_jtagport_v2 (over jtagport_v3) with a stand-in bridge that knows O R w r F D N Z.
Models: (a) a card that keeps everything except what a run overwrites; (b) one where R clears the shared RAM; (c) a far RAM of 1,024 words aliased inside the 4,096 asked for; (d) one far RAM per block.  Checks the report says what the model did, the pattern check stops case (c), ranges/delta/parse helpers, and that the script writes far RAM and shared RAM only (no other command byte is sent)."""
import os, sys, io, struct, random
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import ram_kept_v1 as R1, ram_kept_v3 as R, jtagport_v3 as J3, test_jtagport_v2 as T2
bad = 0
def check(name, cond, extra=''):
    global bad; print('%-118s %s %s' % (name, 'ok' if cond else 'FAIL', extra)); bad += (not cond)

class Model:
    """the bridge: far RAM (shared by all blocks, or one a block, or aliased to a smaller size), shared RAM a block, copy engine with window D"""
    def __init__(self, nb=2, far=4096, dsh=256, alias=None, per_block=False, r_clears_shared=False):
        self.nb, self.far_n, self.dsh, self.alias, self.per_block, self.rcs = nb, far, dsh, alias, per_block, r_clears_shared
        self.far = [[0] * (alias or far) for _ in range(nb if per_block else 1)]; self.sh = [[0] * dsh for _ in range(nb)]
        self.sel = 0; self.buf = bytearray(); self.wins = [(0, 0)] * nb; self.err = 0; self.moved = 0; self.done = 0; self.sent = set()
    def fa(self): return self.far[self.sel if self.per_block else 0]
    def idx(self, a): return a % len(self.fa())
    NEED = {ord('O'): 2, ord('w'): 8, ord('r'): 4, ord('F'): 9, ord('D'): 7, ord('R'): 1, ord('N'): 1, ord('Z'): 1}
    def feed(self, byte):
        self.buf.append(byte); c = self.buf[0]
        if c not in self.NEED: raise AssertionError('unexpected command byte %r' % bytes([c]))
        if len(self.buf) < self.NEED[c]: return []
        a = bytes(self.buf); self.buf.clear(); self.sent.add(chr(c)); out = []
        if c == ord('O'): self.sel = a[1] if a[1] < self.nb else self.sel
        elif c == ord('R'):
            if self.rcs: self.sh[self.sel] = [0] * self.dsh
        elif c == ord('w'): self.fa()[self.idx(a[1] | a[2] << 8 | a[3] << 16)] = struct.unpack('<I', a[4:8])[0]
        elif c == ord('r'): out = list(struct.pack('<I', self.fa()[self.idx(a[1] | a[2] << 8 | a[3] << 16)]))
        elif c == ord('D'): self.wins[self.sel] = (a[1] | a[2] << 8 | a[3] << 16, a[4] | a[5] << 8 | a[6] << 16)
        elif c == ord('Z'): out = list(struct.pack('<HBB', self.dsh, 8, 13))
        elif c == ord('F'):
            d, near, far, cnt = a[1], a[2] | a[3] << 8, a[4] | a[5] << 8 | a[6] << 16, a[7] | a[8] << 8
            win = self.wins[self.sel]
            if far < win[0] or far + cnt > win[0] + win[1]: self.err = 1; self.moved = 0
            elif near + cnt > self.dsh: self.err = 2; self.moved = 0
            else:
                self.err = 0; self.moved = cnt
                for i in range(cnt):
                    if d == 0: self.fa()[self.idx(far + i)] = self.sh[self.sel][near + i]
                    else: self.sh[self.sel][near + i] = self.fa()[self.idx(far + i)]
            self.done = 1
        elif c == ord('N'): out = list(struct.pack('<BBBBII', self.done << 1, self.err, 1, 0, self.moved, 10))
        return out

class FakeBoard:
    def __init__(self, model):
        self.m = T2.LinkModel(model.feed, rx_fifo=1024, k=128); self.s = J3.JtagSerial(scanner=self.m, timeout=2, k=128)
    def _rd(self, n):
        b = self.s.read(n)
        if len(b) != n: raise IOError('board did not answer (%d of %d bytes)' % (len(b), n))
        return b

def go(model, argv=(), runs=True, mod=None):
    lines = []; opened = []
    def open_board(): fb = FakeBoard(model); opened.append(fb); return fb
    def run_jobs(kind):
        n, words = (3, 100) if kind == 'small' else (20, 100)
        for i in range(n * words): model.far[0][(0x800 + i) % len(model.far[0])] = 0xAAAA0000 + i      # a plan area from far word 0x800 (the model is small)
        for k in range(model.nb): model.sh[k][0] = 0xBEEF0000 + k; model.wins[k] = (0x800, 0x200)                                   # jobs write into shared RAM too
    rc = (mod or R).main(['--build', 'ht2s8u32n2i1024d256', '--far-words', '4096', '--wait', '0'] + list(argv), open_board=open_board, run_jobs=run_jobs, out=lines.append, sleep=lambda s: None)
    return rc, '\n'.join(lines), opened

# helpers
check('parse_build reads blocks, shared words and window', R.parse_build('ht4s8u32n2i1024d8192j128') == dict(blocks=4, dsh=8192, k=128) and R.parse_build('hp4s16u16n1i1024') == dict(blocks=4, dsh=256, k=32))
check('ranges merges consecutive addresses', R.ranges([1, 2, 3, 7, 9, 10]) == [(1, 3), (7, 7), (9, 10)] and R.ranges([]) == [])
n, rng, first = R.delta([1, 2, 3, 4], [1, 9, 3, 8], base=0x100)
check('delta counts, ranges and the first change', n == 2 and rng == [(0x101, 0x101), (0x103, 0x103)] and first == (0x101, 2, 9))
check('describe of no change and of a change', R.describe(0, [], None, 10) == 'all 10 words unchanged' and 'changed, in 1 range' in R.describe(2, [(1, 2)], (1, 5, 6), 10))
# (a) ideal card
m = Model(); rc, text, opened = go(m)
check('(a) exit 0, the pattern reads back, one far RAM for all blocks: YES', rc == 0 and 'reads back exactly' in text and 'one far RAM for all blocks: YES' in text)
ev = {l[:2]: l for l in text.split('\n') if l[:2] in ('1 ', '2 ', '3 ', '4 ', '5 ', '6 ')}
check('(a) events 1 to 4 change nothing in far RAM and in either block\'s shared RAM', all('far RAM: all 4096 words unchanged' in ev[k] for k in ('1 ', '2 ', '3 ', '4 ')) and text.count('shared RAM block 0: all 256 words unchanged') >= 4 and text.count('shared RAM block 1: all 256 words unchanged') >= 4)
check('(a) the small run changes 300 far words from 0x800 and one word of each shared RAM; the big run the next 1,700 (its first 300 were already there)', '300 of 4096 words changed, in 1 range: 0x800-0x92b' in ev['5 '] and '1700 of 4096 words changed, in 1 range: 0x92c-0xfcf' in ev['6 '] and 'block 0: 1 of 256 words changed' in text)
check('(a) only far RAM and shared RAM commands were sent (O R w r F D N Z)', m.sent <= set('ORwrFDNZ'), ''.join(sorted(m.sent)))
check('(a) the board was reopened for event 4 and after each run (1 + 1 + 2 sessions)', len(opened) == 4, '%d sessions' % len(opened))
check('(a) the final summary names the cumulative change against the first pattern', 'whole test, far RAM against the pattern written first: 2000 of 4096 words changed' in text)
# (b) R clears shared RAM
m = Model(r_clears_shared=True); rc, text, _ = go(m)
ev = {l[:2]: l for l in text.split('\n') if l[:2] in ('3 ',)}
i = text.index('3 R on every block'); seg = text[i:i + 700]
check('(b) a reset that clears shared RAM is reported as a shared RAM change at event 3 (block 0 changed by R), far RAM unchanged', 'far RAM: all 4096 words unchanged' in seg.split('\n')[0] and 'block 0: 256 of 256 words changed' in seg and 'block 1: 256 of 256 words changed' in seg)
# (c) aliased far RAM
m = Model(alias=1024); rc, text, _ = go(m)
check('(c) a far RAM smaller than asked: the pattern check stops the test with exit 2 and says so', rc == 2 and 'THE PATTERN DID NOT READ BACK' in text and 'smaller than 4096 words' in text)
# (d) one far RAM a block
m = Model(per_block=True); rc, text, _ = go(m, argv=['--no-shared'])
check('(d) a far RAM for each block is reported: one far RAM for all blocks: NO', 'one far RAM for all blocks: NO' in text)
# options
m = Model(); rc, text, opened = go(m, argv=['--no-runs', '--no-shared'])
check('--no-runs --no-shared: events 1 to 4 only, no shared lines, one reopen', '5 small run' not in text and 'shared RAM block' not in text and len(opened) == 2)
m = Model(); rc, text, _ = go(m, mod=R1)
check('ram_kept_v1 on a bridge with one window a block: its shared-RAM part is skipped with copy error 1 (the fault seen on the card)', 'the shared-RAM part is skipped' in text and 'block 1: error 1' in text)
m = Model(); rc, text, _ = go(m)
check('ram_kept_v2 on the same bridge: the shared-RAM part runs for every block', 'is skipped' not in text and 'shared RAM block 1: all' in text)
print('\n%s' % ('ALL OK' if not bad else '%d FAILED' % bad)); sys.exit(1 if bad else 0)
