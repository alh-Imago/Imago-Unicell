#!/usr/bin/env python3
"""handoff_v1.py (ledger #1852): can one block hand data to ANOTHER block with the host carrying only commands, not the data?
The design has no direct path from a block to another block's shared RAM (each block has its own shared RAM and copy engine; the only common memory is the
far RAM).  So a hand-off is two copies through far RAM, each done by a block's own batch sequencer (`J`):
  forward  : block 0 script  SAVE (shared -> far B)         then block 1 script  LOAD_DATA (far B -> shared)  then  SAVE (shared -> far C)
  back     : block 1 holds the data; block 0 script  LOAD_DATA (far C -> shared)  then  SAVE (shared -> far D)
The host only (1) puts a pattern into block 0's shared RAM and a different "poison" pattern into block 1's (through far RAM and the copy engine, as ram_kept_v2 does),
(2) writes the three small scripts into far RAM, (3) sends `J` to a block and polls `A` until it says done, and (4) reads the far areas back to compare.  The data
between the blocks never goes over the JTAG link.  No job is run: this tests the PATH (shared RAM -> far RAM -> another block's shared RAM), not a computation.
Checks: far B equals the pattern; far C (what block 1 holds after its LOAD_DATA) equals the pattern; far D (what block 0 holds after the way back) equals the pattern;
block 1's poison and block 0's poison are really gone (the LOAD_DATA did the work).  The sequencer's error code, step count and board clocks are printed (clocks
only on board version 12 or newer), and so is the host's own time for each hop, which is mostly the polling.
  nix shell nixpkgs#openocd --command python3 handoff_v1.py --build ht4s8u32n2i1024d8192j128
Options: --build NAME (needed), --words N (words handed over, default 1024; at most the shared RAM size), --rounds N (repeat the forward + back pair N times, default 1, for a timing),
--seed N.  Needs board version 11 or newer (the batch sequencer) and at least 2 blocks.  Exit code 0 = every check passed, 1 = a check failed, 2 = the test could not run."""
import sys, os, time
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); sys.path.insert(0, os.path.join(HERE, 'fpga'))
import host_sc as hs, sdt_host as H, batch as B
import ram_kept_v2 as R
from scbatch_v3 import c_J, dec_A, a_len, SEQ_ERR

CLK_HZ = 50_000_000                  # the Kintex card clock (scbatch.run uses the same figure for a jtag port)
S0, S1, S2 = 0x0100, 0x0140, 0x0180  # far addresses of the scripts (below the planner's area from 0x2000)
SRC, POISON0, POISON1 = 0x4000, 0x5000, 0x6000   # far areas the host fills: the pattern, and the poison for each block's shared RAM
FB, FC, FD = 0x8000, 0x9000, 0xA000              # far areas the sequencer fills

class Seq:
    """start the selected block's sequencer and wait for it"""
    def __init__(self, card, version, sleep=time.sleep, clock=time.time):
        self.c, self.v, self.sleep, self.clock = card, version, sleep, clock
    def run(self, blk, at, limit=30.0):
        c = self.c; c.select(blk); t0 = self.clock(); c.put(c_J(at)); self.sleep(0.02)
        while True:
            c.put(b'A'); a = dec_A(c.b._rd(a_len(self.v)))
            if a['done'] and not a['busy']: a['secs'] = self.clock() - t0; return a
            if self.clock() - t0 > limit: a['secs'] = limit; a['timeout'] = True; return a
            self.sleep(0.02)

def describe_run(label, a):
    s = '%s: error %d (%s), %d steps, tag %#x, host time %.3f s' % (label, a['err'], SEQ_ERR.get(a['err'], '?'), a['steps'], a['tag'], a['secs'])
    if 'clk' in a: s += ', board %d clocks = %.3f ms (copying %d)' % (a['clk'], 1000.0 * a['clk'] / CLK_HZ, a['clk_copy'])
    if a.get('timeout'): s += '  TIMED OUT'
    return s

