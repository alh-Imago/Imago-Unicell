#!/usr/bin/env python3
# v3 (ledger #1828): clone of crc_files_v2 (left as it is) driving score_shell_v42 and scale_t1_t2_v5, so it also runs on a build with a scan window (j suffix); nothing else changed.
# v2 (ledger #1820): clone of crc_files_v1 (left as proven); big files run in rounds of --round-jobs jobs (default 50) because v1's plan refused 100 jobs of 1,000 words (far RAM ends past 0x10000)
"""crc_files_v2.py (ledger #1818): the CRC-32 of real files from the local file system, worked out ON THE CARD, and checked against zlib.

How: the program `crc32` (programs/crc32.s) gives the standard CRC-32 (zlib, zip, Ethernet) of the words it is given, four bytes a word, least significant byte first.
A file is cut into chunks of whole words (default 1000 words = 4,000 bytes, so that the 8 slices of a block each have a window of their own in the shared RAM of an
8,192-word build and run at the same time); each chunk is one `crc32` job; the card gives each chunk's own CRC-32; the HOST then puts the chunk CRCs together with the
standard "crc32 combine" (the GF(2) method of zlib's crc32_combine, written here because Python's zlib does not offer it), and the last 1 to 3 bytes of a file whose
size is not a multiple of 4 are done on the host and combined the same way.  The result must equal zlib.crc32 of the whole file; that is the check, and it is printed per file.
(bigjobs_v1 refuses to split crc32 because a CRC is a chain from word to word; the chunks are NOT a chain, each starts afresh, and the combine step restores the chain exactly.)

Usage (card loaded with the build; from s-core, in a terminal with openocd on the path):
  nix shell nixpkgs#openocd --command python3 crc_files_v3.py FILE [FILE ...] [--build ht4s8u32n2i1024d8192] [--blocks 4] [--lw 0] [--chunk 1000] [--max-bytes 2000000] [--plan]
  --plan   no card: cut the files, plan the jobs on the build's window and say how many jobs and batches; nothing is run
  --lw N   fusion width of the jobs (0 = one slice each; 5 = a 32-lane unit each, at most 2 at a time per block of the d8192 build)
One line per file: bytes, chunks, the card's CRC-32, zlib's, MATCH or WRONG, the seconds the run took, the card's own time (slowest block per run, 50 MHz clock).
Exit 0 all files match, 1 a CRC differs, 2 refused (bad arguments, a file too big), 3 the card gave no answer."""
import sys, os, re, json, time, zlib, struct, argparse
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
M32 = 0xFFFFFFFF

# ---- CRC-32 combine (zlib's crc32_combine, the GF(2) matrix method) ----------------------------------------------------------------------------------
def _times(mat, vec):
    s = 0; i = 0
    while vec:
        if vec & 1: s ^= mat[i]
        vec >>= 1; i += 1
    return s
def _square(sq, mat):
    for n in range(32): sq[n] = _times(mat, mat[n])
def crc32_combine(crc1, crc2, len2):
    """the CRC-32 of A + B from crc32(A), crc32(B) and len(B) in bytes"""
    if len2 <= 0: return crc1
    odd = [0xEDB88320] + [1 << n for n in range(31)]     # the operator for one zero bit
    even = [0] * 32; _square(even, odd); _square(odd, even)   # two, then four zero bits
    while True:
        _square(even, odd)
        if len2 & 1: crc1 = _times(even, crc1)
        len2 >>= 1
        if not len2: break
        _square(odd, even)
        if len2 & 1: crc1 = _times(odd, crc1)
        len2 >>= 1
        if not len2: break
    return (crc1 ^ crc2) & M32

# ---- cutting a file into jobs ---------------------------------------------------------------------------------------------------------------------------
def cut(data, chunk_words):
    """-> (chunks: list of lists of 32-bit words, tail: the last len(data) % 4 bytes).  Whole words only go to the card."""
    n = len(data) // 4
    words = struct.unpack('<%dI' % n, data[:4 * n]) if n else ()
    return [list(words[i:i + chunk_words]) for i in range(0, n, chunk_words)], data[4 * n:]
