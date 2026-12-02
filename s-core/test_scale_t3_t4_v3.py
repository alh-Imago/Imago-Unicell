#!/usr/bin/env python3
"""test_scale_t3_t4_v3.py (ledger #1765): scale_t3_v3.py and scale_t4_v3.py against stand-in memories with faults put in on purpose (no card)."""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import scale_t3_v3 as T3, scale_t4_v3 as T4
bad = 0
def check(n, ok):
    global bad; print('%-125s %s' % (n, 'ok' if ok else 'FAIL')); bad += (not ok)
quiet = lambda *a: None
M32 = 0xFFFFFFFF

class FarRam:
    """far RAM stand-in: `mem` dict, optional stuck bits {addr: (bit, value)} and an address mask (aliasing)"""
    def __init__(self, stuck=None, mask=0xFFFF, readerr=None):
        self.mem = {a: (0xC0DE0000 + a) & M32 for a in range(0x10000)}
        for i in range(19): self.mem[0x100 + i] = 0x5C0A0000 + i                     # a label-like block
        self.stuck, self.mask, self.writes = stuck or {}, mask, 0
    def _cell(self, a): return a & self.mask
    def write(self, a, v):
        self.writes += 1; c = self._cell(a)
        if a in self.stuck: bit, val = self.stuck[a]; v = (v | (1 << bit)) if val else (v & ~(1 << bit))
        self.mem[c] = v & M32
    def flush(self): pass
    def read_many(self, a, n, pipe=64): return [self.mem[self._cell(a + i)] for i in range(n)]

m = FarRam(); before = dict(m.mem)
r = T3.run(m, 0, 0x10000, 1024, 64, say=quiet)
check('T3 good RAM: no word wrong, every word put back, ok', r['bad'] == 0 and r['restore_bad'] == 0 and r['ok'] and m.mem == before)
check('T3 good RAM: the label-like words at 0x100 are exactly as they were', all(m.mem[0x100 + i] == 0x5C0A0000 + i for i in range(19)))
check('T3 chunks: 64 of 1024 plus the boundary chunk 0x7ff0 to 0x800f (the 1024 chunks do not straddle 0x8000)', r['chunks'] == 65 and T3.chunks(0, 0x10000, 1024)[-1] == (0x7FF0, 0x20))
check('T3 a chunk size that straddles 0x8000 needs no extra boundary chunk', all(f != 0x7FF0 for f, n in T3.chunks(0, 0x10000, 1000)) and any(f < 0x8000 < f + n for f, n in T3.chunks(0, 0x10000, 1000)))
check('T3 a range that stops before the boundary has no boundary chunk', T3.chunks(0, 0x4000, 1024)[-1] != (0x7FF0, 0x20))
m = FarRam(stuck={0x1234: (5, 0)}); r = T3.run(m, 0, 0x10000, 1024, 64, say=quiet)
check('T3 a bit stuck at 0 at 0x1234 bit 5: found, at that address, in bit 5 only', r['bad'] > 0 and not r['ok'] and r['bitdiff'] == {5: r['bad']} and any(l.startswith('0x1234 ') for l in r['first']))
check('T3 the same fault: the original word at 0x1234 had bit 5 set, so it cannot be put back and the run says so (restore_bad 1); the whole-range pass sees it once, with pattern A (bit 5 of 0x1234 is 1)', ((0xC0DE0000 + 0x1234) >> 5) & 1 == 1 and r['restore_bad'] == 1 and r['alias_bad'] == 1 and r['aper'] == {'A': 1, 'C': 0})
m = FarRam(mask=0x7FFF); r = T3.run(m, 0, 0x10000, 1024, 64, say=quiet)
check('T3 the top address bit missing (the two banks share cells): the chunk phase cannot see it, the whole-range pass finds it with A and C; not ok', r['bad'] == 0 and r['alias_bad'] > 0 and r['aper'].get('A', 0) > 0 and r['aper'].get('C', 0) > 0 and not r['ok'])
m = FarRam(stuck={0x0005: (0, 1)}); lines = []; r = T3.run(m, 0, 0x10000, 1024, 64, stop=True, say=lines.append)
check('T3 --stop ends at the first bad chunk (chunk 1 of 65)', len(lines) == 1 and not r['ok'])
m = FarRam(); r = T3.run(m, 0x2000, 0x2400, 256, 8, say=quiet)
check('T3 a small range with a small pipe works and writes only inside the range (chunk phase 4 patterns + restore, whole range A, C + restore: 8 x 1024 writes)', r['ok'] and m.writes == 8 * 0x400)
check('T3 main refuses a range outside the 65,536 words and a chunk of 0', T3.main(['--start', '0x0', '--end', '0x20000']) == 2 and T3.main(['--chunk', '0']) == 2)

