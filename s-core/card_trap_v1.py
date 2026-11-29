#!/usr/bin/env python3
"""card_trap_v1.py - read the TRAP CAUSE of the jobs on the card (ledger #1619).

Why: a job that traps just stops ('status 0 n_out 0'); the card keeps the cause and address of the trap per job (the `E tid` host command, board version 9 and up, reply
5 bytes: cause, address) but no shell tool asked for it.  This asks for it: for each block 0..BLOCKS-1 it selects the block (`O k`) and asks `E tid` for tid 0..TIDS-1, and
prints one line for every job whose cause is not 0.  The job number (tid) is NUMBERED WITHIN THE BLOCK, from 0 (measured on the card, ledger #1620: with 8 blocks of one job each, every trap showed up as tid 0 of its block; the `run` plan line 'block 3: 1 jobs (3)' shows the global index, not the tid).
The cause is kept until the job id is used again or the block is reset, so run it right after the run you want to look at.

Usage (card loaded, openOCD on the path), from s-core:
  nix shell nixpkgs#openocd --command python3 card_trap_v1.py [BLOCKS [TIDS]]        defaults 1 and 16
Output lines (the shell reads these):  TRAP block=K tid=T cause=C why=... addr=0x....   then   TRAPS found=N scanned=B x T
Causes 1 to 5 are from host_bridge_v13.v; 6 and 7 are the misalignment traps of sc_sys_v29 (ledger #1608), read from RTL, NOT yet seen on a card."""
import sys, time, os

CAUSES = {0: 'none', 1: 'code region (fetch outside the class code window)', 2: 'private data limit or bad device access', 3: 'shared window (access past its end)',
          4: 'shared access with no window', 5: 'other core trap', 6: 'misaligned halfword load or store (sc_sys_v29)', 7: 'byte or halfword load of the device window (sc_sys_v28 and later)'}

def scan(link, blocks=1, tids=16, pause=0.02):
    """-> list of dict(block, tid, cause, why, addr) for every job with a cause other than 0.  link: select(k), trap(tid) -> (cause, addr)"""
    found = []
    for k in range(blocks):
        link.select(k)
        for t in range(tids):
            c, a = link.trap(t)
            if c: found.append(dict(block=k, tid=t, cause=c, why=CAUSES.get(c, '?'), addr=a))
            if pause: time.sleep(pause)
    return found

class CardLink:
    """the real card, through the same JTAG serial port the other card tools use"""
    def __init__(self, port='jtag'):
        import host_sc as hs
        self.hs = hs; self.b = hs.Board(port)
    def select(self, k): self.b.s.write(self.hs.cmd_O(k)); self.b.s.flush(); time.sleep(0.03)
    def trap(self, tid): d = self.b.trap_info(tid); return d['cause'], d['addr']

def lines(found, blocks, tids):
    out = ['TRAP block=%d tid=%d cause=%d why=%s addr=0x%08x' % (f['block'], f['tid'], f['cause'], f['why'].replace(' ', '_'), f['addr']) for f in found]
    out.append('TRAPS found=%d scanned=%dx%d' % (len(found), blocks, tids)); return out

def main(argv=None, link=None):
    a = list(sys.argv[1:] if argv is None else argv)
    if a and a[0] in ('-h', '--help'): print(__doc__); return 2
    try: blocks = int(a[0], 0) if a else 1; tids = int(a[1], 0) if len(a) > 1 else 16
    except ValueError: print(__doc__); return 2
    link = link or CardLink(os.environ.get('SCORE_LINK_PORT') or 'jtag')      # ledger #1631: the shell sets SCORE_LINK_PORT for a card on a serial port (the Tang)
    for ln in lines(scan(link, blocks, tids), blocks, tids): print(ln)
    return 0

if __name__ == '__main__': sys.exit(main())
