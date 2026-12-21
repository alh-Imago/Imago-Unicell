#!/usr/bin/env python3
"""wffused_loopdiag_v1.py (ledger #2183): DIAGNOSIS of the loop card test (v15 got no answer to the first A poll). Runs the loop with 1, 2, 4, 8 words, one noise-free word set, and after each h waits 0.5 s, then asks A with a long timeout and prints what came back (nothing is raised). Stops at the first silent card. Needs a freshly loaded wfloop bitstream (a hung loop does not clear by itself). Nothing is written to any flash. usage (inside nix shell nixpkgs#openocd): python3 wffused_loopdiag_v1.py"""
import os, sys, time, random
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); sys.path.insert(0, os.path.join(HERE, '..', '..'))
import wffused_card_v15 as C
def main():
    import jtagport_v3 as jp, wfgrid_host_v3 as v3, wfgrid_host_v1 as v1, wfdet_teach_v2 as D2
    sc = jp.FastOpenOcdScanner('jtag'); js2 = jp.JtagSerial('jtag', timeout=2, scanner=C.View(sc, C.IR_USER2))
    for _ in range(3):
        time.sleep(0.3); js2.reset_input_buffer(); js2.write(b'V'); js2.flush(); r = js2.read(5)
        if len(r) == 5 and r[0:1] == b'V': break
    else: print('no V answer', r); return 1
    card = v3.Card(C.PortLike(js2)); v1.show_id(card)
    def ask(cmd, n, t):
        card.p.write(cmd); return card.p.read(n, t)
    ent = C.ent; SRC, DIN, DOUT, ANS = C.SRC, C.DIN, C.DOUT, C.ANS
    card.w(0xC0, 0x1f); card.w(0xC1, 0); card.w(0x34, ent(SRC, 2, DIN, 1, 0)); card.w(0x35, ent(DOUT, 2, ANS, 1, 0))
    for sel, sk in C.RSNK.items():
        for i, w in enumerate((ent(DOUT, 2, sk, 1, 0), 0, 0)): card.w(0x20 + 4 * sel + i, w)
    rnd = random.Random(1)
    for n in (1, 2, 4, 8):
        words = [D2.window_word(D2.sample(D2.PAT_A, i % 3, 0.0, rnd), rnd) for i in range(n)]
        r = ask(b"U" + n.to_bytes(2, 'big') + b''.join(x.to_bytes(4, 'big') for x in words), 3, 5.0); print('n=%d U reply %r' % (n, r))
        r = ask(b"h" + n.to_bytes(2, 'big'), 2, 5.0); print('n=%d h reply %r' % (n, r))
        time.sleep(0.5)
        r = ask(b"A", 10, 3.0); print('n=%d A reply %r' % (n, r))
        if len(r) != 10: print('card silent after the loop: stop. Reload the bitstream before another try.'); return 1
        ys = ask(b"Y" + (2 * n).to_bytes(2, 'big'), 1 + 8 * n, 5.0); print('n=%d Y %s' % (n, [hex(int.from_bytes(ys[1 + 4 * i:5 + 4 * i], 'big')) for i in range(2 * n)] if len(ys) == 1 + 8 * n else ys))
    return 0
if __name__ == '__main__': sys.exit(main())
