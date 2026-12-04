#!/usr/bin/env python3
"""card_usage_v2.py (ledger #1813) - card_usage_v1.py (left as proven) plus the dispatcher's launch_err counter, block by block.  A launch whose fit/alignment check fails is still carried out by sc_sys (it only counts), and nothing read that counter; a non-zero value is printed as a LAUNCHERR line.

card_usage_v1 text follows.  - read WHICH SLICES A RUN HELD, from the card (ledger #1686).

Why: with fusion, a task of width 2**lw is given a group of 2**lw aligned slices (sc_sys_v29: the dispatcher reserves them and a fusion unit stands in for the
leader's core, ledger #1681).  Nothing showed the size of the group or how many single slices were left.  The card keeps, for every slice, the number of clocks it
was marked busy since the block's reset (the `U` host command, board version 9 and up; a `run` resets each block first), and a status snapshot (`T`: which slices
are allocated now, which lead a task, how many tasks wait).  This asks for both, block by block (`O k` selects the block), and prints one line per block.

READ THE NUMBERS FOR WHAT THEY ARE: `busy` counts clocks in which the dispatcher had the slice marked busy.  A slice held for a fused group counts as busy, whether
or not it does any work of its own, so equal counts on 16 slices mean 'a group of 16 was held', not 'sixteen cores computed'.  After the run is over `T` shows an idle
board (allocated 0); run this right after the run you want to look at.

Usage (card loaded), from s-core:   python3 card_usage_v1.py [BLOCKS]        default 1
Output lines (the shell reads these):
  USAGE block=K slices=S cycles=C allocated=A running=R waiting=W busy=b0,b1,...
  LAUNCHERR block=K launch_err=N   (one per block, when the card answers C; N is the count since the block's reset: it should be 0)
  USAGES blocks=B"""
import sys, time, os

def read(link, blocks=1):
    """-> list of dict(block, slices, cycles, allocated, running, waiting, busy[list]).  link: select(k), status() -> dict (host_sc.dec_T), usage() -> dict (host_sc.dec_U)"""
    out = []
    for k in range(blocks):
        link.select(k)
        st = link.status(); us = link.usage()
        try: lerr = link.counters()['launch_err']
        except Exception: lerr = None                                    # a link without the C command: not shown rather than guessed
        out.append(dict(launch_err=lerr, block=k, slices=len(us['busy']), cycles=us['cyc'], allocated=st['allocated'], running=st['running'],
                        waiting=st['waiting_critical'] + st['waiting_bulk'], busy=list(us['busy'])))
    return out

class CardLink:
    """the real card, through the same JTAG serial port the other card tools use"""
    def __init__(self, port='jtag'):
        import host_sc as hs
        self.hs = hs; self.b = hs.Board(port)
    def select(self, k): self.b.s.write(self.hs.cmd_O(k)); self.b.s.flush(); time.sleep(0.03)
    def status(self): return self.b.status()
    def usage(self): return self.b.usage()
    def counters(self): return self.b.counters()

def lines(rows):
    out = ['USAGE block=%d slices=%d cycles=%d allocated=%d running=%d waiting=%d busy=%s' % (r['block'], r['slices'], r['cycles'], r['allocated'], r['running'], r['waiting'], ','.join(str(x) for x in r['busy'])) for r in rows]
    for r in rows:
        if r.get('launch_err') is not None: out.append('LAUNCHERR block=%d launch_err=%d' % (r['block'], r['launch_err']))
    out.append('USAGES blocks=%d' % len(rows)); return out

def main(argv=None, link=None):
    a = list(sys.argv[1:] if argv is None else argv)
    if a and a[0] in ('-h', '--help'): print(__doc__); return 2
    try: blocks = int(a[0], 0) if a else 1
    except ValueError: print(__doc__); return 2
    link = link or CardLink(os.environ.get('SCORE_LINK_PORT') or 'jtag')
    for ln in lines(read(link, blocks)): print(ln)
    return 0

if __name__ == '__main__': sys.exit(main())
