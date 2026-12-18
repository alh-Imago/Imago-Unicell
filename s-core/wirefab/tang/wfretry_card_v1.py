#!/usr/bin/env python3
"""wfretry_card_v1.py (ledger #2082): RETRY AFTER A REFUSAL, host side, on the plugboard build wfsrcid_16x4 loaded on the card (item 12a). The run reports the header that failed (fail index k); the loader then tries again with the order changed. Two rules are compared on the same cases, each with at most T tries (default 12):
  FRONT   the refused header moves to the front of the list (the path that could not be placed gets the empty grid), the rest keep their order;
  RANDOM  a new random order each try (the baseline: what luck alone gives).
Cases: the five refused runs of #2080 / #2081 and N random permutations of 8 sources to 8 IDs (default 40, seed 7), all by port 7. Per rule: runs that lock within T tries, mean and largest number of tries of those, and the runs that never lock. Every locked run is checked for the right word and sink.
  python3 wfretry_card_v1.py PORT [--tries 12] [--n 40]"""
import os, sys, random, datetime
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import wfsrcid_card_v3 as sc
from wforder_card_v1 import FAILED
def run_once(card, order):
    prog = sc.Prog([(sc.BASEMAP, order, sc.B14)])
    for ad, dt in prog.per_run(0, 0): card.w(ad, dt)
    r = card.go(0); ok = bool(r['status'] == 3 and r['word'] == prog.expect(0, 0) and r['sink'] == sc.BASEMAP[order[-1][1]]); return r, ok
def solve(card, L, rule, T, rnd):
    order = [(s, i, 7) for s, i in L]
    for t in range(1, T + 1):
        r, ok = run_once(card, order)
        if r['status'] & 1: return t, ok
        if rule == 'FRONT': k = r['fail']; order = [order[k]] + order[:k] + order[k + 1:]
        else: order = list(order); rnd.shuffle(order)
    return None, False
def main():
    a = sys.argv[1:]; T = int(a[a.index('--tries') + 1]) if '--tries' in a else 12; n = int(a[a.index('--n') + 1]) if '--n' in a else 40
    port = next((x for x in a if not x.startswith('--') and not x.isdigit()), '/dev/ttyUSB1')
    import wfgrid_host_v1 as v1, wfgrid_host_v3 as v3
    card = v3.Card(v1.Port(port)); v1.show_id(card); out = []
    def say(s): print(s, flush=True); out.append(s)
    say('== retry test, wfsrcid_16x4, card %s, up to %d tries, %s ==' % (port, T, datetime.datetime.now().strftime('%Y-%m-%d %H:%M')))
    rnd = random.Random(7); cases = [('refused %d' % (k + 1), L) for k, L in enumerate(FAILED)]
    for k in range(n):
        I = list(range(0, 16, 2)); J = list(range(8)); rnd.shuffle(I); rnd.shuffle(J); cases.append(('random %d' % (k + 1), list(zip(I, J))))
    bad = 0
    for rule in ('FRONT', 'RANDOM'):
        rr = random.Random(11); res = [(name, solve(card, L, rule, T, rr)) for name, L in cases]
        okc = [(nm, t) for nm, (t, ok) in res if t is not None and ok]; wrong = [nm for nm, (t, ok) in res if t is not None and not ok]; never = [nm for nm, (t, ok) in res if t is None]
        bad += len(wrong)
        say('%-6s %d of %d cases lock within %d tries (first try: %d); tries of the locked ones: mean %.1f, largest %d; never: %s; locked with a wrong word or sink: %s' % (rule, len(okc), len(cases), T, sum(1 for _, t in okc if t == 1), sum(t for _, t in okc) / max(1, len(okc)), max([t for _, t in okc] or [0]), never or 'none', wrong or 'none'))
        say('       the five refused runs: ' + ', '.join('%s %s' % (nm, t if t else 'never') for nm, (t, ok) in res[:5]))
    say('RETRY TEST DONE wrong=%d' % bad)
    open(os.path.join(HERE, 'wfretry_card_results.txt'), 'a').write('\n'.join(out) + '\n')
if __name__ == '__main__': main()
