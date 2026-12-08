#!/usr/bin/env python3
"""test_crc_files_v2.py (ledger #1818): crc_files_v2.py without a card: the CRC-32 combine against zlib on random splits, the cutting of files into whole-word chunks and a tail, the whole-file CRC from chunk CRCs,
a fake runner that plays the card (good, and with one wrong chunk CRC), the refusals, and the offline plan of 1,000-word jobs on an 8,192-word window through the real shell planner."""
import os, sys, random, struct, zlib, tempfile, io
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import crc_files_v2 as C
bad = 0
def check(name, cond):
    global bad
    print('%-120s %s' % (name, 'ok' if cond else 'FAIL')); bad += (not cond)
rng = random.Random(7)
ok = True
for _ in range(300):
    a = bytes(rng.getrandbits(8) for _ in range(rng.randrange(0, 200))); b = bytes(rng.getrandbits(8) for _ in range(rng.randrange(0, 200)))
    if C.crc32_combine(zlib.crc32(a), zlib.crc32(b), len(b)) != zlib.crc32(a + b): ok = False
check('crc32_combine equals zlib.crc32(A + B) on 300 random pairs (lengths 0 to 199, including empty halves)', ok)
big = bytes(rng.getrandbits(8) for _ in range(70001))
check('crc32_combine on a 70,001-byte split in two', C.crc32_combine(zlib.crc32(big[:40000]), zlib.crc32(big[40000:]), len(big) - 40000) == zlib.crc32(big))
ok = True
for n in list(range(0, 40)) + [1000, 4000, 4001, 4002, 4003, 8001, 12345]:
    for cw in (1, 3, 1000):
        d = bytes(rng.getrandbits(8) for _ in range(n)); chunks, tail = C.cut(d, cw)
        recon = b''.join(struct.pack('<%dI' % len(c), *c) for c in chunks) + tail
        crcs = [zlib.crc32(struct.pack('<%dI' % len(c), *c)) & 0xFFFFFFFF for c in chunks]
        if recon != d or len(tail) != n % 4 or any(len(c) > cw for c in chunks) or C.whole_crc(crcs, chunks, tail) != zlib.crc32(d): ok = False
check('cut() + whole_crc(): the chunks and the tail rebuild the file and the CRC equals zlib for sizes 0..39, 1000, 4000..4003, 8001, 12345 and chunks of 1, 3, 1000 words', ok)
check('a file of 4,000 bytes at 1,000 words is one chunk; 4,004 bytes is two', len(C.cut(bytes(4000), 1000)[0]) == 1 and len(C.cut(bytes(4004), 1000)[0]) == 2)
class Fake:
    def __init__(self, wrong=None): self.wrong = wrong; self.calls = 0
    def run(self, chunks):
        self.calls += 1; crcs = [zlib.crc32(struct.pack('<%dI' % len(c), *c)) & 0xFFFFFFFF for c in chunks]
        if self.wrong is not None and self.wrong < len(crcs): crcs[self.wrong] ^= 1
        return crcs, dict(card_ms=1.5)
tmp = tempfile.mkdtemp(); paths = []
for i, n in enumerate((10, 4000, 9999, 25001)):
    p = os.path.join(tmp, 'f%d.bin' % i); open(p, 'wb').write(bytes(rng.getrandbits(8) for _ in range(n))); paths.append(p)
def go(args, runner):
    buf = io.StringIO(); rc = C.main(args, runner_factory=lambda a: runner, out=lambda s='': buf.write(str(s) + '\n')); return rc, buf.getvalue()
rc, o = go(paths, Fake()); check('four files (10, 4,000, 9,999 and 25,001 bytes) through a good fake card: exit 0, four MATCH lines, ALL MATCH', rc == 0 and o.count('MATCH') >= 4 and 'ALL MATCH' in o and 'WRONG' not in o.replace('0 WRONG', ''))
rc, o = go(paths, Fake(wrong=0)); check('a card that gives one chunk CRC wrong: exit 1 and WRONG is printed', rc == 1 and 'WRONG' in o)
rc, o = go(['/nonexistent/file'], Fake()); check('a file that does not exist is refused, exit 2', rc == 2 and 'refused' in o)
rc, o = go([tmp], Fake()); check('a folder is refused, exit 2', rc == 2 and 'not a file' in o)
rc, o = go(paths + ['--max-bytes', '5000'], Fake()); check('a file over --max-bytes is refused, exit 2, and the message says why', rc == 2 and 'over --max-bytes' in o)
e = os.path.join(tmp, 'empty.bin'); open(e, 'wb').close()
rc, o = go([e], Fake()); check('an empty file alone: skipped, nothing to do, exit 2', rc == 2 and 'empty' in o)
rc, o = go([e, paths[1]], Fake()); check('an empty file with a real one: the empty one is skipped, the other matches', rc == 0 and 'skipped' in o and 'MATCH' in o)
rc, o = go(['--chunk', '0'] + paths, Fake()); check('--chunk 0 is refused', rc == 2)
# the offline plan through the real shell planner: 25,001 bytes = 6,250 words = 7 chunks of 1,000 (the last 250); on a 8,192-word window and 4 blocks of 8 slices
buf = io.StringIO(); rc = C.main(['--plan', '--build', 'ht4s8u32n2i1024d8192', paths[3]], out=lambda s='': buf.write(str(s) + '\n'))
o = buf.getvalue(); check('--plan: 7 jobs plan on the 8,192-word window with no error, every block line shows a batch', rc == 0 and '7 of 7 jobs' in o and 'batch 0' in o and 'cannot' not in o and 'error' not in o.lower(), )
# rounds: a fake that records the size of every call; 130 jobs at 50 per round = 3 rounds (50, 50, 30), result still equals zlib
class Rec(Fake):
    def __init__(self): Fake.__init__(self); self.sizes = []
    def run(self, chunks): self.sizes.append(len(chunks)); return Fake.run(self, chunks)
bigp = os.path.join(tmp, 'big.bin'); open(bigp, 'wb').write(bytes(rng.getrandbits(8) for _ in range(130 * 4000 - 7)))
r = Rec(); rc, o = go([bigp], r); check('130 jobs run as rounds of 50, 50, 30, the whole-file CRC still MATCHes and the line says 3 rounds', rc == 0 and r.sizes == [50, 50, 30] and 'MATCH' in o and '3 rounds' in o)
r = Rec(); rc, o = go([bigp, '--round-jobs', '200'], r); check('--round-jobs 200 runs all 130 in one round', rc == 0 and r.sizes == [130] and 'rounds)' not in o)
rc, o = go([bigp, '--round-jobs', '0'], Rec()); check('--round-jobs 0 is refused', rc == 2)
print('FAILED %d' % bad if bad else 'ALL PASSED'); sys.exit(1 if bad else 0)