def main(argv=None, open_board=None, out=print, sleep=time.sleep, clock=time.time):
    import argparse
    ap = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    ap.add_argument('--build', required=True); ap.add_argument('--words', type=int, default=1024); ap.add_argument('--rounds', type=int, default=1)
    ap.add_argument('--seed', type=int, default=20261207)
    a = ap.parse_args(argv); P = R.parse_build(a.build); NB = P['blocks']; W = a.words
    if NB < 2: out('this build has %d block; a hand-off needs two' % NB); return 2
    if open_board is None:
        os.environ.setdefault('SCORE_JTAG_K', str(P['k'])); open_board = lambda: hs.Board('jtag')
    b = open_board(); c = R.Card(b, sleep=sleep); v = b.version()
    out('hand-off test, build %s: %d blocks, board version %d, %d words handed over, %d round%s' % (a.build, NB, v['version'], W, a.rounds, '' if a.rounds == 1 else 's'))
    if v['version'] < 11: out('not the batch-sequencer design (need board version 11 or newer)'); return 2
    try: dsh = min(c.shared_words(k) for k in range(2))
    except Exception: dsh = P['dsh']
    if W > dsh or W > 0xFFFF: out('--words %d is more than the shared RAM (%d words)' % (W, dsh)); return 2
    bad = 0
    def check(name, cond, extra=''):
        nonlocal bad
        out('%-100s %s %s' % (name, 'ok' if cond else 'FAIL', extra)); bad += (not cond)
    seq = Seq(c, v['version'], sleep=sleep, clock=clock)
    pat = R.pattern(W, a.seed); poi0 = R.pattern(W, a.seed + 1); poi1 = R.pattern(W, a.seed + 2)
    # scripts: block 0 saves; block 1 loads and saves on; block 0 loads (the way back) and saves on
    s0 = B.Script().save(0, FB, W).end(0x11); s1 = B.Script().load_data(0, FB, W).save(0, FC, W).end(0x22); s2 = B.Script().load_data(0, FC, W).save(0, FD, W).end(0x33)
    for k in range(2): c.window(0, 1 << 16, blk=k)                           # one copy window a block (the bridge keeps one each)
    for at, words in ((S0, s0.words()), (S1, s1.words()), (S2, s2.words()), (SRC, pat), (POISON0, poi0), (POISON1, poi1)): c.far_write(words, base=at)
    zero = [0] * W
    for at in (FB, FC, FD): c.far_write(zero, base=at)                      # so a wrong "equal" cannot come from an old value
    rs = []
    for rnd in range(a.rounds):
        # start state: block 0 holds the pattern, block 1 the poison
        for blk, at in ((0, SRC), (1, POISON1)):
            r = c.copy(1, 0, at, W, blk)
            if r['err'] or r['moved'] != W: out('could not seed block %d: copy error %d, %d words' % (blk, r['err'], r['moved'])); return 2
        if rnd == 0: check('block 1 starts with something else (the poison, not the pattern)', poi1 != pat and c.far_read(1, base=POISON1)[0] == poi1[0])
        r0 = seq.run(0, S0); out(describe_run('round %d  block 0 SAVE   ' % (rnd + 1), r0))
        r1 = seq.run(1, S1); out(describe_run('round %d  block 1 LOAD+SAVE' % (rnd + 1), r1))
        # the way back needs block 0 to hold something else first, so the LOAD_DATA has work to do
        r = c.copy(1, 0, POISON0, W, 0)
        if r['err'] or r['moved'] != W: out('could not poison block 0: copy error %d' % r['err']); return 2
        r2 = seq.run(0, S2); out(describe_run('round %d  block 0 LOAD+SAVE' % (rnd + 1), r2))
        rs.append((r0, r1, r2))
        for lab, x, tag in (('block 0 SAVE', r0, 0x11), ('block 1 LOAD+SAVE', r1, 0x22), ('block 0 LOAD+SAVE (way back)', r2, 0x33)):
            check('round %d: %s finished, error 0, tag %#x' % (rnd + 1, lab, tag), not x.get('timeout') and x['err'] == 0 and x['tag'] == tag, 'error %d tag %#x steps %d' % (x['err'], x['tag'], x['steps']))
        if rnd == 0 or rnd == a.rounds - 1:
            gb, gc, gd = (c.far_read(W, base=at) for at in (FB, FC, FD))
            check('round %d: far B (block 0\'s shared RAM, saved by block 0) equals the pattern' % (rnd + 1), gb == pat, '' if gb == pat else R.describe(*R.delta(pat, gb), W))
            check('round %d: far C (block 1\'s shared RAM after its LOAD_DATA) equals the pattern, so block 1 received it' % (rnd + 1), gc == pat, '' if gc == pat else R.describe(*R.delta(pat, gc), W))
            check('round %d: far D (block 0 again, after the way back) equals the pattern, and is not block 0\'s poison' % (rnd + 1), gd == pat and gd != poi0, '' if gd == pat else R.describe(*R.delta(pat, gd), W))
    sec = [x[0]['secs'] + x[1]['secs'] for x in rs]
    out('forward hand-off (block 0 SAVE + block 1 LOAD and SAVE), host time: ' + ', '.join('%.3f s' % s for s in sec) + ' (the host polls every 0.02 s, so this is an upper bound)')
    if 'clk' in rs[0][0]:
        for lab, i in (('block 0 SAVE', 0), ('block 1 LOAD+SAVE', 1), ('block 0 LOAD+SAVE', 2)):
            ms = [1000.0 * x[i]['clk'] / CLK_HZ for x in rs]; out('on the board, %-20s %s ms for %d words' % (lab, ', '.join('%.3f' % m for m in ms), W))
    out('RESULT: ' + ('PASS: block 1 received block 0\'s data and block 0 received it back, both through far RAM, the host sent only J and A' if not bad else 'FAIL (%d)' % bad))
    return 1 if bad else 0

if __name__ == '__main__': sys.exit(main(sys.argv[1:]))
