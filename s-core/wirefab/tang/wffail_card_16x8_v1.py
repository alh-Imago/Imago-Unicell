# wffail_card_16x8_v1.py: wffail_card_v1.py (left as is) for the 16 x 8 plugboard (128 cells, 2 banks): the cell map and sink IDs of wfhold_card_16x8_v1.py, the banked K/L/M/X/C commands of wfbank_host_v2.py. Needs the full-feature 16 x 8 build (--killable --failmap --cells --cellstate).
#!/usr/bin/env python3
"""wffail_card_v1.py (ledger #2105): FAIL-OVER on the 16 x 8 plugboard card (build with cells=on kill=on). Three routes are set up in one run (sources 0, 3, 6 as in wfhold_card_v1.py, all held). For three dead cells (the first, the middle and the last cell of route 0's list; routes 1 and 2 are checked too): the host finds the AFFECTED routes from the cell lists, sends the card's kill command (`K` mask 0: the cell dies at the first clock of the next run) and ONLY `G` + mode: the source words and the header script are still in the card's RAM, nothing is written again. Then it checks: the table has the same three routes held; no list holds the dead cell; the held lists share no cell slot; every list is one connected chain from its source to its sink; the run says status 3, 3 headers, 0 failures; every affected route took a different set of cells. `Z` revives all cells after each case.
  python3 wffail_card_v1.py PORT
  python3 wffail_card_v1.py --sim                   the 6 x 4 simulation (wffail_v2.py)
Results are appended to wffail_card_16x8_results.txt."""
import os, sys, time, datetime
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import wfroutes_v1 as rt, wfhold_card_16x8_v1 as hc, wfroutes_card_16x8_v1 as rc, wfcells16_v1 as cc, wfbank_host_v2 as bk
W, H = 16, 8; CM = hc.CM
SCRIPT = [rt.h.ent(0, 6, 3, 0), rt.h.ent(3, 6, 9, 0), rt.h.ent(6, 6, 5, 1)]
WORDS = {0: (rt.h.A(1), 1), 3: (rt.h.B(2), 1), 6: (rt.h.C(3), 1)}
WANT = {0: (0, 19, 1), 1: (3, 22, 1), 2: (6, 8, 1)}
def main():
    a = sys.argv[1:]
    if '--sim' in a:
        import wffail_v2; wffail_v2.main()
    import wfgrid_host_v1 as v1, wfgrid_host_v3 as v3
    port = next((x for x in a if not x.startswith('--')), '/dev/ttyUSB1'); card = v3.Card(v1.Port(port)); v1.show_id(card)
    out = []
    def say(s): print(s, flush=True); out.append(s)
    say('== fail-over test, plugboard %d x %d, card %s, 3 dead-cell cases, %s ==' % (W, H, port, datetime.datetime.now().strftime('%Y-%m-%d %H:%M')))
    words = {CM[k]: v for k, v in WORDS.items()}; want = {k: (CM[s], CM[kk], hh) for k, (s, kk, hh) in WANT.items()}
    def read():
        t = rc.table(card.ask(b"T", 25, 5.0)); L = {}
        for n in range(4): L[n] = bk.cell_list2(card, n, 2)
        return t, L
    bad = 0; first_list = None
    for case in range(3):
        assert card.ask(b'Z', 1, 5.0) == b'Z'
        for ad, dt in rc.writes(words, SCRIPT, 0, 0): card.w(ad, dt)
        q = card.ask(b"G" + bytes([rt.h.HOLD]), 15, 10.0); assert q[0:1] == b"Q", q
        t0, L0 = read()
        if t0 != want: say('case %d: the setup run gave the table %s, wanted %s: FAIL' % (case + 1, t0, want)); bad += 1; continue
        mid = sorted(cc.cells_of(L0[0][1])); dead = mid[[0, len(mid) // 2, len(mid) - 1][case]]
        affected = {n for n in t0 if (L0[n][1] >> dead) & 1}
        bk.kill(card, {dead}, 2)
        tm = time.time(); q = card.ask(b"G" + bytes([rt.h.HOLD]), 15, 10.0); assert q[0:1] == b"Q", q; dt = time.time() - tm
        t1, L1 = read()
        st, nh, fl = q[1] & 15, q[10], q[11]
        ok1 = (t1 == want); ok2 = all(not ((L1[n][1] >> dead) & 1) for n in t1)
        held = 0; ok3 = True
        for n in t1:
            if held & L1[n][2]: ok3 = False
            held |= L1[n][2]
        ok4 = all(cc.chain_ok(cc.cells_of(L1[n][1]), t1[n][0], t1[n][1]) for n in t1)
        ok5 = (st == 3 and nh == 3 and fl == 0)
        ok6 = bool(affected) and all(cc.cells_of(L1[n][1]) != cc.cells_of(L0[n][1]) for n in affected)
        ok = ok1 and ok2 and ok3 and ok4 and ok5 and ok6; bad += not ok
        say('case %d  dead cell %2d (route 0 list %s): affected routes %s of %s; rebuild %.2f s: table %s, dead cell in a list %s, disjoint %s, chains %s, run status %d headers %d failures %d, affected took another path %s; new lists %s  %s' % (case + 1, dead, mid, sorted(affected), sorted(t0), dt, 'ok' if ok1 else t1, not ok2, ok3, ok4, st, nh, fl, ok6, {n: sorted(cc.cells_of(L1[n][1])) for n in t1}, 'OK' if ok else 'FAIL'))
    assert card.ask(b'Z', 1, 5.0) == b'Z'
    say('FAILOVER CARD RESULT %s cases=3 bad=%d' % ('PASS' if not bad else 'FAIL', bad))
    open(os.path.join(HERE, 'wffail_card_16x8_results.txt'), 'a').write('\n'.join(out) + '\n'); sys.exit(1 if bad else 0)
if __name__ == '__main__': main()
