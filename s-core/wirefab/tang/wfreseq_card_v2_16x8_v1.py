# wfreseq_card_v2_16x8_v1.py: wfreseq_card_v2.py (left as is) for the 16 x 8 plugboard (128 cells, 2 banks): the cell map and sink IDs of wfhold_card_16x8_v1.py, the banked K/L/M/X/C commands of wfbank_host_v2.py. Needs the full-feature 16 x 8 build (--killable --failmap --cells --cellstate).
#!/usr/bin/env python3
"""wfreseq_card_v2.py (ledger #2118): wfreseq_card_v1.py (left as is) with the TRIMMED rebuild: only the three source words, the config word and the three header entries are written (7 words, not the whole RAM image of about 70: the sink ID table and the rest stay in the RAM from the setup runs). Was wfreseq_card_v1.py (ledger #2116): REBUILD FROM THE ROUTE TABLE ALONE on the 16 x 8 plugboard card (build with cells=on kill=on; no new hardware, build wffeat_16x4_20261219_8 is enough). Three routes are set up in THREE runs (route 0 HOLD; route 1 and 2 KEEP+HOLD at records 1 and 2), each run carrying only its own header. Then, for three dead cells (first, middle, last cell of route 0's list), the host reads the table, K kills the cell, and the HOST writes a new script made only from the table: one header per held route, port 2 (the sink named by its cell number), then a HOLD run. Same checks as wfreseq_v1.py (simulation).
  python3 wfreseq_card_v2.py PORT
  python3 wfreseq_card_v1.py --sim                 the 6 x 4 simulation (wfreseq_v1.py)
Results are appended to wfreseq_card_16x8_v2_results.txt."""
import os, sys, time, datetime
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import wfroutes_v1 as rt, wfhold_card_16x8_v1 as hc, wfroutes_card_16x8_v1 as rc, wfcells16_v1 as cc, wfbank_host_v2 as bk
W, H = 16, 8; CM = hc.CM
WORDS = {0: (rt.h.A(1), 1), 3: (rt.h.B(2), 1), 6: (rt.h.C(3), 1)}
WANT = {0: (0, 19, 1), 1: (3, 22, 1), 2: (6, 8, 1)}
def raw_writes(words, ents, base):
    """as rc.writes, but the header entries are already in card cell numbers (no remap)"""
    ws = [(0x40 + c, ((0x100 | rc.SINKS[c]) << 16) if c in rc.SINKS else 0) for c in range(W * H)]
    ws += [(0x80 + k, (words[k][0] | (words[k][1] << 31)) if k in words else 0) for k in rc.SRCS]
    ws += [(0xC0, rt.h.SLEN | (base << 16))] + [(i, e) for i, e in enumerate(ents)]
    return ws
def trim_writes(words, ents, base):
    """the source words, the config word and the header entries only (the sink ID table of the setup runs stays in the RAM)"""
    ws = [(0x80 + k, (words[k][0] | (words[k][1] << 31)) if k in words else 0) for k in rc.SRCS]
    ws += [(0xC0, rt.h.SLEN | (base << 16))] + [(i, e) for i, e in enumerate(ents)]
    return ws
def main():
    a = sys.argv[1:]
    if '--sim' in a:
        import wfreseq_v1; wfreseq_v1.main()
    import wfgrid_host_v1 as v1, wfgrid_host_v3 as v3
    port = next((x for x in a if not x.startswith('--')), '/dev/ttyUSB1'); card = v3.Card(v1.Port(port)); v1.show_id(card)
    out = []
    def say(s): print(s, flush=True); out.append(s)
    say('== trimmed rebuild-from-table test, plugboard %d x %d, card %s, 3 dead-cell cases, %s ==' % (W, H, port, datetime.datetime.now().strftime('%Y-%m-%d %H:%M')))
    want = {k: (CM[s], CM[kk], hh) for k, (s, kk, hh) in WANT.items()}
    words = {CM[k]: v for k, v in WORDS.items()}
    def read():
        t = rc.table(card.ask(b"T", 25, 5.0)); L = {}
        for n in range(4): L[n] = bk.cell_list2(card, n, 2)
        return t, L
    def run(ws, mode):
        for ad, dt in ws: card.w(ad, dt)
        q = card.ask(b"G" + bytes([mode]), 15, 10.0); assert q[0:1] == b"Q", q; return q
    bad = 0
    for case in range(3):
        assert card.ask(b'Z', 1, 5.0) == b'Z'
        srcs = [(0, 3, 0), (3, 9, 1), (6, 5, 2)]
        for i, (s, idv, base) in enumerate(srcs):
            e = hc.remap_entry(rt.h.ent(s, 6, idv, 1))
            run(raw_writes({CM[s]: WORDS[s]}, [e], base), rt.h.HOLD if i == 0 else (rt.h.KEEP | rt.h.HOLD))
        t0, L0 = read()
        if t0 != want: say('case %d: the three setup runs gave the table %s, wanted %s: FAIL' % (case + 1, t0, want)); bad += 1; continue
        mid = sorted(cc.cells_of(L0[0][1])); dead = mid[[0, len(mid) // 2, len(mid) - 1][case]]
        affected = {n for n in t0 if (L0[n][1] >> dead) & 1}
        # the host's script from the table alone
        routes = sorted(t0.items()); ents = [rt.h.ent(s, 2, k, 1 if i == len(routes) - 1 else 0) for i, (n, (s, k, hh)) in enumerate(routes)]
        bk.kill(card, {dead}, 2)
        tm = time.time(); q = run(trim_writes({s: words[s] for n, (s, k, hh) in routes}, ents, 0), rt.h.HOLD); dt = time.time() - tm
        t1, L1 = read(); st, nh, fl = q[1] & 15, q[10], q[11]
        ok1 = (t1 == want); ok2 = all(not ((L1[n][1] >> dead) & 1) for n in t1)
        held = 0; ok3 = True
        for n in t1:
            if held & L1[n][2]: ok3 = False
            held |= L1[n][2]
        ok4 = all(cc.chain_ok(cc.cells_of(L1[n][1]), t1[n][0], t1[n][1]) for n in t1)
        ok5 = (st == 3 and nh == 3 and fl == 0)
        ok6 = bool(affected) and all(cc.cells_of(L1[n][1]) != cc.cells_of(L0[n][1]) for n in affected)
        ok = ok1 and ok2 and ok3 and ok4 and ok5 and ok6; bad += not ok
        say('case %d  dead cell %2d (route 0 list %s): affected routes %s of %s; TRIMMED rebuild from the table %.2f s: table %s, dead cell in a list %s, disjoint %s, chains %s, run status %d headers %d failures %d, affected took another path %s; new lists %s  %s' % (case + 1, dead, sorted(cc.cells_of(L0[0][1])), sorted(affected), sorted(t0), dt, 'ok' if ok1 else t1, not ok2, ok3, ok4, st, nh, fl, ok6, {n: sorted(cc.cells_of(L1[n][1])) for n in L1 if n in t1}, 'OK' if ok else 'FAIL'))
    assert card.ask(b'Z', 1, 5.0) == b'Z'
    say('RESEQ TRIM CARD RESULT %s cases=3 bad=%d' % ('PASS' if not bad else 'FAIL', bad))
    open(os.path.join(HERE, 'wfreseq_card_16x8_v2_results.txt'), 'a').write('\n'.join(out) + '\n'); sys.exit(1 if bad else 0)
if __name__ == '__main__': main()
