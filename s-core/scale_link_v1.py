#!/usr/bin/env python3
"""scale_link_v1.py (ledger #1765): how the scale tests (scale_t3_v3.py, scale_t4_v3.py) open the card.  Two things the first card runs of #1764 showed:
(1) a run that ended in the middle of a pipelined read (the JTAG link dropped) leaves reply bytes behind in the card's output queue; `Board.flush_input()` only runs four scans
    (jtagport.reset_input_buffer), so the next program read those stale words as if they were its own answers (T4: 59,442 "shared words", every word wrong, the values read were
    far RAM addresses left by the T3 run).  `drain` keeps scanning until nothing more comes for 30 scans in a row, drops what came, and `open_board` then checks that a version read answers
    `SC` twice, so the program only goes on when what it reads is its own answer.
(2) a program started straight after another one ended can find the JTAG adapter not ready (`drscan ... execute failed`; #1722, #1741 to #1745): `open_board` closes the failed link and tries again
    after 2 s, up to 4 tries, as the shell's link check does (#1744).
Uses host_sc.Board (the JTAG user register through OpenOCD); no card is needed to import it."""
import time


def drain(b, quiet=30, limit=6000):
    """read and drop everything the card still has queued for us; -> number of bytes dropped"""
    s, still, dropped, n = b.s, 0, 0, 0
    while still < quiet and n < limit:
        before = len(s.rxq); s.exchange(); n += 1
        got = len(s.rxq) - before
        if got: dropped += got; still = 0
        else: still += 1
    s.rxq.clear(); return dropped


def open_board(port='jtag', tries=4, wait=2.0, say=print):
    """-> a host_sc.Board whose input is empty and whose version read answers twice the same; raises the last error after `tries`"""
    import host_sc as hs
    last = None
    for t in range(1, tries + 1):
        b = None
        try:
            b = hs.Board(port); n = drain(b)
            v1 = b.version(); v2 = b.version()
            if v1 != v2: raise IOError('two version reads gave different answers: %r and %r' % (v1, v2))
            if n: say('# dropped %d stale byte(s) that an earlier run left in the card\'s output queue' % n)
            return b
        except Exception as e:
            last = e
            say('# the link to the card did not come up cleanly (try %d of %d): %s: %s%s' % (t, tries, type(e).__name__, str(e)[:160], '; waiting %.0f s and trying again' % wait if t < tries else ''))
            try:
                if b is not None: b.s.close()
            except Exception: pass
            if t < tries: time.sleep(wait)
    raise last
