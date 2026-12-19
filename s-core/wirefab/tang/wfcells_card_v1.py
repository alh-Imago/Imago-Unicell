#!/usr/bin/env python3
"""wfcells_card_v1.py (ledger #2101): the cell lists of the routes (gen_grid_v33 --cells) on the 16 x 4 plugboard card. The 8 runs of wfroutes_v1.py plus M1 (two headers in one run); cells mapped like wfhold_card_v1.py (sources 0, 3, 6 -> 0, 2, 4; sinks 8, 19, 22 -> 49, 55, 59). After each run the table (T) and the cell lists of routes 0..3 (the byte 0x80 + n) are read. The card cannot show its lock flags, so the checks are the ones that need no ground truth:
  1  the table is what wfroutes expects
  2  the flags of each list reply (valid, held) agree with the table
  3  each valid route's list is one connected chain of cells (hex neighbours of the 16 x 4 grid) that touches its source cell and its sink cell
  4  the lists of the HELD routes of a run share no cell slot
  5  a held route's list does not change from one run to the next while it stays held
  python3 wfcells_card_v1.py PORT [--rounds 3]     on the card
  python3 wfcells_card_v1.py --sim                  the 6 x 4 simulation (wfcells_v1.py)
Results are appended to wfcells_card_results.txt."""
import os, sys, datetime
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import wfroutes_v1 as rt, wfhold_card_v1 as hc, wfroutes_card_v1 as rc
W, H = 16, 4; CM = hc.CM
DQR = [(1, 0), (1, -1), (0, -1), (-1, 0), (-1, 1), (0, 1)]
def nbrs(c):
    q, r = c % W, c // W; o = set()
    for dq, dr in DQR:
        nq, nr = q + dq, r + dr
        if 0 <= nq < W and 0 <= nr < H: o.add(nr * W + nq)
    return o
def chain_ok(cs, s, k):
    if not cs or not (nbrs(s) & cs) or not (nbrs(k) & cs): return False
    seen = {min(cs)}; todo = [min(cs)]
    while todo:
        x = todo.pop()
        for y in nbrs(x) & cs - seen: seen.add(y); todo.append(y)
    return seen == cs
def cells_of(a): return {c for c in range(W * H) if (a >> c) & 1}
M1 = ('M1  HOLD: two headers in ONE run (source 0 -> ID 3, source 3 -> ID 9)', {0: (rt.h.A(1), 1), 3: (rt.h.B(2), 1)}, [rt.h.ent(0, 6, 3, 0), rt.h.ent(3, 6, 9, 1)], rt.h.HOLD, 0, 0, {0: (0, 19, 1), 1: (3, 22, 1)}, False)
def main():
    a = sys.argv[1:]
    if '--sim' in a:
        import wfcells_v1; wfcells_v1.main()
    rounds = int(a[a.index('--rounds') + 1]) if '--rounds' in a else 3
    import wfgrid_host_v1 as v1, wfgrid_host_v3 as v3
    port = next((x for x in a if not x.startswith('--') and not x.isdigit()), '/dev/ttyUSB1'); card = v3.Card(v1.Port(port)); v1.show_id(card)
    out = []
    def say(s): print(s, flush=True); out.append(s)
    runs = list(rt.R) + [M1]
    say('== cell list test, plugboard %d x %d, card %s, %d rounds of %d runs, %s ==' % (W, H, port, rounds, len(runs), datetime.datetime.now().strftime('%Y-%m-%d %H:%M')))
    bad = 0
    for rd_ in range(rounds):
        prev = {}
        for r in runs:
            words = {CM[k]: v for k, v in r[1].items()}; rd = CM.get(r[4], r[4])
            for ad, dt in rc.writes(words, r[2], rd, r[5]): card.w(ad, dt)
            q = card.ask(b"G" + bytes([r[3]]), 15, 10.0); assert q[0:1] == b"Q", q
            traw = card.ask(b"T", 25, 5.0); t = rc.table(traw)
            want = {k: (CM[s], CM[kk], hh) for k, (s, kk, hh) in r[6].items()}
            L = {}
            for n in range(4):
                c = card.ask(bytes([0x80 + n]), 19, 5.0); assert c[0:1] == b"C" and c[1] == n, c
                L[n] = (c[2], int.from_bytes(c[3:11], 'big'), int.from_bytes(c[11:19], 'big'))
            ok1 = (t == want); ok2 = ok3 = ok4 = ok5 = True; held = 0; cur = {}
            for n, (s, k, hd) in t.items():
                fl, ca, cb = L[n]
                if bool(fl & 128) != True or bool(fl & 64) != bool(hd): ok2 = False
                if not chain_ok(cells_of(ca | cb), s, k): ok3 = False
                v = ca | (cb << 64)
                if hd:
                    if held & v: ok4 = False
                    held |= v; cur[n] = (s, k, ca, cb)
                    if n in prev and prev[n][:2] == (s, k) and prev[n] != cur[n]: ok5 = False
            prev = cur
            ok = ok1 and ok2 and ok3 and ok4 and ok5; bad += not ok
            if rd_ == 0 or not ok: say('round %d  %-62s table %s  lists %s  flags %s chain %s disjoint %s stable %s  %s' % (rd_ + 1, r[0], 'ok' if ok1 else t, {n: len(cells_of(L[n][1] | L[n][2])) for n in t}, ok2, ok3, ok4, ok5, 'OK' if ok else 'FAILED'))
    say('CELLS CARD RESULT %s runs=%d bad=%d' % ('PASS' if not bad else 'FAIL', rounds * len(runs), bad))
    open(os.path.join(HERE, 'wfcells_card_results.txt'), 'a').write('\n'.join(out) + '\n'); sys.exit(1 if bad else 0)
if __name__ == '__main__': main()
