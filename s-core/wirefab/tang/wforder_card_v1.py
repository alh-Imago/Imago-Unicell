#!/usr/bin/env python3
"""wforder_card_v1.py (ledger #2081): does the ORDER of the headers decide whether the seventh path can be placed? Host side only, on the plugboard build wfsrcid_16x4 (loaded on the card). The five group C runs of #2080 that the fabric refused (same by port 6 and port 7, always at the seventh header) are run again with the same sources and IDs in other header orders: the original, reversed, the eight rotations, and N random orders (default 30). Each run is by port 7 (ID in the source word, bit 14). Prints, per case, how many orders lock all headers (and give the right word and sink), and for the orders that fail the failing header.
  python3 wforder_card_v1.py PORT [--orders 30]"""
import os, sys, random, datetime
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import wfsrcid_card_v3 as sc
FAILED = [[(12, 4), (2, 3), (14, 2), (10, 0), (0, 5), (4, 7), (8, 1)],
          [(8, 5), (10, 2), (4, 3), (2, 7), (12, 0), (14, 1), (6, 6), (0, 4)],
          [(10, 1), (2, 7), (14, 2), (4, 6), (12, 0), (6, 5), (0, 4), (8, 3)],
          [(4, 5), (14, 0), (12, 3), (10, 4), (8, 7), (6, 2), (2, 6), (0, 1)],
          [(14, 6), (4, 2), (6, 3), (8, 1), (10, 0), (2, 5), (0, 4), (12, 7)]]
def orders(L, n, seed):
    out = [list(L), list(reversed(L))] + [L[k:] + L[:k] for k in range(1, len(L))]
    rnd = random.Random(seed)
    for _ in range(n):
        p = list(L); rnd.shuffle(p); out.append(p)
    seen = []; [seen.append(o) for o in out if o not in seen]; return seen
def main():
    a = sys.argv[1:]; n = int(a[a.index('--orders') + 1]) if '--orders' in a else 30
    port = next((x for x in a if not x.startswith('--') and not x.isdigit()), '/dev/ttyUSB1')
    import wfgrid_host_v1 as v1, wfgrid_host_v3 as v3
    card = v3.Card(v1.Port(port)); v1.show_id(card); out = []
    def say(s): print(s, flush=True); out.append(s)
    say('== header order test, wfsrcid_16x4, card %s, %s ==' % (port, datetime.datetime.now().strftime('%Y-%m-%d %H:%M')))
    tot_lock = tot_run = 0
    for ci, L in enumerate(FAILED):
        O = orders([(s, i, 7) for s, i in L], n, 100 + ci); prog = sc.Prog([(sc.BASEMAP, o, sc.B14) for o in O]); res = []
        for sid in range(len(O)):
            for ad, dt in prog.per_run(sid, 0): card.w(ad, dt)
            r = card.go(0); res.append(r)
        okl = [i for i, r in enumerate(res) if r['status'] & 1]
        good = [i for i in okl if res[i]['status'] == 3 and res[i]['word'] == prog.expect(i, 0) and res[i]['sink'] == sc.BASEMAP[O[i][-1][1]]]
        fh = {}
        for i, r in enumerate(res):
            if not r['status'] & 1: fh[r['fail']] = fh.get(r['fail'], 0) + 1
        say('case %d (%d sources): %d orders tried, %d lock all headers, %d of those with the right word and sink; failing header of the others %s; original order %s, reversed %s' % (ci + 1, len(L), len(O), len(okl), len(good), dict(sorted(fh.items())), 'locks' if 0 in okl else 'refused', 'locks' if 1 in okl else 'refused'))
        if okl: say('   first order that locks: %s' % [(s, i) for s, i, p in O[okl[0]]])
        tot_lock += len(okl); tot_run += len(O)
    say('ORDER TEST: %d of %d runs locked in total' % (tot_lock, tot_run))
    open(os.path.join(HERE, 'wforder_card_results.txt'), 'a').write('\n'.join(out) + '\n')
if __name__ == '__main__': main()
