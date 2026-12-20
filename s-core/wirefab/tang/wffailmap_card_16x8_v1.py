# wffailmap_card_16x8_v1.py: wffailmap_card_v1.py (left as is) for the 16 x 8 plugboard (128 cells, 2 banks): the cell map and sink IDs of wfhold_card_16x8_v1.py, the banked K/L/M/X/C commands of wfbank_host_v2.py. Needs the full-feature 16 x 8 build (--killable --failmap --cells --cellstate).
#!/usr/bin/env python3
"""wffailmap_card_v1.py (ledger #2109): the FAILURE MAP on the 16 x 8 plugboard card (build with kill=on failmap=on). One route (source 0 -> ID 3 -> sink 55) with cells dead from the first clock (the card's kill command K, then G): after the run the host reads X (byte 0x58, 21 bytes): valid, answered, header, source, destination, 8 bytes wave marks, 8 bytes locks. The host works out the POCKET (unmarked, unlocked cells other than the source) and the RING (marked cells next to the pocket).
Scenarios: S0 nothing dead (valid 0); S1 sink 55 dead (valid, destination ANSWERED); S2 source 0 dead (valid, nobody answered, nothing marked); S3 the four neighbours of sink 55 dead (39, 40, 54, 56: pocket = {55}, ring = those four); S4 cells 3 and 4 dead (the route goes round: valid 0); S5 ID 7 does not exist (valid, nobody answered, the wave marked every cell it could, pocket empty).
  python3 wffailmap_card_v1.py PORT
  python3 wffailmap_card_v1.py --sim                 the 6 x 4 simulation (wffailmap_v1.py)
Results are appended to wffailmap_card_16x8_results.txt."""
import os, sys, datetime
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import wfroutes_v1 as rt, wfhold_card_16x8_v1 as hc, wfroutes_card_16x8_v1 as rc, wfcells16_v1 as cc, wfbank_host_v2 as bk
W, H = 16, 8; CM = hc.CM
SCEN = [('S0 nothing dead', set()), ('S1 sink 119 dead', {119}), ('S2 source 0 dead', {0}), ('S3 neighbours of sink 119 dead (103 104 118 120)', cc.nbrs(119)), ('S4 cells 3 and 4 dead, route goes round', {3, 4}), ('S5 the ID does not exist', set())]
def main():
    a = sys.argv[1:]
    if '--sim' in a:
        import wffailmap_v1; wffailmap_v1.main()
    import wfgrid_host_v1 as v1, wfgrid_host_v3 as v3
    port = next((x for x in a if not x.startswith('--')), '/dev/ttyUSB1'); card = v3.Card(v1.Port(port)); v1.show_id(card)
    out = []
    def say(s): print(s, flush=True); out.append(s)
    say('== failure map test, plugboard %d x %d, card %s, %d scenarios, %s ==' % (W, H, port, len(SCEN), datetime.datetime.now().strftime('%Y-%m-%d %H:%M')))
    words = {CM[0]: (rt.h.A(1), 1)}; bad = 0
    for name, dead in SCEN:
        assert card.ask(b'Z', 1, 5.0) == b'Z'
        script = [rt.h.ent(0, 6, 7 if name.startswith('S5') else 3, 1)]
        for ad, dt in rc.writes(words, script, 0, 0): card.w(ad, dt)
        mask = sum(1 << c for c in dead)
        bk.kill(card, dead, 2)
        q = card.ask(b"G" + bytes([rt.h.HOLD]), 15, 10.0); assert q[0:1] == b"Q", q
        x = bk.failmap(card, 2)
        valid, ans, hdr, src, dst = x['valid'], x['answered'], x['header'], x['source'], x['dest']
        marked = cc.cells_of(x['marked']); locked = cc.cells_of(x['locked'])
        pocket = {c for c in range(W * H) if c not in marked and c not in locked and c != src} if valid else set()
        ring = {c for c in marked if cc.nbrs(c) & pocket}
        st = q[1] & 15
        if name.startswith(('S0', 'S4')): ok = valid == 0 and st == 3
        elif name.startswith('S1'): ok = valid == 1 and src == 0 and ans == 1
        elif name.startswith('S2'): ok = valid == 1 and src == 0 and not ans and not marked
        elif name.startswith('S3'): ok = valid == 1 and not ans and pocket == {119} and ring == dead
        else: ok = valid == 1 and not ans and not pocket
        bad += not ok
        say('%-46s run status %d  X valid %d answered %d src %d dst %d  marked %d cells  pocket %s  ring %s  %s' % (name, st, valid, ans, src, dst, len(marked), sorted(pocket) if len(pocket) < 12 else '%d cells' % len(pocket), sorted(ring), 'OK' if ok else 'FAIL'))
    assert card.ask(b'Z', 1, 5.0) == b'Z'
    say('FAILMAP CARD RESULT %s scenarios=%d bad=%d' % ('PASS' if not bad else 'FAIL', len(SCEN), bad))
    open(os.path.join(HERE, 'wffailmap_card_16x8_results.txt'), 'a').write('\n'.join(out) + '\n'); sys.exit(1 if bad else 0)
if __name__ == '__main__': main()
