#!/usr/bin/env python3
"""scale_t3_v3.py (ledger #1765): scale_t3_v2.py (left as it is) after Alan's second card session (#1764 and #1765): v3 opens the card through scale_link_v1.open_board (stale reply bytes drained, a failed start retried), and the INTERRUPTED message now says what the run had written when it stopped (v2 said patterns were left in far RAM even when the drop came while it was still reading the original contents).  scale_t3_v2.py (ledger #1764): scale_t3_v1.py (left as it is) after Alan's first card run (it passed 58 of 65 chunks, then the JTAG link dropped and v1 ended in a traceback): v2 adds `--skip-whole` (chunk phase only), `--whole-only` (the whole-range pass only), and ends a dropped link with one RESULT line saying where it stopped and how to go on (`--start`), instead of a traceback.  scale_t3_v1.py (ledger #1762): scale test T3 of USAGE_MANUAL_AND_SCALE_TESTS_PLAN_v1.md - the whole far RAM, every address, four patterns.
far_ram_check_v1.py (left as it is) tests 512 words from one start address; this walks the range in chunks and, unlike that script, puts back what it found:
for each chunk it (1) reads the words that are there, (2) writes pattern A, B, C, D in turn and reads every word back, (3) writes the original words back and reads them again.
Then a WHOLE-RANGE pass: the original contents are read again, pattern A and then C are written over the whole range before anything is read back, so two addresses that share one cell
(a missing or wrapped address bit; the two banks) overwrite each other and are found; then everything is put back and checked again (a chunk written and read straight away cannot see that).
So the card label (far RAM 0x0100 to 0x0112) and anything else down there is left as it was, unless a word is faulty or two addresses share a cell (then the restore line says so).
Patterns: A word = address, B one bit walks, C complement of the address, D all ones / all zeros alternating.  A and C give every address its own value (16 bits of address, so all 65,536 differ).  The chunk across 0x7FFF / 0x8000 (the two banks) is done as a chunk of its own after the sweep.
Usage (card loaded, openOCD on the path, run from s-core):
  nix shell nixpkgs#openocd --command python3 scale_t3_v3.py [--start 0x0] [--end 0x10000] [--chunk 1024] [--pipe 64] [--log t3.log] [--stop] [--dry]
  --pipe N   reads sent before the answers are collected (1 = one round trip per word, as far_ram_check_v1.py does); --stop  end at the first bad chunk;
  --dry      work out the chunk list and print it, no card.   One RESULT line at the end.  Needs `load` first; it writes through block 0 like the label does.
A USB drop in the middle can leave a chunk with a test pattern in it (the label too): `load` the build again and the label is written afresh."""
import sys, time, argparse, collections
M32 = 0xFFFFFFFF
PATS = (('A (word = address)', lambda a, i: a & M32), ('B (one bit walks)', lambda a, i: (1 << (i % 32)) & M32),
        ('C (complement of address)', lambda a, i: (~a) & M32), ('D (ones / zeros)', lambda a, i: M32 if i % 2 == 0 else 0))


class BoardAccess:
    """far RAM through block 0 on a real card: write(a, v) (queued), read_many(a, n, pipe), flush()"""
    def __init__(self, port='jtag'):
        import host_sc as hs, sdt_host as H, scale_link_v1 as SL
        self.hs, self.H = hs, H; self.b = SL.open_board(port); self.b.s.write(hs.cmd_O(0)); self.b.s.flush()
    def write(self, a, v): self.b.s.write(self.H.c_w(a, v))
    def flush(self): self.b.s.flush()
    def read_many(self, a, n, pipe=64):
        out = []; i = 0
        while i < n:
            k = min(pipe, n - i)
            for j in range(k): self.b.s.write(self.H.c_r(a + i + j))
            self.b.s.flush()
            for j in range(k): out.append(self.H.dec_r(self.b._rd(4)))
            i += k
        return out


def sweep_chunks(start, end, size):
    out = []; a = start
    while a < end: n = min(size, end - a); out.append((a, n)); a += n
    return out


def chunks(start, end, size):
    """[(first, count)]: the sweep, then the boundary chunk if the range holds 0x7FFF and 0x8000 and no chunk already straddles them"""
    out = sweep_chunks(start, end, size)
    if start < 0x7FF0 and end > 0x8010 and not any(f < 0x8000 < f + n for f, n in out): out.append((0x7FF0, 0x20))
    return out


