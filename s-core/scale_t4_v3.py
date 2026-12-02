#!/usr/bin/env python3
"""scale_t4_v3.py (ledger #1765): scale_t4_v2.py (left as it is) after Alan's second card run, which also gave no result: the card still held reply bytes from a T3 run that had dropped (the "shared words" it read, 59,442 = 0xE832, were far RAM addresses). v3 opens the card through scale_link_v1.open_board, which drains such bytes and checks the answers are its own before it goes on; the block probe runs on the same link.  scale_t4_v2.py (ledger #1764): scale_t4_v1.py (left as it is) after Alan's first card run, which failed through MY fault: v1 opened a second link to the card to count the blocks while the first was still open, and the first link then read stale and shifted words (15 shared words reported, every word one place late). v2 uses ONE link for everything and prints what the card reports before it tests.  scale_t4_v1.py (ledger #1762): scale test T4 of USAGE_MANUAL_AND_SCALE_TESTS_PLAN_v1.md - the shared RAM of EVERY block, all its words.
shared_ram_check_v1.py (left as it is) tests one block; this does (1) the four patterns A B C D on each block's whole shared RAM, written and read back through the host path
(commands M and L, the same ones scblocks.py uses), and (2) an ISOLATION check: every word of every block gets a value that names its block and its index, all blocks are written,
then all are read: a word that reads another block's value means two blocks share a cell (a block select that did not take).
Writes the shared RAM of every block: run it on a card that is not about to be read for the results of a job (a job writes its own window again).
Usage (card loaded, openOCD on the path, run from s-core):
  nix shell nixpkgs#openocd --command python3 scale_t4_v3.py [--blocks N] [--words 256] [--dry]
  --blocks N   how many blocks (default: counted from the card, by the same `O k` probe as the card label); --words   words per block (default: what the card reports).  One RESULT line."""
import sys, time, argparse, collections
M32 = 0xFFFFFFFF
PATS = (('A (word = index)', lambda a, i: a & M32), ('B (one bit walks)', lambda a, i: (1 << (i % 32)) & M32),
        ('C (complement)', lambda a, i: (~a) & M32), ('D (ones / zeros)', lambda a, i: M32 if i % 2 == 0 else 0))


class _Probe:
    """the card_label_v1.CardLink interface (select / shared_put / shared_get / shared_words, with its 0.03 s pause after each) on the ONE board of this program"""
    def __init__(self, b, hs, pause=0.03): self.b, self.hs, self.pause = b, hs, pause
    def select(self, k): self.b.s.write(self.hs.cmd_O(k)); self.b.s.flush(); time.sleep(self.pause)
    def shared_put(self, w, v): self.b.shared_write(w, [v]); time.sleep(self.pause)
    def shared_get(self, w): g = self.b.shared_read(w, 1)[0]; time.sleep(self.pause); return g
    def shared_words(self): return self.b.shared_info()['shared_words']


class BoardAccess:
    """ONE link to the card, opened by scale_link_v1.open_board (stale bytes drained, answers checked, retried); the block probe uses the same board"""
    def __init__(self, port='jtag'):
        import host_sc as hs, card_label_v1 as CL, scale_link_v1 as SL
        self.hs, self.CL = hs, CL; self.b = SL.open_board(port)
    def select(self, k): self.b.s.write(self.hs.cmd_O(k)); self.b.s.flush()
    def write(self, base, words): self.b.shared_write(base, words)
    def read(self, base, n): return self.b.shared_read(base, n)
    def words(self): return self.b.shared_info()['shared_words']
    def count_blocks(self): return self.CL.probe_blocks(_Probe(self.b, self.hs))


def run(acc, blocks, words, say=print):
    bad = 0; per = collections.Counter(); bitdiff = collections.Counter(); first = []
    for blk in range(blocks):
        acc.select(blk); b0 = bad
        for name, f in PATS:
            exp = [f(i, i) for i in range(words)]; acc.write(0, exp); got = acc.read(0, words)
            for i in range(words):
                if got[i] != exp[i]:
                    bad += 1; per[(blk, name[0])] += 1; x = got[i] ^ exp[i]
                    for k in range(32):
                        if (x >> k) & 1: bitdiff[k] += 1
                    if len(first) < 12: first.append('block %d word %d pattern %s wrote 0x%08x read 0x%08x xor 0x%08x' % (blk, i, name[0], exp[i], got[i], x))
        say('block %d: %d of %d words wrong over four patterns' % (blk, bad - b0, 4 * words))
    iso = 0; ifirst = []
    for blk in range(blocks):
        acc.select(blk); acc.write(0, [(blk << 24) | i for i in range(words)])
    for blk in range(blocks):
        acc.select(blk); got = acc.read(0, words)
        for i in range(words):
            if got[i] != (blk << 24) | i:
                iso += 1
                if len(ifirst) < 8: ifirst.append('block %d word %d read 0x%08x, expected 0x%08x%s' % (blk, i, got[i], (blk << 24) | i, ('  (that is block %d word %d)' % (got[i] >> 24, got[i] & 0xFFFFFF)) if (got[i] >> 24) < blocks else ''))
    say('isolation: %d of %d words read another value than their own block\'s' % (iso, blocks * words))
    return dict(bad=bad, iso=iso, first=first + ifirst, bitdiff=dict(sorted(bitdiff.items())), per={'%d%s' % k: v for k, v in per.items()}, ok=(bad == 0 and iso == 0))


def main(argv):
    ap = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    ap.add_argument('--port', default='jtag'); ap.add_argument('--blocks', type=int); ap.add_argument('--words', type=int); ap.add_argument('--dry', action='store_true')
    a = ap.parse_args(argv)
    if a.dry: print('RESULT: dry run: would test %s blocks x %s words, four patterns each, then the isolation check; nothing written' % (a.blocks or 'all counted', a.words or 'all reported')); return 0
    acc = BoardAccess(a.port); blocks = a.blocks or acc.count_blocks(); words = a.words or acc.words()
    print('# %d blocks, %d shared words each%s' % (blocks, words, '' if (a.words or words == 256) else '   (WARNING: the shell plans with 256; the card reports %d: check this before trusting the test)' % words))
    r = run(acc, blocks, words)
    for l in r['first']: print('  ' + l)
    print('data bits that ever differed:', r['bitdiff'] or 'none')
    print('RESULT: %s  (%d blocks x %d words; %d wrong in the patterns, %d in the isolation check)' % ('every block\'s shared RAM stores and returns every pattern and no block shares a cell with another' if r['ok'] else 'SHARED RAM PROBLEM', blocks, words, r['bad'], r['iso']))
    return 0 if r['ok'] else 1


if __name__ == '__main__': sys.exit(main(sys.argv[1:]))
