#!/usr/bin/env python3
"""flow_card_v1.py (ledger #1853): blockflow_v1 on the card: a DIAMOND of four blocks with data only, no jobs.
  block 0 (a) holds a pattern;  block 1 (b) and block 2 (c) each load it;  block 3 (d) loads b's copy and c's copy side by side and saves both to far RAM.
b and c start together as soon as a is done; d starts when both are done.  The host sends only `J` and `A`.  Checks: b's and c's shared RAM hold the pattern, d's holds it twice
(read back through far RAM), the order of the finish, the time of each node.  Needs a build with at least 4 blocks.
  nix shell nixpkgs#openocd --command python3 flow_card_v1.py --build ht4s8u32n2i1024d8192j128
Options: --build NAME (needed), --words N (default 1024; at most half the shared RAM), --seed N.  Exit code 0 = all passed, 1 = a check failed, 2 = could not run."""
import sys, os, time
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); sys.path.insert(0, os.path.join(HERE, 'fpga'))
import host_sc as hs
import ram_kept_v3 as R, blockflow_v1 as F

OUT = 0x7000      # far area where block 3's two words-blocks are saved (above the hand-off areas)
SEED = 0x6000     # far area the host fills with the pattern, to put it into block 0's shared RAM

def main(argv=None, open_board=None, out=print, sleep=time.sleep, clock=time.time):
    import argparse
    ap = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    ap.add_argument('--build', required=True); ap.add_argument('--words', type=int, default=1024); ap.add_argument('--seed', type=int, default=20261208)
    a = ap.parse_args(argv); P = R.parse_build(a.build); W = a.words
    if P['blocks'] < 4: out('this build has %d blocks; the diamond needs 4' % P['blocks']); return 2
    if open_board is None:
        os.environ.setdefault('SCORE_JTAG_K', str(P['k'])); open_board = lambda: hs.Board('jtag')
    b = open_board(); c = R.Card(b, sleep=sleep); v = b.version()
    if v['version'] < 11: out('not the batch-sequencer design (board version %d)' % v['version']); return 2
    if 2 * W > min(c.shared_words(k) for k in range(4)): out('--words %d: block 3 needs room for two of them in its shared RAM' % W); return 2
    out('flow test, build %s, board version %d: diamond a(0) -> b(1), c(2) -> d(3), %d words' % (a.build, v['version'], W))
    bad = 0
    def check(name, cond, extra=''):
        nonlocal bad
        out('%-100s %s %s' % (name, 'ok' if cond else 'FAIL', extra)); bad += (not cond)
    f = F.Flow(); na, nb, nc, nd = (f.node(n, k) for k, n in enumerate('abcd'))
    f.handoff(na, nb, W); f.handoff(na, nc, W); f.handoff(nb, nd, W, dst_near=0); f.handoff(nc, nd, W, dst_near=W)
    nd.saves.append((0, OUT, 2 * W))
    pat = R.pattern(W, a.seed)
    f.write(c)
    for k in range(4): c.window(0, 1 << 16, blk=k)
    c.far_write(pat, base=SEED); c.far_write([0] * (2 * W), base=OUT)
    r0 = c.copy(1, 0, SEED, W, 0)
    if r0['err'] or r0['moved'] != W: out('could not seed block 0: copy error %d' % r0['err']); return 2
    res = f.run(c, v, sleep=sleep, clock=clock, say=out)
    check('the flow finished without error', res['ok'], str(res['error'] or ''))
    if res['ok']:
        check('a finished first and d last', res['order'][0] == 'a' and res['order'][-1] == 'd', ' '.join(res['order']))
        got = c.far_read(2 * W, base=OUT)
        check('block 3 received block 1\'s copy and block 2\'s copy of the pattern (saved at far %#x)' % OUT, got == pat + pat, '' if got == pat + pat else R.describe(*R.delta(pat + pat, got), 2 * W))
        for n, v_ in res['nodes'].items():
            out('  node %s (block %d): host start %.3f s, end %.3f s%s' % (n, v_['blk'], v_['start'], v_['end'], (', board %.3f ms' % v_['ms']) if 'ms' in v_ else ''))
        out('whole flow, host time: %.3f s (the host polls every 0.02 s)' % res['total'])
    out('RESULT: ' + ('PASS: the diamond ran with the host sending only J and A' if not bad else 'FAIL (%d)' % bad))
    return 1 if bad else 0

if __name__ == '__main__': sys.exit(main(sys.argv[1:]))