def whole_crc(chunk_crcs, chunks, tail):
    """the CRC-32 of the whole file from the chunks' own CRC-32s (in order), their lengths and the host's tail"""
    acc = None
    for crc, c in zip(chunk_crcs, chunks):
        acc = crc if acc is None else crc32_combine(acc, crc, 4 * len(c))
    if tail:
        t = zlib.crc32(tail) & M32
        acc = t if acc is None else crc32_combine(acc, t, len(tail))
    return 0 if acc is None else acc & M32

# ---- the card ---------------------------------------------------------------------------------------------------------------------------------------------
class RunnerError(Exception): pass
class CardRunner:
    """drives the S-Core shell (score_shell_v42) the same way the scale tests do (scale_t1_t2_v5.Rig)"""
    def __init__(self, build, blocks, lw, say=print):
        import importlib, scale_t1_t2_v5 as T
        self.say = say; self.build = build; self.blocks = blocks; self.lw = lw
        self.rig = T.Rig(shell_module=importlib.import_module('score_shell_v42'), build=build, blocks=blocks, say=say)
    def start(self):
        lines = ['use ' + self.build, 'set blocks %d' % self.blocks, 'set lw %d' % self.lw] + (['set fused-split on'] if self.lw else [])
        for l in lines:
            o, e, _ = self.rig.do(l)
            if e: raise RunnerError('%r failed: %s' % (l, o.strip()[-300:]))
    def run(self, chunks):
        """-> (list of the chunks' CRC-32s, dict(text, card_ms))"""
        self.rig.do('clear')
        for c in chunks:
            o, e, _ = self.rig.do('add crc32 ' + ' '.join(str(x) for x in c))
            if e: raise RunnerError('add failed: %s' % o.strip()[-300:])
        text, errs, _ = self.rig.do('run')
        m = re.search(r'(\d+) of (\d+) jobs correct', text)
        if not m: raise RunnerError('NOANSWER: ' + text.strip()[-400:])
        try: res = json.load(open(self.rig.sh.set['out']))
        except (OSError, ValueError): raise RunnerError('NOANSWER: no results file')
        got = {r['job']: r['result'] for r in res}
        if sorted(got) != list(range(len(chunks))): raise RunnerError('NOANSWER: answers for %d of %d jobs' % (len(got), len(chunks)))
        # the card's own time: per `run` the slowest block; a file that needed several waves has several runs
        ms = []; cur = []
        for line in text.split('\n'):
            mm = re.search(r'block \d+: \d+ jobs, \d+ steps, \d+ clocks = ([\d.]+) ms', line)
            if mm: cur.append(float(mm.group(1)))
            elif cur and not line.strip().startswith('block'): ms.append(max(cur)); cur = []
        if cur: ms.append(max(cur))
        return [got[i][0] & M32 for i in range(len(chunks))], dict(text=text, card_ms=sum(ms), card_correct=int(m.group(1)), card_total=int(m.group(2)))
    def release(self):
        try: self.rig.release_link(wait=0)
        except Exception: pass

def plan_only(build_shell_module, chunks_by_file, dsh, blocks, imem, say=print):
    """no card: how the jobs plan on a window of dsh words; -> list of (file, jobs, plan text)"""
    import io, importlib
    S = importlib.import_module(build_shell_module); out = []
    for name, chunks in chunks_by_file:
        buf = io.StringIO(); sh = S.Shell(out=buf)
        for l in ['set dsh %d' % dsh, 'set blocks %d' % blocks, 'set imem %d' % imem, 'set lw 0']: sh.execute(l)
        for c in chunks: sh.execute('add crc32 ' + ' '.join(str(x) for x in c))
        buf.truncate(0); buf.seek(0); sh.execute('plan')
        out.append((name, len(chunks), buf.getvalue()))
    return out

def run_rounds(runner, chunks, round_jobs):
    """run the chunks in rounds of at most round_jobs jobs (each round: clear, add, run); -> (all CRCs in order, info with the card ms summed)"""
    crcs = []; ms = 0.0; rounds = 0
    for i in range(0, len(chunks), round_jobs):
        c, info = runner.run(chunks[i:i + round_jobs]); crcs += c; ms += info['card_ms']; rounds += 1
    return crcs, dict(card_ms=ms, rounds=rounds)

