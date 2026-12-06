#!/usr/bin/env python3
"""ram_kept_v3.py (ledger #1852): ram_kept_v2.py (left as it was) with the copy window `D` set again for every block before each shared-RAM snapshot.  Why: on the card (#1852 paste) events 1 to 4 ran clean, then after the small run the snapshot stopped with "shared -> far copy for block 0: error 1": the run (the shell) leaves the copy window of each block set for its own plan area, so the snapshot copy to the scratch area at the top of far RAM was outside it.  v2 set the windows once, at the start.
 (ledger #1851): ram_kept_v1.py (left as it was) with the copy window `D` set for EACH block (the bridge keeps one window a block, host_bridge_v11; v1 set it for block 0 only, so its shared-RAM part stopped with "far -> shared copy for block 1: error 1", #1850).  Nothing else changed.
ram_kept_v1.py (ledger #1849): is the card's RAM KEPT between runs?  Two memories, tested the same way:
  FAR RAM (the whole of it, 65,536 words on the block-RAM card, written and read by the host with `w` / `r`) and
  SHARED RAM of each block (`d8192` = 8,192 words a block), which the host can only reach through the copy engine (`F`), so a pattern is put into it from far RAM and read back through far RAM.
It writes a random pattern, checks it reads back, and then, after each EVENT, reads everything again and prints what CHANGED since the step before (as ranges of addresses):
  1 nothing (a second read straight away: the baseline for the reading itself)   2 a wait (default 5 s)   3 a reset (`R`) of every block   4 a new link session (close and reopen the board)
  5 a SMALL shell run (4 CRC jobs of 100 words)   6 a BIG shell run (50 CRC jobs of 1,000 words, the size of a manual CRC round)
Also: whether the blocks see ONE far RAM (a word written with block 0 selected is read with block 1 selected), which the planner assumes.
What is expected (the bridge notes say far RAM survives `R`; a run overwrites the areas of its plan from far word 0x2000 up) is printed next to the result, but the script does not call anything a failure except a pattern that does not read back, and says plainly what changed.  It only writes far RAM and shared RAM (and starts shell runs, which do the same); nothing in the design is changed.  A run needs the card with the build loaded and `nix shell nixpkgs#openocd`:
  nix shell nixpkgs#openocd --command python3 ram_kept_v3.py --build ht4s8u32n2i1024d8192j128
Options: --build NAME (needed; sets blocks from the name, the scan window from j<K>, shared words from d<N>), --far-words N (default 65536), --wait S (default 5), --no-shared, --no-runs (skip events 5 and 6), --seed N.  Takes about 3 minutes.  Exit code 0 = the pattern read back and the report was made, 2 = it did not read back (the far RAM is smaller than --far-words, or something is wrong with the link)."""
import sys, os, re, time, random, struct, importlib
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import host_sc as hs, sdt_host as H

def parse_build(name):
    m = re.match(r'^h[a-z](\d+)s\d+', name)
    nb = int(m.group(1)) if m else 1
    d = re.search(r'd(\d+)', name); j = re.search(r'j(\d+)', name)
    return dict(blocks=nb, dsh=int(d.group(1)) if d else 256, k=int(j.group(1)) if j else 32)

def ranges(addrs):
    """sorted addresses -> list of (first, last) of consecutive runs"""
    out = []
    for a in addrs:
        if out and a == out[-1][1] + 1: out[-1][1] = a
        else: out.append([a, a])
    return [tuple(r) for r in out]

def delta(old, new, base=0):
    """-> (count, ranges, first (address, was, now)) of the words that differ"""
    bad = [i for i in range(min(len(old), len(new))) if old[i] != new[i]]
    first = (base + bad[0], old[bad[0]], new[bad[0]]) if bad else None
    return len(bad), ranges(base + i for i in bad), first

def describe(n, rng, first, total):
    if not n: return 'all %d words unchanged' % total
    shown = ', '.join('%#x-%#x' % r if r[0] != r[1] else '%#x' % r[0] for r in rng[:6]) + (' (and %d more ranges)' % (len(rng) - 6) if len(rng) > 6 else '')
    return '%d of %d words changed, in %d range%s: %s; first: %#x was %#010x now %#010x' % (n, total, len(rng), '' if len(rng) == 1 else 's', shown, first[0], first[1], first[2])

