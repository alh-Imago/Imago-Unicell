# wfhold_card_16x8_v1.py (ledger #2128): wfhold_card_v1.py (left as is) for the 16 x 8 plugboard (128 cells): sources 0, 2, 4; sinks 113, 119, 123 (bottom row) with IDs 5, 3, 9.
#!/usr/bin/env python3
"""wfhold_card_v1.py (ledger #2084): the 17 runs of wfhold_v1.py (held routes, RTL simulation on a 6 x 4 grid) on the 16 x 4 plugboard card build (gen_grid_v27 --hold). Same sequence, same checks; the cells are mapped: sources 0, 3, 6 -> 0, 2, 4; sinks 8, 19, 22 (IDs 5, 3, 9) -> 49, 55, 59 (the same IDs in their table words).
The mode byte of G: KEEP = 0x08 (cells not reset), HOLD = 0x10 (routes set up this run are held), REL = 0x20 (the tail releases held routes it passes). The whole sequence is run --rounds times (default 3); runs depend on the one before.
  python3 wfhold_card_v1.py PORT [--rounds 3]     on the card (design loaded)
Results are appended to wfhold_card_results.txt."""
import os, sys, datetime
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import wfhold_v1 as h   # (its R table is shared; the 6 x 4 simulation inside is not used on a 16 x 8 card)
W, H = 16, 8
CM = {0: 0, 3: 2, 6: 4, 8: 113, 19: 119, 22: 123}
SINKS = {113: 5, 119: 3, 123: 9}; SRCS = [0, 2, 4]
def remap_entry(e):
    s = (e >> 8) & 255; return (e & ~(255 << 8)) | (CM[s] << 8) if s in CM else e
def writes(words, script, rd):
    ws = [(0x40 + c, ((0x100 | SINKS[c]) << 16) if c in SINKS else 0) for c in range(W * H)]
    ws += [(0x80 + k, (words[k][0] | (words[k][1] << 31)) if k in words else 0) for k in SRCS]
    ws += [(0xC0, h.SLEN | (rd << 24))] + [(i, remap_entry(e)) for i, e in enumerate(script)]
    return ws
def main():
    a = sys.argv[1:]
    if '--sim' in a: h.main()      # the 6 x 4 simulation of the same 17 runs
    rounds = int(a[a.index('--rounds') + 1]) if '--rounds' in a else 3
    import wfgrid_host_v1 as v1, wfgrid_host_v3 as v3
    port = next((x for x in a if not x.startswith('--') and not x.isdigit()), '/dev/ttyUSB1'); card = v3.Card(v1.Port(port)); v1.show_id(card)
    out = []
    def say(s): print(s, flush=True); out.append(s)
    say('== held-route test, plugboard %d x %d, card %s, %d rounds of %d runs, %s ==' % (W, H, port, rounds, len(h.R), datetime.datetime.now().strftime('%Y-%m-%d %H:%M')))
    bad = 0
    for rd_ in range(rounds):
        for r in h.R:
            words = {CM[k]: v for k, v in r[1].items()}; rd = CM.get(r[4], r[4]); exp_sink = CM.get(r[5], r[5])
            for ad, dt in writes(words, r[2], rd): card.w(ad, dt)
            q = card.go(r[3])
            if r[7] == 'any': ok = True
            elif r[7] == 'nd': ok = bool(not q['status'] & 2)
            elif r[7]: ok = bool(q['status'] == 3 and q['sink'] == exp_sink and q['word'] == r[6])
            else: ok = bool(not q['status'] & 1 and q['fail'] == 0)
            bad += not ok
            if rd_ == 0 or not ok: say('round %d  %-62s status %d sink %2d word %04x header %3d fail %d  %s' % (rd_ + 1, r[0], q['status'], q['sink'], q['word'], q['setup'], q['fail'], 'OK' if ok else 'FAILED'))
    say('HOLD CARD RESULT %s runs=%d bad=%d' % ('PASS' if not bad else 'FAIL', rounds * len(h.R), bad))
    open(os.path.join(HERE, 'wfhold_card_results.txt'), 'a').write('\n'.join(out) + '\n'); sys.exit(1 if bad else 0)
if __name__ == '__main__': main()
