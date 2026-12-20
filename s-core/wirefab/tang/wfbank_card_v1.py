#!/usr/bin/env python3
"""wfbank_card_v1.py (ledger #2131): the banked kill, cell-list, failure-map and revive commands on the 16 x 8 plugboard card (128 cells, 2 banks; a build with --killable --failmap --cells --cellstate, gen_grid_v38).
Route: source 0 -> ID 3 -> sink 119 (the map of wfhold_card_16x8_v1.py).  Scenarios, each starting with Z (nothing dead):
  B1  nothing dead: the run works (status 3, sink 119); the cell list of route 0 has cells in BOTH banks (the path goes from row 0 to row 7)
  B2  one path cell of bank 1 killed: the run still works (status 3, sink 119, the route goes round) and the dead cell is not in the new cell list; M shows exactly that cell, epoch up by 1
  B3  the sink 119 killed (bank 1): the run fails (not status 3); X valid, destination answered or nobody answered but a pocket/marks in bank 0 or 1; M shows only cell 119
  B4  revive of 119 with L: M shows nothing dead and the epoch went up; Z; the run works again
  python3 wfbank_card_v1.py PORT
Results are appended to wfbank_card_results.txt."""
import os, sys, datetime
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import wfroutes_v1 as rt, wfroutes_card_16x8_v1 as rc, wfhold_card_16x8_v1 as hc, wfbank_host_v1 as bk
W, H = 16, 8; NC = W * H; NB = 2; SRC, SNK = 0, 119
def main():
    a = sys.argv[1:]
    import wfgrid_host_v1 as v1, wfgrid_host_v3 as v3
    port = next((x for x in a if not x.startswith('--')), '/dev/ttyUSB1'); card = v3.Card(v1.Port(port)); v1.show_id(card)
    out = []
    def say(s): print(s, flush=True); out.append(s)
    say('== bank test, plugboard %d x %d, card %s, %s ==' % (W, H, port, datetime.datetime.now().strftime('%Y-%m-%d %H:%M')))
    words = {SRC: (rt.h.A(1), 1)}; bad = 0
    def zed(): assert card.ask(b'Z', 1, 5.0) == b'Z'
    def run():
        for ad, dt in rc.writes(words, [rt.h.ent(SRC, 6, 3, 1)], 0, 0): card.w(ad, dt)
        q = card.ask(b'G' + bytes([rt.h.HOLD]), 15, 10.0); assert q[0:1] == b'Q', q
        return dict(status=q[1] & 15, sink=q[12], word=int.from_bytes(q[2:6], 'big'))
    def check(name, ok, info):
        nonlocal bad; bad += not ok; say('%-60s %s  %s' % (name, info, 'OK' if ok else 'FAILED'))
    # B1
    zed(); ep0 = bk.dead(card, NB)[1]; q = run(); fl, wide = bk.cell_list(card, 0, NB); cl = bk.cells_of(wide, NC)
    inb = (any(c < 64 for c in cl), any(c >= 64 for c in cl))
    check('B1 nothing dead, route 0 -> 119', q['status'] == 3 and q['sink'] == SNK and inb == (True, True), 'status %d sink %d word %04x cells %d (bank0 %s bank1 %s)' % (q['status'], q['sink'], q['word'], len(cl), inb[0], inb[1]))
    # B2: kill the first path cell that is in bank 1 and not the sink side's neighbour list head
    victim = sorted(c for c in cl if c >= 64)[len(sorted(c for c in cl if c >= 64)) // 2] if inb[1] else 64
    zed(); bk.kill(card, {victim}, NB); q = run(); fl, wide = bk.cell_list(card, 0, NB); cl2 = bk.cells_of(wide, NC); dm, ep = bk.dead(card, NB)
    check('B2 path cell %d (bank 1) killed' % victim, q['status'] == 3 and q['sink'] == SNK and victim not in cl2 and bk.cells_of(dm, NC) == {victim} and ep != ep0,
          'status %d sink %d word %04x dead %s epoch %d (was %d)' % (q['status'], q['sink'], q['word'], sorted(bk.cells_of(dm, NC)), ep, ep0))
    # B3
    zed(); bk.kill(card, {SNK}, NB); q = run(); x = bk.failmap(card, NB); dm, ep = bk.dead(card, NB)
    marked = bk.cells_of(x['marked'], NC)
    check('B3 sink %d (bank 1) killed' % SNK, q['status'] != 3 and x['valid'] == 1 and x['source'] == SRC and bk.cells_of(dm, NC) == {SNK} and any(c < 64 for c in marked),
          'status %d valid %d answered %d header %d source %d dest %d marked %d (bank0 %d bank1 %d) dead %s' % (q['status'], x['valid'], x['answered'], x['header'], x['source'], x['dest'], len(marked), sum(c < 64 for c in marked), sum(c >= 64 for c in marked), sorted(bk.cells_of(dm, NC))))
    # B4
    ep_b = bk.dead(card, NB)[1]; bk.revive(card, {SNK}, NB); dm, ep = bk.dead(card, NB); zed(); q = run()
    check('B4 revive %d (L), then run' % SNK, dm == 0 and ep != ep_b and q['status'] == 3 and q['sink'] == SNK, 'dead %s epoch %d (was %d) status %d sink %d' % (sorted(bk.cells_of(dm, NC)), ep, ep_b, q['status'], q['sink']))
    zed()
    say('BANK CARD RESULT %s scenarios=4 bad=%d' % ('PASS' if not bad else 'FAIL', bad))
    open(os.path.join(HERE, 'wfbank_card_results.txt'), 'a').write('\n'.join(out) + '\n'); sys.exit(1 if bad else 0)
if __name__ == '__main__': main()