class Card:
    """the commands this test needs, over a board object (host_sc.Board or a stand-in) -- all far RAM and copy-engine commands are the bridge's own"""
    def __init__(self, b, sleep=time.sleep): self.b = b; self.sleep = sleep; self.blk = None
    def put(self, c): self.b.s.write(c); self.b.s.flush()
    def select(self, blk):
        if self.blk != blk: self.put(hs.cmd_O(blk)); self.blk = blk
    def far_write(self, words, base=0, blk=0, every=2000):
        self.select(blk)
        for i, w in enumerate(words):
            self.b.s.write(H.c_w(base + i, w))
            if (i + 1) % every == 0: self.b.s.flush()
        self.b.s.flush()
    def far_read(self, n, base=0, blk=0, chunk=200):
        self.select(blk); out = []
        for i in range(0, n, chunk):
            part = range(base + i, base + min(n, i + chunk))
            for a in part: self.b.s.write(H.c_r(a))
            self.b.s.flush(); data = self.b._rd(4 * len(part))
            out += [H.dec_r(data[4 * j:4 * j + 4]) for j in range(len(part))]
        return out
    def reset(self, blk, wait=0.2): self.select(blk); self.put(hs.cmd_R()); self.sleep(wait)
    def status(self): self.put(H.c_N()); return H.dec_N(self.b._rd(12))
    def copy(self, dir_, near, far, count, blk, timeout=10.0):
        self.select(blk); self.put(H.c_F(dir_, near, far, count)); t0 = time.time(); self.sleep(0.01)
        while True:
            n = self.status()
            if n['done'] and not n['busy']: return n
            if time.time() - t0 > timeout: raise IOError('a copy did not finish in %g s' % timeout)
            self.sleep(0.01)
    def window(self, base, length, blk=0): self.select(blk); self.put(H.c_D(base, length))
    def shared_words(self, blk=0):
        self.select(blk); self.put(hs.cmd_Z()); return hs.dec_Z(self.b._rd(4))['shared_words']

def pattern(n, seed): rnd = random.Random(seed); return [rnd.getrandbits(32) for _ in range(n)]

def main(argv=None, open_board=None, run_jobs=None, out=print, sleep=time.sleep):
    import argparse
    ap = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    ap.add_argument('--build', required=True); ap.add_argument('--far-words', type=int, default=65536); ap.add_argument('--wait', type=float, default=5.0)
    ap.add_argument('--no-shared', action='store_true'); ap.add_argument('--no-runs', action='store_true'); ap.add_argument('--seed', type=int, default=20261206)
    a = ap.parse_args(argv); P = parse_build(a.build); NB = P['blocks']; N = a.far_words
    if open_board is None:
        os.environ.setdefault('SCORE_JTAG_K', str(P['k']))
        open_board = lambda: hs.Board('jtag')
    if run_jobs is None: run_jobs = make_shell_runner(a.build, NB)
    state = dict(card=Card(open_board(), sleep=sleep))
    def reopen():
        try: state['card'].b.s.close()
        except Exception: pass
        state['card'] = Card(open_board(), sleep=sleep)
    out('RAM kept test, build %s: %d blocks, far RAM %d words, shared RAM %d words a block, scan window %d' % (a.build, NB, N, P['dsh'], P['k']))
    c = state['card']; seed = a.seed
    pat = pattern(N, seed)
    out('writing the pattern into the whole far RAM ...'); t0 = time.time(); c.far_write(pat); out('  written in %.1f s' % (time.time() - t0))
    cur = c.far_read(N); n, rng, first = delta(pat, cur)
    if n:
        out('THE PATTERN DID NOT READ BACK: ' + describe(n, rng, first, N))
        out('so the far RAM is smaller than %d words (the same words coming back from another address) or the link is losing bytes; nothing below means anything.  Try --far-words 32768 or 16384.' % N); return 2
    out('the pattern reads back exactly (all %d words).' % N)
    # does one far RAM serve every block?
    if NB > 1:
        probe = c.far_read(64, base=0, blk=1); same = probe == pat[:64]
        out('one far RAM for all blocks: %s (the first 64 words read with block 1 selected %s the ones written with block 0 selected)' % ('YES' if same else 'NO', 'equal' if same else 'DIFFER from'))
    shared_ok = not a.no_shared; dsh = P['dsh']; sh_cur = {}
    if shared_ok:
        try:
            have = [c.shared_words(k) for k in range(NB)]
            if any(h != dsh for h in have): out('note: the blocks report %s shared words, the build name says %d; using the reported size' % (have, dsh)); dsh = min(have)
            scratch = N - dsh; assert scratch >= NB * dsh, 'far RAM too small for %d blocks x %d shared words plus a scratch area' % (NB, dsh)
            for k in range(NB): c.window(0, N, blk=k)               # one copy window a block
            for k in range(NB):
                r = c.copy(1, 0, k * dsh, dsh, k)
                if r['err'] or r['moved'] != dsh: raise IOError('far -> shared copy for block %d: error %d, %d words moved' % (k, r['err'], r['moved']))
            out('shared RAM of every block loaded from far RAM (block k from far words %d*k ...), baseline taken.' % dsh)
            sh_cur = shared_snapshot(state['card'], NB, dsh, scratch, cur)
        except Exception as e:
            out('the shared-RAM part is skipped: %s: %s' % (type(e).__name__, e)); shared_ok = False
    def check(label, expect):
        nonlocal cur, sh_cur
        c = state['card']; new = c.far_read(N); n, rng, first = delta(cur, new); cur = new
        out('%-34s far RAM: %s' % (label, describe(n, rng, first, N)))
        if expect: out('%-34s   expected: %s' % ('', expect))
        if shared_ok:
            snap = shared_snapshot(c, NB, dsh, N - dsh, cur)
            for k in range(NB):
                n2, r2, f2 = delta(sh_cur[k], snap[k]); out('%-34s shared RAM block %d: %s' % ('', k, describe(n2, r2, f2, dsh)))
            sh_cur = snap
    events = [('1 nothing (read again)', lambda: None, 'nothing changes'),
              ('2 wait %g s' % a.wait, lambda: sleep(a.wait), 'nothing changes'),
              ('3 R on every block', lambda: [state['card'].reset(k) for k in range(NB)], 'far RAM survives R (host_bridge_v11 notes); shared RAM: not stated')]
    ev4 = ('4 new link session', reopen, 'nothing changes')
    events.append(ev4)
    if not a.no_runs:
        def do_run(kind):
            try: state['card'].b.s.close()
            except Exception: pass
            run_jobs(kind); state['card'] = Card(open_board(), sleep=sleep)
        events += [('5 small run (4 jobs x 100 words)', lambda: do_run('small'), 'the plan area from far word 0x2000 is overwritten, everything below it kept'),
                   ('6 big run (50 jobs x 1000 words)', lambda: do_run('big'), 'a larger plan area from 0x2000 is overwritten, everything below it kept')]
    for label, fn, expect in events:
        fn(); check(label, expect)
    n, rng, first = delta(pat, cur); out('-' * 100)
    out('whole test, far RAM against the pattern written first: ' + describe(n, rng, first, N))
    out('Reading the report: words changed by a RUN inside its plan area are normal; changes outside the plan area, or by events 1 to 4, would mean the RAM is not kept.'); return 0

