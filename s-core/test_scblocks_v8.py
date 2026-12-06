"""test_scblocks_v8.py (ledger #1844): batched readback of scblocks_v8, offline, on the link model of test_jtagport_v2 with a stand-in bridge that understands 'O' (select block) and 'r' (read a far-RAM word).
Checks: readback_addrs lists exactly what verify() reads, once each, in order; read_many returns the same words as one-at-a-time reads at windows 32, 128 and 255, with far fewer scans; chunking (1, 7, 200, more chunks than words) changes nothing; far_r answers from the cache and reads a missing address the old way; an unbatched board (batched=False) reads one at a time like v7; verify_all gives the same bad list batched and unbatched, including a wrong word; block select is sent once; nothing else of v7 changed (same names)."""
import os, sys, random
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import host_sc as hs, sdt_host as H, jtagport_v3 as J3, test_jtagport_v2 as T2, scblocks_v7 as S7, scblocks_v8 as S8
bad = 0
def check(name, cond, extra=''):
    global bad; print('%-120s %s %s' % (name, 'ok' if cond else 'FAIL', extra)); bad += (not cond)

class Bridge:
    """byte-at-a-time stand-in for the host bridge: O blk | r a0 a1 a2 -> 4 reply bytes"""
    def __init__(self, mem): self.mem = mem; self.buf = bytearray(); self.sel = None; self.reads = 0; self.selects = 0
    def feed(self, byte):
        self.buf.append(byte); c = self.buf[0]
        if c == ord('O') and len(self.buf) == 2: self.sel = self.buf[1]; self.selects += 1; self.buf.clear(); return []
        if c == ord('r') and len(self.buf) == 4:
            a = self.buf[1] | self.buf[2] << 8 | self.buf[3] << 16; self.buf.clear(); self.reads += 1
            return list((self.mem.get(a, 0xDEAD0000 + a) & 0xFFFFFFFF).to_bytes(4, 'little'))
        if c not in (ord('O'), ord('r')): raise AssertionError('unexpected command byte %r' % c)
        return []

class FakeBoard:
    def __init__(self, mem, k):
        self.br = Bridge(mem)
        m = T2.LinkModel(self.br.feed, rx_fifo=512 if k <= 64 else 1024 if k <= 128 else 2048, k=k)
        self.m = m; self.s = J3.JtagSerial(scanner=m, timeout=2, k=k)
    def _rd(self, n):
        b = self.s.read(n)
        if len(b) != n: raise IOError('board did not answer (%d of %d bytes)' % (len(b), n))
        return b
    def put(self, c): self.s.write(c); self.s.flush()

class Plan:
    def __init__(self, results, expected):
        self.results = results; self.expected = expected
    def verify(self, read_word):
        bad = []
        for i, (sa, ra, n) in self.results.items():
            st, nout = read_word(sa), read_word(sa + 1); out = [read_word(ra + k) for k in range(n)]
            if st != 1 or nout != n or out != self.expected[i]: bad.append((i, 'k', 'x'))
        return bad
class BP:
    def __init__(self, block, plan, ids): self.block, self.plan, self.task_ids = block, plan, ids

def world(njobs, seed):
    r = random.Random(seed); mem = {}; results = {}; exp = {}; a = 0x2000
    for i in range(njobs):
        n = r.choice((1, 1, 2, 5)); sa, ra = a, a + 2; a += 2 + n
        out = [r.getrandbits(32) for _ in range(n)]; results[i] = (sa, ra, n); exp[i] = out
        mem[sa], mem[sa + 1] = 1, n
        for k, v in enumerate(out): mem[ra + k] = v
    return mem, Plan(results, exp)

mem, pl = world(60, 5)
want = []
for (sa, ra, n) in pl.results.values(): want += [sa, sa + 1] + [ra + k for k in range(n)]
check('readback_addrs gives the addresses verify() reads, in its order, each once', S8.readback_addrs([BP(0, pl, list(range(60)))]) == want and len(set(want)) == len(want), '%d words' % len(want))
dup = Plan({0: (10, 12, 2), 1: (10, 12, 2)}, {})
check('an address two jobs share is listed once', S8.readback_addrs([BP(0, dup, [0, 1])]) == [10, 11, 12, 13])
for k in (32, 128, 255):
    fb1 = FakeBoard(mem, k); old = [None]
    def far_old(a, fb=fb1):
        fb.put(hs.cmd_O(0)); fb.put(H.c_r(a)); return H.dec_r(fb._rd(4))
    t = [far_old(a) for a in want]; s_old = fb1.m.scans
    fb2 = FakeBoard(mem, k); got = S8.read_many(fb2, fb2.put, want)
    check('(K=%d) read_many returns the same words as one-at-a-time reads' % k, [got[a] for a in want] == t and t == [mem[a] for a in want])
    check('(K=%d) and uses far fewer scans' % k, fb2.m.scans * 10 < s_old, '%d scans against %d one at a time (%.0f times fewer)' % (fb2.m.scans, s_old, s_old / fb2.m.scans))
    check('(K=%d) the block is selected once, every address read once' % k, fb2.br.selects == 1 and fb2.br.reads == len(want) and fb2.br.sel == 0)
for ch in (1, 7, 200, 1000):
    fb = FakeBoard(mem, 128); got = S8.read_many(fb, fb.put, want, chunk=ch)
    check('chunk of %d: same words, block selected once' % ch, [got[a] for a in want] == [mem[a] for a in want] and fb.br.selects == 1)
fb = FakeBoard(mem, 128); got = S8.read_many(fb, fb.put, [])
check('no addresses: no reads', got == {} and fb.br.reads == 0)
# make_far_r
bp = [BP(0, pl, list(range(60)))]
fb = FakeBoard(mem, 128); far = S8.make_far_r(fb, fb.put, bp, True); r0 = fb.br.reads
vals = [far(a) for a in want]
check('batched far_r: all words come from the cache (no further reads)', vals == [mem[a] for a in want] and fb.br.reads == r0 == len(want))
extra = far(0x9000)
check('batched far_r: an address that was not fetched is read the old way', extra == 0xDEAD0000 + 0x9000 and fb.br.reads == r0 + 1)
fb = FakeBoard(mem, 128); far = S8.make_far_r(fb, fb.put, bp, False)
check('unbatched board: nothing is read ahead', fb.br.reads == 0 and far.cache == {})
check('unbatched board: far_r reads one word at a time and gives the right word', far(want[3]) == mem[want[3]] and fb.br.reads == 1)
fb = FakeBoard(mem, 128); far = S8.make_far_r(fb, fb.put, [], True)
check('no plans: nothing read', fb.br.reads == 0 and far.cache == {})
# verify_all same result batched or not, with one wrong word
mem2 = dict(mem); mem2[pl.results[7][1]] ^= 0x10
res = []
for batched in (True, False):
    fb = FakeBoard(mem2, 128); far = S8.make_far_r(fb, fb.put, bp, batched); res.append((S8.verify_all([], bp, far), fb.m.scans))
check('verify_all finds the same wrong job batched and unbatched (job 7)', res[0][0] == res[1][0] == [(7, 'k', 'x')], 'scans %d batched, %d not' % (res[0][1], res[1][1]))
check('the batched readback of 60 jobs takes at most 1/20 of the scans', res[0][1] * 20 <= res[1][1])
# v7 names kept
check('scblocks_v8 keeps every public name of v7', all(hasattr(S8, n) for n in dir(S7) if not n.startswith('_')))
print('\n%s' % ('ALL OK' if not bad else '%d FAILED' % bad)); sys.exit(1 if bad else 0)