def run(acc, start=0, end=0x10000, chunk=1024, pipe=64, log=None, stop=False, say=print, phases='both', progress=None):
    """-> dict(bad=words wrong in the patterns, restore_bad=words not put back, chunks=n, seconds, bitdiff, first=[...], ok)"""
    sweep = sweep_chunks(start, end, chunk)
    t0 = time.time(); bad = restore_bad = 0; bitdiff = collections.Counter(); first = []; per = collections.Counter(); chs = chunks(start, end, chunk)
    progress = progress if progress is not None else {}
    for ci, (a0, n) in enumerate(chs if phases != 'whole' else []):
        progress.update(phase='chunks', at=a0)
        progress.update(step='reading the original contents'); tc = time.time(); saved = acc.read_many(a0, n, pipe); cb = 0
        for name, f in PATS:
            exp = [f(a0 + i, i) for i in range(n)]
            progress.update(step='writing pattern ' + name[0])
            for i in range(n): acc.write(a0 + i, exp[i])
            acc.flush(); progress.update(step='reading back pattern ' + name[0]); got = acc.read_many(a0, n, pipe)
            for i in range(n):
                if got[i] != exp[i]:
                    cb += 1; per[name[0]] += 1; x = got[i] ^ exp[i]
                    for k in range(32):
                        if (x >> k) & 1: bitdiff[k] += 1
                    if len(first) < 12: first.append('0x%04x pattern %s wrote 0x%08x read 0x%08x xor 0x%08x' % (a0 + i, name[0], exp[i], got[i], x))
        progress.update(step='putting the original contents back')
        for i in range(n): acc.write(a0 + i, saved[i])
        acc.flush(); back = acc.read_many(a0, n, pipe); rb = sum(1 for i in range(n) if back[i] != saved[i])
        bad += cb; restore_bad += rb
        line = 'chunk %d of %d  0x%04x..0x%04x  %d wrong  restore %s  %.1f s' % (ci + 1, len(chs), a0, a0 + n - 1, cb, 'ok' if rb == 0 else '%d NOT put back' % rb, time.time() - tc)
        if ci == 0 and len(chs) > 1: line += '   (about %.0f s for all %d chunks)' % ((time.time() - tc) * len(chs), len(chs))
        say(line)
        if log: open(log, 'a').write(line + '\n')
        if stop and (cb or rb): return dict(bad=bad, alias_bad=0, restore_bad=restore_bad, chunks=len(chs), seconds=time.time() - t0, bitdiff=dict(sorted(bitdiff.items())), first=first, per=dict(per), aper={}, ok=False, stopped=True)
    if phases == 'chunks': return dict(bad=bad, alias_bad=0, restore_bad=restore_bad, chunks=len(chs), seconds=time.time() - t0, bitdiff=dict(sorted(bitdiff.items())), first=first, per=dict(per), aper={}, ok=(bad == 0 and restore_bad == 0), whole_skipped=True)
    progress.update(phase='whole', at=start)
    # whole-range pass: every chunk written with the pattern BEFORE any is read, so shared cells overwrite each other
    alias_bad = 0; aper = collections.Counter(); tg = time.time()
    saved = []; progress.update(step='reading the original contents')
    for f, n in sweep: saved.append((f, acc.read_many(f, n, pipe)))
    for name, f in (PATS[0], PATS[2]):
        progress.update(step='writing pattern ' + name[0] + ' over the whole range')
        for f0, n in sweep:
            for i in range(n): acc.write(f0 + i, f(f0 + i, i))
        acc.flush(); wrong = 0; progress.update(step='reading back pattern ' + name[0] + ' over the whole range')
        for f0, n in sweep:
            got = acc.read_many(f0, n, pipe)
            for i in range(n):
                if got[i] != f(f0 + i, i):
                    wrong += 1
                    if len(first) < 12: first.append('0x%04x whole-range pattern %s wrote 0x%08x read 0x%08x xor 0x%08x' % (f0 + i, name[0], f(f0 + i, i), got[i], f(f0 + i, i) ^ got[i]))
        alias_bad += wrong; aper[name[0]] += wrong
    progress.update(step='putting the original contents back over the whole range')
    for f0, vals in saved:
        for i, v in enumerate(vals): acc.write(f0 + i, v)
    acc.flush(); gr = 0
    for f0, vals in saved: gr += sum(1 for i, v in enumerate(acc.read_many(f0, len(vals), pipe)) if v != vals[i])
    restore_bad += gr
    line = 'whole range 0x%04x..0x%04x: patterns A and C written everywhere first, then read: %d wrong; put back: %s; %.1f s' % (start, end - 1, alias_bad, 'ok' if gr == 0 else '%d NOT put back' % gr, time.time() - tg)
    say(line)
    if log: open(log, 'a').write(line + '\n')
    return dict(bad=bad, alias_bad=alias_bad, restore_bad=restore_bad, chunks=len(chs), seconds=time.time() - t0, bitdiff=dict(sorted(bitdiff.items())), first=first, per=dict(per), aper=dict(aper), ok=(bad == 0 and alias_bad == 0 and restore_bad == 0))