def shared_snapshot(c, NB, dsh, scratch, far_cur):
    """copy each block's shared RAM into far words [scratch, scratch+dsh), read it, and put far RAM's own contents there back -> {block: words}"""
    snap = {}
    for k in range(NB): c.window(0, scratch + dsh, blk=k)       # a run leaves its own window set; make it the whole far RAM again
    for k in range(NB):
        r = c.copy(0, 0, scratch, dsh, k)
        if r['err'] or r['moved'] != dsh: raise IOError('shared -> far copy for block %d: error %d, %d words moved' % (k, r['err'], r['moved']))
        snap[k] = c.far_read(dsh, base=scratch)
    c.far_write(far_cur[scratch:scratch + dsh], base=scratch)
    return snap

def make_shell_runner(build, nb):
    """-> run_jobs(kind): a small or big CRC run through the shell (score_shell_v46), the way crc_files_v3 does it, then the link is released"""
    def run_jobs(kind):
        import scale_t1_t2_v5 as T
        rig = T.Rig(shell_module=importlib.import_module('score_shell_v46'), build=build, blocks=nb, say=lambda *x: None)
        try:
            for l in ('use ' + build, 'set blocks %d' % nb, 'set lw 0'):
                o, e, _ = rig.do(l)
                if e: raise RuntimeError('%r failed: %s' % (l, o.strip()[-300:]))
            njobs, words = (4, 100) if kind == 'small' else (50, 1000); rnd = random.Random(7)
            rig.do('clear')
            for _ in range(njobs):
                o, e, _ = rig.do('add crc32 ' + ' '.join(str(rnd.getrandbits(32)) for _ in range(words)))
                if e: raise RuntimeError('add failed: %s' % o.strip()[-300:])
            text, errs, _ = rig.do('run')
            if not re.search(r'(\d+) of (\d+) jobs correct', text): raise RuntimeError('the run did not answer: ' + text.strip()[-500:])
        finally:
            try: rig.release_link(wait=0)
            except Exception: pass
    return run_jobs

if __name__ == '__main__': sys.exit(main())
