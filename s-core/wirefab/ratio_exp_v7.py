#!/usr/bin/env python3
"""ratio_exp_v7.py - ledger #1953: the equal-area comparison redone with the REAL synthesised cell sizes: the lattice (64 two-layer routing cells
193 LUT4 + 32 compute cells 98) is 15,488 LUT4, which is about 250 plain wire cells (62 LUT4), i.e. an 18 x 14 single-layer grid, not 17 x 12.
Same circuits as ratio_exp_v5.py (model only). Writes ratio_results_v7.txt."""
import ratio_exp_v6 as R
NS = R.NS
out = ["several circuits (A+B)^C, circuits all correct out of %d seeds; sink on any face; model only" % NS,
       "%-44s | " % "row" + " | ".join("k=%d L=%-3s" % (k, "all" if L == 99 else L) for L in (4, 99) for k in (1, 2, 3, 4))]
for label, W, H, kind in (("12x8 Hex-N lattice, compute cell blocks (98 LUT4 work cell)", 12, 8, 'hexn'), ("18x14 one layer (same LUT4 as the lattice)", 18, 14, 'one')):
    cells = []
    for L in (4, 99):
        for k in (1, 2, 3, 4):
            res = [R.one_run(W, H, k, L, s, kind, False, False) for s in range(NS)]
            cells.append("%2d/%d%s" % (sum(1 for r in res if r and r['ok']), NS, "*" if any(r is None for r in res) else " "))
    out.append("%-44s | " % label + " | ".join("%-9s" % c for c in cells)); print(out[-1], flush=True)
txt = "\n".join(out); open("ratio_results_v7.txt", "w").write(txt + "\n")