def main(argv=None, runner_factory=None, out=print):
    ap = argparse.ArgumentParser(description='CRC-32 of local files, computed on the S-Core card and checked against zlib')
    ap.add_argument('files', nargs='+'); ap.add_argument('--build', default='ht4s8u32n2i1024d8192'); ap.add_argument('--blocks', type=int, default=4)
    ap.add_argument('--lw', type=int, default=0); ap.add_argument('--chunk', type=int, default=1000, help='words per job (4 bytes each)')
    ap.add_argument('--round-jobs', type=int, default=50, help='jobs per round; the far RAM holds about 50 jobs of 1,000 words (plan of #1820), a bigger file runs in several rounds')
    ap.add_argument('--max-bytes', type=int, default=2_000_000); ap.add_argument('--plan', action='store_true')
    a = ap.parse_args(argv)
    if a.round_jobs < 1: out('refused: --round-jobs >= 1'); return 2
    if a.chunk < 1 or a.blocks < 1 or not 0 <= a.lw <= 5: out('refused: --chunk >= 1, --blocks >= 1, --lw 0 to 5'); return 2
    data = {}
    for f in a.files:
        p = os.path.expanduser(f)
        try: size = os.path.getsize(p)
        except OSError as e: out('refused: %s: %s' % (f, e)); return 2
        if not os.path.isfile(p): out('refused: %s is not a file' % f); return 2
        if size > a.max_bytes: out('refused: %s is %d bytes, over --max-bytes %d (every word goes to the card over JTAG, about 5,600 words a second; raise the limit on purpose)' % (f, size, a.max_bytes)); return 2
        if size == 0: out('skipped: %s is empty' % f); continue
        data[f] = open(p, 'rb').read()
    if not data: out('nothing to do'); return 2
    cuts = {f: cut(d, a.chunk) for f, d in data.items()}
    if a.plan:
        m = re.search(r'd(\d+)$', a.build); dsh = int(m.group(1)) if m else 256
        for name, n, text in plan_only('score_shell_v42', [(f, cuts[f][0][:a.round_jobs]) for f in cuts], dsh, a.blocks, 1024, say=out):
            out('%s: first round %d of %d jobs (rounds of %d) of up to %d words, shared RAM %d' % (name, n, len(cuts[name][0]), a.round_jobs, a.chunk, dsh)); out('\n'.join(l for l in text.split('\n') if l.startswith(('block', '    batch', 'error', 'cannot')))[:3000])
        return 0
    runner = runner_factory(a) if runner_factory else CardRunner(a.build, a.blocks, a.lw, say=out)
    try: runner.start() if hasattr(runner, 'start') else None
    except RunnerError as e: out('refused: ' + str(e)); return 2
    bad = 0; noans = 0; tot_bytes = 0; tot_s = 0.0
    out('%-40s %9s %6s  %-10s %-10s %-6s %7s %9s' % ('file', 'bytes', 'jobs', 'card', 'zlib', '', 'run s', 'card ms'))
    for f, d in data.items():
        chunks, tail = cuts[f]; want = zlib.crc32(d) & M32; t0 = time.time()
        try: crcs, info = run_rounds(runner, chunks, a.round_jobs)
        except RunnerError as e:
            out('%-40s %9d %6d  NO ANSWER: %s' % (f[-40:], len(d), len(chunks), str(e)[:160])); noans += 1; continue
        dt = time.time() - t0; got = whole_crc(crcs, chunks, tail)
        per_ok = all(c == (zlib.crc32(struct.pack('<%dI' % len(ch), *ch)) & M32) for c, ch in zip(crcs, chunks))
        ok = got == want and per_ok; bad += (not ok); tot_bytes += len(d); tot_s += dt
        out('%-40s %9d %6d  %08x   %08x   %-6s %7.1f %9.1f%s%s' % (f[-40:], len(d), len(chunks), got, want, 'MATCH' if ok else 'WRONG', dt, info['card_ms'], '   (%d rounds)' % info['rounds'] if info.get('rounds', 1) > 1 else '', '' if per_ok else '   (a chunk CRC is wrong)'))
    if hasattr(runner, 'release'): runner.release()
    out('%d file(s), %d bytes, %.1f s total (%.0f bytes/s through the card), %s' % (len(data), tot_bytes, tot_s, tot_bytes / tot_s if tot_s else 0, 'ALL MATCH' if not bad and not noans else '%d WRONG, %d NO ANSWER' % (bad, noans)))
    return 1 if bad else 3 if noans else 0

if __name__ == '__main__': sys.exit(main())
