#!/usr/bin/env python3
"""wfcellstate_card_v1.py (ledger #2111): the cell states on the 16 x 4 plugboard card (build with cells=on kill=on failmap=on cellstate=on), host side wfcellstate_v1.py. One route (source 0 -> ID 3 -> sink 55); the sink's four neighbours (39, 40, 54, 56) are the cells that are retired.
  A  RESTING: K retires the four, the header fails, the failure map blames the ring (SUSPECT, none dead); L revives them; the retry succeeds: the suspects of that header are cleared.
  B  DEAD: the four stay retired, the retry fails again with the same ring: two strikes = DEAD; retiring them again leaves the mask and the epoch as they were.
  C  the version number: M after K shows the mask and a higher epoch; L of one cell of two removes only that one and counts up again; Z clears and counts up.
The log (JSON lines) goes to wfcellstate_card_log.jsonl.
  python3 wfcellstate_card_v1.py PORT
  python3 wfcellstate_card_v1.py --sim                 the 6 x 4 simulation (wfcellstate_sim_v1.py)
Results are appended to wfcellstate_card_results.txt."""
import os, sys, datetime
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import wfroutes_v1 as rt, wfhold_card_v1 as hc, wfroutes_card_v1 as rc, wfcells_card_v1 as cc, wfcellstate_v1 as cs
W, H = 16, 4; CM = hc.CM
RING = {39, 40, 54, 56}
def main():
    a = sys.argv[1:]
    if '--sim' in a:
        import wfcellstate_sim_v1; wfcellstate_sim_v1.main()
    import wfgrid_host_v1 as v1, wfgrid_host_v3 as v3
    port = next((x for x in a if not x.startswith('--')), '/dev/ttyUSB1'); card = v3.Card(v1.Port(port)); v1.show_id(card)
    out = []
    def say(s): print(s, flush=True); out.append(s)
    say('== cell state test, plugboard %d x %d, card %s, %s ==' % (W, H, port, datetime.datetime.now().strftime('%Y-%m-%d %H:%M')))
    log = os.path.join(HERE, 'wfcellstate_card_log.jsonl')
    words = {CM[0]: (rt.h.A(1), 1)}; script = [rt.h.ent(0, 6, 3, 1)]; key = (0, 3); bad = 0
    def chk(name, ok, info=''):
        nonlocal bad; bad += not ok; say('%-70s %s  %s' % (name, 'OK' if ok else 'FAIL', info))
    def kmask(m, cmd=b'K'): assert card.ask(cmd + m.to_bytes(8, 'big') + (0).to_bytes(2, 'big'), 1, 5.0) == cmd
    def setup():
        assert card.ask(b'Z', 1, 5.0) == b'Z'
        for ad, dt in rc.writes(words, script, 0, 0): card.w(ad, dt)
    def go():
        q = card.ask(b"G" + bytes([rt.h.HOLD]), 15, 10.0); assert q[0:1] == b"Q", q; return q[1] & 15
    def probe():
        x = card.ask(b'X', 21, 5.0); assert x[0:1] == b'X', x
        xd = dict(valid=x[1] >> 7, ans=(x[1] >> 6) & 1, src=x[3], marked=cc.cells_of(int.from_bytes(x[5:13], 'big')), locked=cc.cells_of(int.from_bytes(x[13:21], 'big')))
        m = card.ask(b'M', 11, 5.0); assert m[0:1] == b'M', m
        c = card.ask(bytes([0x80]), 19, 5.0); assert c[0:1] == b'C', c
        lst = cc.cells_of(int.from_bytes(c[3:11], 'big') | int.from_bytes(c[11:19], 'big')) if not xd['valid'] else set()
        return xd, int.from_bytes(m[1:9], 'big'), int.from_bytes(m[9:11], 'big'), lst
    if os.path.exists(log): os.remove(log)
    mk = sum(1 << c for c in RING)
    # A
    st = cs.CellStates(W, H, cc.nbrs, log); setup(); kmask(mk); go(); x, mask, ep1, lst = probe()
    r = st.after_run(key, x, epoch=ep1, mask=mask)
    chk('A1 run 1 fails; failure map blames the ring', r['event'] == 'region cut off' and set(r['blamed']) == RING and not r['retire'], str(r))
    chk('A2 the four cells are SUSPECT, none dead; the card mask holds them', st.suspect() == RING and not st.dead() and cc.cells_of(mask) == RING, 'epoch %d' % ep1)
    kmask(mk, b'L'); s3 = go(); x, mask2, ep2, lst = probe(); r = st.after_run(key, x, {0: lst}, epoch=ep2, mask=mask2)
    chk('A3 the cells come back (L), retry succeeds: suspects cleared', r['event'] == 'ok' and not st.suspect() and not st.dead() and mask2 == 0 and s3 == 3, 'epoch %d -> %d, cells of the route %s' % (ep1, ep2, sorted(lst)))
    chk('A4 the epoch counted up when the cells were revived', ep2 > ep1)
    # B
    st = cs.CellStates(W, H, cc.nbrs, log); setup(); kmask(mk); go(); x, mask, epa, lst = probe(); st.after_run(key, x, epoch=epa, mask=mask)
    kmask(mk); go(); x, mask, epb, lst = probe(); r = st.after_run(key, x, epoch=epb, mask=mask)
    chk('B1 retry fails again: two strikes = DEAD, the host retires them', st.dead() == RING and set(r['retire']) == RING and not st.suspect(), str(r))
    chk('B2 the mask is unchanged by retiring them again, so the epoch does not move', epb == epa and cc.cells_of(mask) == RING, 'epoch %d, %d' % (epa, epb))
    # C
    assert card.ask(b'Z', 1, 5.0) == b'Z'
    def mread():
        m = card.ask(b'M', 11, 5.0); return int.from_bytes(m[1:9], 'big'), int.from_bytes(m[9:11], 'big')
    m0 = mread(); kmask((1 << 39) | (1 << 40)); go()   # K takes effect when the next run starts
    m1 = mread(); kmask(1 << 39, b'L'); m2 = mread(); assert card.ask(b'Z', 1, 5.0) == b'Z'; m3 = mread()
    chk('C1 Z: mask 0; K after a run starts: cells 39 and 40 retired, epoch up', m0[0] == 0 and m1[0] == (1 << 39) | (1 << 40) and m1[1] > m0[1], '%s %s' % (m0, m1))
    chk('C2 L of cell 39 only: cell 40 stays retired, epoch up', m2[0] == (1 << 40) and m2[1] > m1[1], str(m2))
    chk('C3 Z clears all, epoch up', m3[0] == 0 and m3[1] > m2[1], str(m3))
    n = sum(1 for _ in open(log)); chk('L  the log holds one entry per run (A: 2, B: 2)', n == 4, '%d entries' % n)
    say('CELLSTATE CARD RESULT %s checks=%d bad=%d' % ('PASS' if not bad else 'FAIL', 11, bad))
    open(os.path.join(HERE, 'wfcellstate_card_results.txt'), 'a').write('\n'.join(out) + '\n'); sys.exit(1 if bad else 0)
if __name__ == '__main__': main()