class Shared:
    """shared RAM stand-in: blocks x words; alias {(blk, word): (blk2, word2)} makes two cells one; stuck {(blk, word): (bit, val)}"""
    def __init__(self, blocks=4, words=256, alias=None, stuck=None):
        self.m = [[0] * words for _ in range(blocks)]; self.cur = 0; self.n = words; self.alias, self.stuck = alias or {}, stuck or {}
    def select(self, k): self.cur = k
    def write(self, base, ws):
        for i, w in enumerate(ws):
            c = self.alias.get((self.cur, base + i), (self.cur, base + i))
            if (self.cur, base + i) in self.stuck: bit, val = self.stuck[(self.cur, base + i)]; w = (w | (1 << bit)) if val else (w & ~(1 << bit))
            self.m[c[0]][c[1]] = w & M32
    def read(self, base, n): return [self.m[self.alias.get((self.cur, base + i), (self.cur, base + i))[0]][self.alias.get((self.cur, base + i), (self.cur, base + i))[1]] for i in range(n)]
    def words(self): return self.n

r = T4.run(Shared(), 4, 256, say=quiet)
check('T4 good shared RAM, 4 blocks x 256 words: all patterns and the isolation check pass', r['ok'] and r['bad'] == 0 and r['iso'] == 0)
r = T4.run(Shared(stuck={(2, 7): (3, 0)}), 4, 256, say=quiet)
check('T4 a bit stuck in block 2 word 7: found in block 2 only, bit 3 only', not r['ok'] and r['bad'] > 0 and set(r['per']) <= {'2A', '2B', '2C', '2D'} and r['bitdiff'] == {3: r['bad']})
r = T4.run(Shared(alias={(1, 5): (2, 5), (2, 5): (2, 5)}), 4, 256, say=quiet)
check('T4 block 1 word 5 shares a cell with block 2 word 5: the per-block patterns pass but the isolation check finds it, with the other block named', r['bad'] == 0 and r['iso'] >= 1 and any('word 5' in l and 'block' in l for l in r['first']) and not r['ok'])
r = T4.run(Shared(blocks=2, words=64), 2, 64, say=quiet)
check('T4 other sizes: 2 blocks x 64 words pass', r['ok'])

# ---- the real BoardAccess classes against a byte-level stand-in for the card (the real command encodings of host_sc / sdt_host, a different class of check from the memory stand-ins above)
import struct, host_sc as _hs
class FakeSerial:
    def __init__(self, card): self.card, self.buf, self.rxq = card, bytearray(), bytearray()
    def exchange(self):
        c = self.card; k = min(8, len(c.stale)); self.rxq += c.stale[:k]; del c.stale[:k]
    def close(self): pass
    def write(self, b): self.buf += bytes(b)
    def flush(self):
        c = self.card
        while self.buf:
            k = chr(self.buf[0])
            if k == 'O' and len(self.buf) >= 2: c.cur = self.buf[1] if self.buf[1] < c.blocks else c.cur; del self.buf[:2]
            elif k == 'w' and len(self.buf) >= 8: a = int.from_bytes(self.buf[1:4], 'little'); c.far[a & 0xFFFF] = int.from_bytes(self.buf[4:8], 'little'); del self.buf[:8]
            elif k == 'r' and len(self.buf) >= 4: a = int.from_bytes(self.buf[1:4], 'little'); self.rxq += struct.pack('<I', c.far[a & 0xFFFF]); del self.buf[:4]
            elif k == 'M' and len(self.buf) >= 7: a, w = struct.unpack('<HI', bytes(self.buf[1:7])); c.sh[c.cur][a] = w; del self.buf[:7]
            elif k == 'L' and len(self.buf) >= 3: a = struct.unpack('<H', bytes(self.buf[1:3]))[0]; self.rxq += struct.pack('<I', c.sh[c.cur][a]); del self.buf[:3]
            elif k == 'Z': self.rxq += struct.pack('<HBB', c.words, 4, 8); del self.buf[:1]
            elif k == 'V': self.rxq += b'SC' + bytes([7, 8]) + struct.pack('<HH', 1024, c.words); del self.buf[:1]
            else: break
    def read(self, n):
        self.flush(); out = bytes(self.rxq[:n]); del self.rxq[:n]; return out
