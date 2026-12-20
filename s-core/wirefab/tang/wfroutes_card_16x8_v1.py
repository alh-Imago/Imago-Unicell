# wfroutes_card_16x8_v1.py (ledger #2128): wfroutes_card_v1.py (left as is) for the 16 x 8 plugboard (cell map and sink IDs from wfhold_card_16x8_v1.py).
#!/usr/bin/env python3
"""wfroutes_card_v1.py (ledger #2086): the 8 runs of wfroutes_v1.py (route table, RTL simulation on 6 x 4) on the 16 x 4 plugboard card build (gen_grid_v28 --routes). Cells mapped like wfhold_card_v1.py: sources 0, 3, 6 -> 0, 2, 4; sinks 8, 19, 22 (IDs 5, 3, 9) -> 49, 55, 59. After each run the host sends T and compares the table (route -> source, sink, held) and the refused-resend bit (Q status bit 5) with what the run must give. The whole sequence is run --rounds times (default 3).
  python3 wfroutes_card_v1.py PORT [--rounds 3]     on the card
  python3 wfroutes_card_v1.py --sim                  the 6 x 4 simulation of the same runs
Results are appended to wfroutes_card_results.txt."""
import os, sys, datetime
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import wfroutes_v1 as rt, wfhold_card_16x8_v1 as hc
W, H = 16, 8
CM = hc.CM; SINKS = hc.SINKS; SRCS = hc.SRCS
def writes(words, script, rd, base):
    ws = [(0x40 + c, ((0x100 | SINKS[c]) << 16) if c in SINKS else 0) for c in range(W * H)]
    ws += [(0x80 + k, (words[k][0] | (words[k][1] << 31)) if k in words else 0) for k in SRCS]
    ws += [(0xC0, rt.h.SLEN | (base << 16) | (rd << 24))] + [(i, hc.remap_entry(e)) for i, e in enumerate(script)]
    return ws
def table(r):
    t = {}
    for i in range(8):
        f, s, k = r[1 + 3 * i:4 + 3 * i]
        if f & 128: t[i] = (s, k, (f >> 6) & 1)
    return t
def main():
    a = sys.argv[1:]
    if '--sim' in a: rt.main()
    rounds = int(a[a.index('--rounds') + 1]) if '--rounds' in a else 3
    import wfgrid_host_v1 as v1, wfgrid_host_v3 as v3
    port = next((x for x in a if not x.startswith('--') and not x.isdigit()), '/dev/ttyUSB1'); card = v3.Card(v1.Port(port)); v1.show_id(card)
    out = []
    def say(s): print(s, flush=True); out.append(s)
    say('== route table test, plugboard %d x %d, card %s, %d rounds of %d runs, %s ==' % (W, H, port, rounds, len(rt.R), datetime.datetime.now().strftime('%Y-%m-%d %H:%M')))
    bad = 0
    for rd_ in range(rounds):
        for r in rt.R:
            words = {CM[k]: v for k, v in r[1].items()}; rd = CM.get(r[4], r[4])
            for ad, dt in writes(words, r[2], rd, r[5]): card.w(ad, dt)
            q = card.ask(b"G" + bytes([r[3]]), 15, 10.0); assert q[0:1] == b"Q", q
            t = table(card.ask(b"T", 25, 5.0))
            want = {k: (CM[s], CM[kk], hh) for k, (s, kk, hh) in r[6].items()}
            rsbad = bool(q[1] & 32); ok = bool(t == want and rsbad == r[7]); bad += not ok
            if rd_ == 0 or not ok: say('round %d  %-50s table %s refused resend %s (want %s)  %s' % (rd_ + 1, r[0], t, rsbad, r[7], 'OK' if ok else 'FAILED, want %s' % want))
    say('ROUTES CARD RESULT %s runs=%d bad=%d' % ('PASS' if not bad else 'FAIL', rounds * len(rt.R), bad))
    open(os.path.join(HERE, 'wfroutes_card_results.txt'), 'a').write('\n'.join(out) + '\n'); sys.exit(1 if bad else 0)
if __name__ == '__main__': main()