def main(argv):
    ap = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    ap.add_argument('--port', default='jtag'); ap.add_argument('--start', default='0x0'); ap.add_argument('--end', default='0x10000'); ap.add_argument('--chunk', default='1024')
    ap.add_argument('--pipe', type=int, default=64); ap.add_argument('--log'); ap.add_argument('--stop', action='store_true'); ap.add_argument('--dry', action='store_true'); ap.add_argument('--skip-whole', action='store_true'); ap.add_argument('--whole-only', action='store_true')
    a = ap.parse_args(argv); s, e, c = int(a.start, 0), int(a.end, 0), int(a.chunk, 0)
    if not (0 <= s < e <= 0x10000) or c < 1: print('RESULT: refused: start and end must lie in 0 to 0x10000 (the far RAM of this build, 65,536 words) and the chunk must be 1 or more'); return 2
    if a.dry:
        for f, n in chunks(s, e, c): print('0x%04x..0x%04x  %d words' % (f, f + n - 1, n))
        print('RESULT: dry run, %d chunks, nothing written' % len(chunks(s, e, c))); return 0
    ph = 'chunks' if a.skip_whole else 'whole' if a.whole_only else 'both'; prog = {}
    try: r = run(BoardAccess(a.port), s, e, c, a.pipe, a.log, a.stop, phases=ph, progress=prog)
    except Exception as ex:
        at = prog.get('at', s); step = prog.get('step', 'starting'); whole = prog.get('phase') == 'whole'
        wrote = step.startswith(('writing', 'reading back', 'putting'))
        print('RESULT: INTERRUPTED in the %s phase at 0x%04x, while %s: %s: %s' % ('whole-range' if whole else 'chunk', at, step, type(ex).__name__, str(ex)[:200]))
        if not wrote: print('nothing had been written yet: the far RAM is as it was')
        elif whole: print('test patterns (A or C) may be in the far RAM over the whole range and the original contents were not put back: `load` the build again to write the card label; the rest of the far RAM only held data from earlier jobs')
        else: print('the chunk at 0x%04x may hold a test pattern and its original contents were not put back; chunks before it were done and put back. To go on: scale_t3_v3.py --start 0x%04x --end 0x%x --skip-whole (and --whole-only for the whole range afterwards)' % (at, at, e))
        return 3
    for l in r['first']: print('  ' + l)
    if r.get('whole_skipped'): print('(whole-range pass skipped)')
    print('words wrong by pattern (chunk phase):', r['per'] or 'none', '  (whole-range phase):', r['aper'] or 'none', '  data bits that ever differed:', r['bitdiff'] or 'none')
    print('RESULT: %s  (%d chunks, 0x%04x to 0x%04x, %.0f s; %d words wrong in the chunk patterns, %d in the whole-range pass, %d words not put back)' % ('far RAM stores and returns every pattern at every address tested, no two addresses share a cell, and it was put back' if r['ok'] else 'FAR RAM PROBLEM', r['chunks'], s, e - 1, r['seconds'], r['bad'], r['alias_bad'], r['restore_bad']))
    if r['restore_bad']: print('the card label or other far RAM content may be damaged: `load` the build again')
    return 0 if r['ok'] else 1


if __name__ == '__main__': sys.exit(main(sys.argv[1:]))