class FakeCard:
    def __init__(self, blocks=3, words=32, stale=0): self.blocks, self.words, self.cur, self.stale = blocks, words, 0, bytearray(range(256)) * 0 + bytearray([0xE8] * stale); self.far = [0x1000 + i for i in range(0x10000)]; self.sh = [[0] * words for _ in range(blocks)]
class FakeBoard:
    card = None; made = 0
    def __init__(self, port):
        FakeBoard.made += 1; FakeBoard.tries += 1
        if FakeBoard.tries <= FakeBoard.fail_first: raise IOError('drscan: jtag execute failed')
        self.s = FakeSerial(FakeBoard.card)
    def flush_input(self): pass
    fail_first = 0; tries = 0
    version = _hs.Board.version; _rd = _hs.Board._rd; shared_write = _hs.Board.shared_write; shared_read = _hs.Board.shared_read; shared_info = _hs.Board.shared_info
_real = _hs.Board; _hs.Board = FakeBoard
try:
    FakeBoard.card = FakeCard(); before = list(FakeBoard.card.far)
    r = T3.run(T3.BoardAccess('jtag'), 0x1F00, 0x2100, 128, 16, say=quiet)
    check('BoardAccess (T3) on the byte-level card: reads, writes, pipelines of 16 reads, restores; 0x2000-region range ok and far RAM unchanged', r['ok'] and FakeBoard.card.far == before)
    FakeBoard.card = FakeCard(blocks=3, words=32)
    import io, contextlib
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf): rc = T4.main(['--blocks', '3', '--words', '32'])
    check('BoardAccess (T4) on the byte-level card: 3 blocks x 32 words, patterns and isolation pass; main returns 0 and prints one RESULT line', rc == 0 and buf.getvalue().count('RESULT:') == 1 and 'no block shares a cell' in buf.getvalue())
    FakeBoard.card = FakeCard(blocks=3, words=32); FakeBoard.card.sh[2] = FakeBoard.card.sh[1]
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf): rc = T4.main(['--blocks', '3', '--words', '32'])
    check('BoardAccess (T4): blocks 1 and 2 sharing one memory: the isolation check fails and main returns 1 with SHARED RAM PROBLEM', rc == 1 and 'SHARED RAM PROBLEM' in buf.getvalue())
finally: _hs.Board = _real

# ---- v2 (#1764): one link for T4, phases and clean interruption for T3
import io, contextlib
_hs.Board = FakeBoard
try:
    FakeBoard.card = FakeCard(blocks=3, words=32); FakeBoard.made = 0
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf): rc = T4.main([])
    check('T4 v2: no --blocks and no --words: the blocks are counted from the card (3) and the words read from it (32), all through ONE link (one Board made)', rc == 0 and '# 3 blocks, 32 shared words each' in buf.getvalue() and FakeBoard.made == 1)
    FakeBoard.card = FakeCard(blocks=3, words=32); buf = io.StringIO()
    with contextlib.redirect_stdout(buf): rc = T4.main([])
    check('T4 v2: a card that reports other than 256 shared words gets a warning line in the header', 'WARNING: the shell plans with 256' in buf.getvalue())
finally: _hs.Board = _real
m = FarRam(); r = T3.run(m, 0x2000, 0x2400, 256, 8, say=quiet, phases='chunks')
check('T3 v2 phases=chunks: only the chunk phase runs (4 patterns + restore = 5 x 1024 writes), ok, whole phase marked skipped', r['ok'] and m.writes == 5 * 0x400 and r.get('whole_skipped'))
m = FarRam(mask=0x7FFF); r = T3.run(m, 0, 0x10000, 1024, 64, say=quiet, phases='whole')
check('T3 v2 phases=whole on the two-banks-share-cells memory: no chunk phase (bad 0), the whole-range pass finds the fault', r['bad'] == 0 and r['alias_bad'] > 0 and not r['ok'])
m = FarRam(); r = T3.run(m, 0x2000, 0x2400, 256, 8, say=quiet, phases='whole')
check('T3 v2 phases=whole on a good memory: 3 x 1024 writes (A, C, put back) and ok', r['ok'] and m.writes == 3 * 0x400)
class Dropping(FarRam):
    """the link drops (an IOError) after `after` reads"""
    def __init__(self, after): FarRam.__init__(self); self.after, self.reads = after, 0
    def read_many(self, a, n, pipe=64):
        self.reads += 1
        if self.reads > self.after: raise IOError('the JTAG link answered with a wrong marker (0xf)')
        return FarRam.read_many(self, a, n, pipe)
