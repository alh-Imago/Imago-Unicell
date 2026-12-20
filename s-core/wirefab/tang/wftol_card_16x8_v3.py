# wftol_card_16x8_v1.py (ledger #2136): wftol_card_v1.py (left as is) for the 16 x 8 plugboard on the Kintex card (50 MHz grid clock: TOL = 25,000,000 clocks = 0.5 s); build with --tol.
#!/usr/bin/env python3
"""wftol_card_v1.py (ledger #2089): the TIME-OUT of held routes on the 16 x 4 plugboard card build (gen_grid_v29 --routes --tol). Real time: the card clock is 27 MHz, TOL = 16,000,000 clocks at 50 MHz = 0.32 s, so a held route is given up after 0.5 to 1.0 s without data. The host waits with time.sleep.
 T1  HOLD: source 0 -> ID 3                          route 0 in the table
 T2  wait 0.1 s, KEEP: source 0 resends               delivered, route stays
 T3  wait 0.1 s, KEEP: source 0 resends again         delivered (each use renews it)
 T4  wait 2.5 s, KEEP: source 0 resends               NOT delivered, table empty (given up)
 T5  HOLD again                                       a route can be set up again (source, sink and cells were all freed)
 T6  HOLD source 3 -> ID 9 as route 1 beside it, wait 2.5 s: both given up, nothing delivered
 T7  control TOL = 0: HOLD, wait 2.5 s, KEEP resend   still delivered (0 = no time-out)
  python3 wftol_card_v1.py PORT [--rounds 3]   on the card;   python3 wftol_card_v1.py --sim   the 6 x 4 simulation
Results are appended to wftol_card_results.txt."""
import os, sys, time, datetime
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import wftol_v1 as tl, wfroutes_card_16x8_v1 as rc, wfhold_card_16x8_v1 as hc
W, H = 16, 8
CM = hc.CM; SINKS = hc.SINKS; SRCS = hc.SRCS
TOLC = 16000000   # 50 MHz: 16,000,000 clocks = 0.32 s. The TOL register is 24 bits (largest 16,777,215 = 0.335 s at 50 MHz): v1 (25,000,000) and v2 (150,000,000) were cut to 24 bits by the card (0.16 s, 0.32 s... see ledger #2137). A route is given up after 1 to 2 ticks = 0.32 to 0.64 s.
def secs(simclk): return 0.0 if simclk < 5000 else 2.5   # the short wait is only the host's own time between two runs; the long wait is over 2 ticks (0.64 s)   # the simulation waits 500 (short) or 70000 (long) clocks
def main():
    a = sys.argv[1:]
    if '--sim' in a: tl.main()
    rounds = int(a[a.index('--rounds') + 1]) if '--rounds' in a else 3
    import wfgrid_host_v1 as v1, wfgrid_host_v3 as v3
    port = next((x for x in a if not x.startswith('--') and not x.isdigit()), '/dev/ttyUSB1'); card = v3.Card(v1.Port(port)); v1.show_id(card)
    out = []
    def say(s): print(s, flush=True); out.append(s)
    say('== time-out test, plugboard %d x %d, card %s, %d rounds of %d runs, TOL %d clocks (0.32 s), %s ==' % (W, H, port, rounds, len(tl.R), TOLC, datetime.datetime.now().strftime('%Y-%m-%d %H:%M')))
    bad = 0; first = True
    for rd_ in range(rounds):
        for r in tl.R:
            words = {CM[k]: v for k, v in r[2].items()}; rd = CM.get(r[5], r[5])
            tol = None if r[7] is None else (0 if r[7] == 0 else TOLC)
            if r[1]: time.sleep(secs(r[1]))
            ws = rc.writes(words, r[3], rd, r[6]); ws = (ws if first else ws[W * H:]) + ([(0xC1, tol)] if tol is not None else []); first = False   # the sink table is written once: 128 words per run would take longer than the time-out
            for ad, dt in ws: card.w(ad, dt)
            q = card.ask(b"G" + bytes([r[4]]), 15, 10.0); assert q[0:1] == b"Q", q
            t = rc.table(card.ask(b"T", 25, 5.0))
            want = {k: (CM[s], CM[kk], hh) for k, (s, kk, hh) in r[8].items()}
            ok = bool(t == want and (r[9] is None or ((q[1] & 15) == 3) == r[9])); bad += not ok
            if rd_ == 0 or not ok: say('round %d  %-62s table %s status %d  %s' % (rd_ + 1, r[0], t, q[1] & 15, 'OK' if ok else 'FAILED, want %s delivered %s' % (want, r[9])))
    say('TOL CARD RESULT %s runs=%d bad=%d' % ('PASS' if not bad else 'FAIL', rounds * len(tl.R), bad))
    open(os.path.join(HERE, 'wftol_card_16x8_v3_results.txt'), 'a').write('\n'.join(out) + '\n'); sys.exit(1 if bad else 0)
if __name__ == '__main__': main()
