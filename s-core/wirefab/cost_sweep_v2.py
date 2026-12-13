#!/usr/bin/env python3
"""cost_sweep_v2.py - cost_sweep_v1 on many_exp_v11, argument --nodeb 1 = nodes on bank A only (ledger #1977). Was cost_sweep_v1.py - what if the combined two-bank cell were CHEAPER? (ledger #1976). Both layouts use the same cell: B1 = it on every site, B1/3 = it on a 1-in-3 lattice with wire-only two-bank cells (174 Xilinx LUT) elsewhere. The combined cell cost is a free parameter (500 = measured, wf_mut2_v4 VIA=1; 250-330 = break-even range found in #1970; these cheaper cells are NOT designed or built - the number is an assumption). Model only (many_exp_v10 machinery, touching, vertical link, 238,880 Xilinx LUT, same placer and programs).
  cap  : capacity - programs loaded of those asked (K asked per run, SEEDS runs), for programs 8 sources/0 relay and 4 sources/8 relay
  tol  : placement tolerance as placement_tol_v1 (T2: one more program after the fabric is loaded to a share of the layout's own capacity measured here; T1 pins in a radius-3 window)
Usage: python3 cost_sweep_v1.py cap 250 330 400 500   |   python3 cost_sweep_v1.py tol 250 [--trials 100]"""
import sys, os, argparse
import many_exp_v11 as M
import placement_tol_v2 as T
here = os.path.dirname(os.path.abspath(__file__))
PROGS = [(8, 0), (4, 8)]

def set_cost(c):
    M.set_via(True, True); M.COST = {'P': (265, 59), 'B1': (c, 174), 'B2': (717, 174)}

def capacity(design, ns, dp, K, seeds):
    M.S_ = ns; M.DEPTH = dp; M.TOUCH = 1
    rs = [M.run(design, s, K) for s in range(seeds)]
    return rs[0], sum(r['loaded'] for r in rs) / float(seeds)

def main():
    ap = argparse.ArgumentParser(); ap.add_argument("mode"); ap.add_argument("costs", nargs="+", type=int); ap.add_argument("--trials", type=int, default=100); ap.add_argument("--K", type=int, default=80); ap.add_argument("--seeds", type=int, default=4); ap.add_argument("--nodeb", type=int, default=0); x = ap.parse_args(); M.NODEB = bool(x.nodeb)
    out = []
    for c in x.costs:
        set_cost(c); caps = {}
        out.append("## combined cell cost %d Xilinx LUT (wire two-bank 174)" % c)
        for ns, dp in PROGS:
            for d in ('B1', 'B1/3'):
                r0, mean = capacity(d, ns, dp, x.K, x.seeds); caps[(d, ns, dp)] = mean
                out.append("cap  %d src/%d relay  %-5s %2dx%-2d cells %4d combined %4d  LUT %6d  programs per run %5.1f (of %d asked)" % (ns, dp, d, r0['W'], r0['W'], r0['cells'], r0['cap'], r0['lut'], mean, x.K)); print(out[-1], flush=True)
        if x.mode == 'tol':
            for ns, dp in PROGS:
                T.M.S_ = ns; T.M.DEPTH = dp
                for d in ('B1', 'B1/3'):
                    t1 = 100.0 * sum(T.trial(d, s, 3, 0)[0] for s in range(x.trials)) / x.trials
                    row = []
                    for p in (25, 50, 75, 100):
                        n = int(round(caps[(d, ns, dp)] * p / 100.0)); ok = sum(T.trial(d, 1000 + s, 12, n)[0] for s in range(x.trials)); row.append("%d%%(%d): %.1f" % (p, n, 100.0 * ok / x.trials))
                    out.append("tol  %d src/%d relay  %-5s T1 R=3: %.1f | T2 load share(programs): %s" % (ns, dp, d, t1, " | ".join(row))); print(out[-1], flush=True)
    open(os.path.join(here, "cost_sweep_results_v2_nb%d_%s_%s.txt" % (x.nodeb, x.mode, "_".join(map(str, x.costs)))), "w").write("\n".join(out) + "\n")
if __name__ == "__main__": main()
