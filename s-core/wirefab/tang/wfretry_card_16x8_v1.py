# wfretry_card_16x8_v1.py: wfretry_card_v1.py (left as is) for the 16 x 8 plugboard (128 cells, 2 banks): the cell map and sink IDs of wfhold_card_16x8_v1.py, the banked K/L/M/X/C commands of wfbank_host_v2.py. Needs the full-feature 16 x 8 build (--killable --failmap --cells --cellstate).
#!/usr/bin/env python3
"""wfretry_card_v1.py (ledger #2118): the ONE-RETRY RULE on the 16 x 8 card (build with cells=on kill=on failmap=on cellstate=on, build 8) with the host library wfcellstate_v2.py. Source 0 -> ID 3 -> sink 55 (card cell numbers).
  D dead sink: K retires sink 55; run 1 fails answered = 1 -> action retry; run 2 fails the same -> the sink is DEAD (retired).
  E sink alive after a transient: run 1 with sink 55 retired fails (retry); L revives it; run 2 succeeds -> sink alive, no strikes.
  F a different failure in between (dead source) resets the pending retry.
  python3 wfretry_card_v1.py PORT
  python3 wfretry_card_v1.py --sim                 the 6 x 4 simulation (wfcellstate_retry_sim_v1.py)
Results are appended to wfretry_card_16x8_results.txt."""
import os, sys, datetime
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import wfroutes_v1 as rt, wfhold_card_16x8_v1 as hc, wfroutes_card_16x8_v1 as rc, wfcells16_v1 as cc, wfbank_host_v2 as bk, wfcellstate_v2 as cs2
W, H = 16, 8; CM = hc.CM; SINK = CM[19]
def main():
    a = sys.argv[1:]
    if '--sim' in a:
        import wfcellstate_retry_sim_v1; wfcellstate_retry_sim_v1.main()
    import wfgrid_host_v1 as v1, wfgrid_host_v3 as v3
    port = next((x for x in a if not x.startswith('--')), '/dev/ttyUSB1'); card = v3.Card(v1.Port(port)); v1.show_id(card)
    out = []
    def say(s): print(s, flush=True); out.append(s)
    say('== one-retry rule test, plugboard %d x %d, card %s, %s ==' % (W, H, port, datetime.datetime.now().strftime('%Y-%m-%d %H:%M')))
    words = {CM[0]: (rt.h.A(1), 1)}; script = [rt.h.ent(0, 6, 3, 1)]; key = (0, 3); bad = 0
    def chk(name, ok, info=''):
        nonlocal bad; bad += not ok; say('%-76s %s  %s' % (name, 'OK' if ok else 'FAIL', info))
    def kmask(m, cmd=b'K'): bk.kill(card, cc.cells_of(m), 2, cmd)
    def setup():
        assert card.ask(b'Z', 1, 5.0) == b'Z'
        for ad, dt in rc.writes(words, script, 0, 0): card.w(ad, dt)
    def go():
        q = card.ask(b"G" + bytes([rt.h.HOLD]), 15, 10.0); assert q[0:1] == b"Q", q; return q[1] & 15
    def probe():
        xd = bk.failmap(card, 2); xd = dict(valid=xd['valid'], ans=xd['answered'], src=xd['source'], marked=cc.cells_of(xd['marked']), locked=cc.cells_of(xd['locked']))
        mw, ep = bk.dead(card, 2)
        lst = cc.cells_of(bk.cell_list(card, 0, 2)[1]) if not xd['valid'] else set()
        return xd, mw, ep, lst
    ks = 1 << SINK
    # D
    st = cs2.CellStates(W, H, cc.nbrs, None); setup(); kmask(ks); go(); x, mk, ep, l = probe(); r1 = st.after_run(key, x, epoch=ep, mask=mk, sink=SINK)
    kmask(ks); go(); x, mk, ep, l = probe(); r2 = st.after_run(key, x, epoch=ep, mask=mk, sink=SINK)
    chk('D1 first answered failure: action retry, nobody blamed, nothing retired', r1['action'] == 'retry once' and not r1['blamed'] and not r1['retire'] and not r1['dead'], str(r1))
    chk('D2 the retry fails again: the sink is DEAD and retired, no other cell touched', r2['retire'] == [SINK] and st.dead() == {SINK} and not st.suspect(), str(r2))
    # E
    st = cs2.CellStates(W, H, cc.nbrs, None); setup(); kmask(ks); go(); x, mk, ep, l = probe(); r1 = st.after_run(key, x, epoch=ep, mask=mk, sink=SINK)
    kmask(ks, b'L'); s2 = go(); x, mk, ep, l = probe(); r2 = st.after_run(key, x, {0: l}, epoch=ep, mask=mk, sink=SINK)
    chk('E1 first failure answered: retry', r1['action'] == 'retry once', str(r1))
    chk('E2 the sink comes back (L), the retry succeeds: sink alive, nobody blamed', r2['event'].startswith('ok after an answered') and s2 == 3 and not st.dead() and not st.suspect() and st.strikes[SINK] == 0, str(r2))
    # F
    st = cs2.CellStates(W, H, cc.nbrs, None); rs = []
    setup(); kmask(ks); go(); x, mk, ep, l = probe(); rs.append(st.after_run(key, x, epoch=ep, mask=mk, sink=SINK))
    assert card.ask(b'Z', 1, 5.0) == b'Z'; kmask(1); go(); x, mk, ep, l = probe(); rs.append(st.after_run(key, x, epoch=ep, mask=mk, sink=SINK))
    assert card.ask(b'Z', 1, 5.0) == b'Z'; kmask(ks); go(); x, mk, ep, l = probe(); rs.append(st.after_run(key, x, epoch=ep, mask=mk, sink=SINK))
    chk('F1 answered, then a dead source, then answered again: a FIRST failure again, not a dead sink', rs[0]['action'] == 'retry once' and rs[1]['event'] == 'source dead' and rs[2]['action'] == 'retry once' and SINK not in st.dead(), str([r['event'][:30] for r in rs]))
    assert card.ask(b'Z', 1, 5.0) == b'Z'
    say('RETRY CARD RESULT %s checks=5 bad=%d' % ('PASS' if not bad else 'FAIL', bad))
    open(os.path.join(HERE, 'wfretry_card_16x8_results.txt'), 'a').write('\n'.join(out) + '\n'); sys.exit(1 if bad else 0)
if __name__ == '__main__': main()