_realba = T3.BoardAccess
try:
    T3.BoardAccess = lambda port: Dropping(after=11)      # chunk 1: 6 reads (saved, 4 patterns, restore); chunk 2 starts: reads 7 to 11 pass, read 12 fails inside chunk 2
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf): rc = T3.main(['--chunk', '1024'])
    o = buf.getvalue()
    check('T3 v2: a link that drops in chunk 2 ends with ONE RESULT line "INTERRUPTED ... at 0x0400", exit code 3, and the way to go on (--start 0x0400 --skip-whole)', rc == 3 and o.count('RESULT:') == 1 and 'INTERRUPTED in the chunk phase at 0x0400' in o and '--start 0x0400' in o and '--skip-whole' in o and 'Traceback' not in o)
    T3.BoardAccess = lambda port: Dropping(after=65 * 6 + 65 + 2)    # all chunks pass (65 x 6 reads), the whole phase is interrupted while reading back pattern A
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf): rc = T3.main([])
    o = buf.getvalue()
    check('T3 v2: a drop in the whole-range pass says so and says the label must be rewritten by `load`', rc == 3 and 'INTERRUPTED in the whole-range phase' in o and '`load` the build again' in o)
finally: T3.BoardAccess = _realba

# ---- v3 (#1765): stale bytes drained, start retried, interruption message by step
import scale_link_v1 as SL
_sleeps = []; _realsleep = SL.time.sleep; SL.time.sleep = lambda x: _sleeps.append(x)
_hs.Board = FakeBoard
try:
    FakeBoard.card = FakeCard(blocks=3, words=32, stale=300); FakeBoard.made = FakeBoard.tries = 0; buf = io.StringIO()
    with contextlib.redirect_stdout(buf): rc = T4.main([])
    check('T4 v3: 300 stale bytes left in the card\'s output queue by an earlier run are drained (and said so), then 3 blocks x 32 words are found and pass', rc == 0 and '# dropped 300 stale byte(s)' in buf.getvalue() and '# 3 blocks, 32 shared words each' in buf.getvalue())
    FakeBoard.card = FakeCard(blocks=3, words=32); FakeBoard.made = FakeBoard.tries = 0; FakeBoard.fail_first = 2; _sleeps[:] = []; buf = io.StringIO()
    with contextlib.redirect_stdout(buf): b = SL.open_board('jtag', tries=4, wait=2.0)
    check('open_board: a start that fails twice (drscan execute failed) is closed and retried after 2 s each, and the third try is used', FakeBoard.tries == 3 and _sleeps == [2.0, 2.0] and buf.getvalue().count('try ') == 2 and 'execute failed' in buf.getvalue())
    FakeBoard.made = FakeBoard.tries = 0; FakeBoard.fail_first = 9
    try: SL.open_board('jtag', tries=3, wait=0.0, say=quiet); e = ''
    except IOError as ex: e = str(ex)
    check('open_board: after 3 failed tries the last error is raised (not swallowed)', 'execute failed' in e and FakeBoard.tries == 3)
    FakeBoard.fail_first = 0
finally: SL.time.sleep = _realsleep; _hs.Board = _real
_realba = T3.BoardAccess
try:
    for after, want_a, want_b, label in [(0, 'while reading the original contents', 'nothing had been written yet', 'at the very first read'),
                                          (2, 'while reading back pattern B', 'may hold a test pattern', 'in the read-back of pattern B in chunk 1'),
                                          (65 * 6 + 2, 'while reading the original contents', 'nothing had been written yet', 'in the whole phase, still reading the originals'),
                                          (65 * 6 + 65 + 2, 'while reading back pattern A over the whole range', '`load` the build again', 'in the whole phase, reading back pattern A')]:
        T3.BoardAccess = lambda port, a=after: Dropping(after=a); buf = io.StringIO()
        with contextlib.redirect_stdout(buf): rc = T3.main([])
        o = buf.getvalue()
        check('T3 v3: a drop %s: RESULT INTERRUPTED %s; says "%s"' % (label, want_a, want_b), rc == 3 and o.count('RESULT:') == 1 and want_a in o and want_b in o and 'Traceback' not in o)
finally: T3.BoardAccess = _realba
print('FAILED %d' % bad if bad else 'ALL PASSED'); sys.exit(1 if bad else 0)
