#!/usr/bin/env python3
"""wfgrid_plug_host_v1.py (ledger #2012): the PLUGBOARD test for a grid built from source-only (S) cells on the top row, sink-only (K) cells on the bottom row and plain wire cells between (wfplug_16x4: 16 x 4, 8 inputs at cells 0 2 .. 14, 8 outputs at cells 49 51 .. 63).
  python3 wfgrid_plug_host_v1.py PORT [--n 8] [--w 16 --h 4] [--seeds 10] [--locks A,B] [--lockmap STR]   on the card (build_wfgrid_v3.sh DIR; run_wfgrid_v4.sh DIR)
  python3 wfgrid_plug_host_v1.py --sim [..]                              the same test on the RTL simulation of the same grid (the numbers to compare the card with)
Tests (each run = one header script, G, one result): A) every input to every output alone (n x n runs): all headers locked, the sink word must be the input's 8-bit word;
B) m connections at once (random distinct inputs to distinct outputs, one try each, seeds 0..): headers locked of m (status bit 0 = all locked; if not, the number of the first header that failed is printed), and the word of the LAST header's sink (the only sink the grid top reads) must be right.
Each input cell k streams the word (k * 37 + 11) & 255 (8 bits, CONFIG = 7). Results are appended to wfgrid_plug_results_card.txt (card) or wfgrid_plug_results_sim.txt (--sim); wfgrid_plug_results.txt is the committed simulation record of #2012 to #2014."""
import os, sys, random, datetime
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)

class PlugProg:
    """RAM words for the grid top: SCRIPT (0x00+h, one entry per header), TABLES 0x40+c (unused, 0), SOURCES 0x80+c, CONFIG 0xC0 = 7 (8 bits)"""
    def __init__(self, ncell, ins, scen): self.n, self.ins, self.scen = ncell, ins, scen
    def word(self, cell): return (cell * 37 + 11) & 255
    def fixed(self): return [(0x40 + k, 0) for k in range(self.n)] + [(0x80 + k, self.word(k) if k in self.ins else 0) for k in range(self.n)] + [(0xC0, 7)]
    def per_run(self, sid, _):
        L = self.scen[sid]; return [(h, d | (s << 8) | (2 << 18) | ((1 << 31) if h == len(L) - 1 else 0)) for h, (s, d) in enumerate(L)]
    def expect(self, sid, _): return self.word(self.scen[sid][-1][0])

def scenarios(n, W, H, seeds):
    ins = [2 * i for i in range(n)]; outs = [(H - 1) * W + 2 * j + 1 for j in range(n)]
    A = [[(ins[i], outs[j])] for i in range(n) for j in range(n)]; B = []
    for m in range(2, n + 1):
        for s in range(seeds):
            rnd = random.Random(500 + s); I = rnd.sample(range(n), m); O = rnd.sample(range(n), m); B.append([(ins[i], outs[j]) for i, j in zip(I, O)])
    return ins, outs, A, B

def run_card(card, prog, count):
    for a, d in prog.fixed(): card.w(a, d)
    R = []
    for sid in range(count):
        for a, d in prog.per_run(sid, 0): card.w(a, d)
        R.append(card.go(0))
    return R

def main():
    a = sys.argv[1:]; sim = '--sim' in a
    def opt(name, d): return int(a[a.index(name) + 1]) if name in a else d
    n, W, H, seeds = opt('--n', 8), opt('--w', 16), opt('--h', 4), opt('--seeds', 10)
    ins, outs, A, B = scenarios(n, W, H, seeds); scen = A + B; prog = PlugProg(W * H, ins, scen); out = []
    def say(s): print(s, flush=True); out.append(s)
    if sim:
        import wfgrid_sim_v6 as simm; lm = a[a.index('--lockmap') + 1] if '--lockmap' in a else None; lk = tuple(int(v) for v in a[a.index('--locks') + 1].split(',')) if '--locks' in a else (1, 1)
        kinds = ''.join('S' if c in ins else 'K' if c in outs else 'W' for c in range(W * H)); d = simm.Design(W, H, kinds=kinds, watch=40, locks=lk, lockmap=lm)
        R = d.run(prog, [(i, 0) for i in range(len(scen))]); src = "RTL simulation of the grid (kinds %s, lock slots %d+%d%s)" % ((kinds,) + lk + ((", lockmap %s" % lm) if lm else "",))
    else:
        import wfgrid_host_v1 as v1, wfgrid_host_v3 as v3
        port = next((x for x in a if not x.startswith('--') and not x.isdigit()), '/dev/ttyUSB1'); card = v3.Card(v1.Port(port)); v1.show_id(card); R = run_card(card, prog, len(scen)); src = "card %s" % port
    say("== plugboard %d x %d, %d inputs / %d outputs, %s, %s ==" % (W, H, n, n, src, datetime.datetime.now().strftime("%Y-%m-%d %H:%M")))
    goodA = [r['status'] & 1 and r['status'] & 2 and not r['stalled'] and r['word'] == prog.expect(i, 0) for i, r in enumerate(R[:len(A)])]
    say("A  every input to every output alone: %d of %d lock and deliver the right word; header phase %d to %d clocks, data phase %d to %d clocks" % (sum(map(bool, goodA)), len(A), min(r['setup'] for r in R[:len(A)]), max(r['setup'] for r in R[:len(A)]), min(r['data'] for r in R[:len(A)]), max(r['data'] for r in R[:len(A)])))
    for i, g in enumerate(goodA):
        if not g: say("   FAILED: %d to %d: status %d word %08x header %d fail %d" % (A[i][0][0], A[i][0][1], R[i]['status'], R[i]['word'], R[i]['setup'], R[i]['fail']))
    k = len(A)
    for m in range(2, n + 1):
        rr = R[k:k + seeds]; sc = B[k - len(A):k - len(A) + seeds]; k += seeds
        locked = sum(1 for r in rr if r['status'] & 1)
        good = sum(1 for i, r in enumerate(rr) if (r['status'] & 1) and (r['status'] & 2) and not r['stalled'] and r['word'] == (( sc[i][-1][0] * 37 + 11) & 255))
        failed_h = [r['fail'] for r in rr if not r['status'] & 1]
        say("B  %d at once, %d seeds: all %d locked in %d runs; the last sink's word right in %d runs%s" % (m, seeds, m, locked, good, ("; first failed header (number) in the others: %s" % failed_h) if failed_h else ""))
    open(os.path.join(HERE, 'wfgrid_plug_results_sim.txt' if sim else 'wfgrid_plug_results_card.txt'), 'a').write('\n'.join(out) + '\n')

if __name__ == "__main__": main()
