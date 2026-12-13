#!/usr/bin/env python3
"""layers_same_cells_v1.py (ledger #1978): does a second layer allow more paths? Same grid (cells), same programs, same placer (many_exp_v11, touching allowed): one plane (P1, through paths) against two layers with the vertical link (B1, nodes on either bank) and two layers with nodes on bank A only (B1 NB1). Programs loaded of K asked, mean per run. Model only. Usage: python3 layers_same_cells_v1.py [W] [K] [seeds]"""
import sys, random
import many_exp_v11 as M
W = int(sys.argv[1]) if len(sys.argv) > 1 else 21; K = int(sys.argv[2]) if len(sys.argv) > 2 else 60; SEEDS = int(sys.argv[3]) if len(sys.argv) > 3 else 4
M.set_via(True, True); M.TOUCH = 1
def loaded(kind, ns, dp, seed):
    M.S_ = ns; M.DEPTH = dp; M.NODEB = kind == 'two_nb1'
    one = kind == 'one'
    fab = M.LFab9(W, W, seed, banks=not one, two_cores=False, via=(M.VIA and not one), **({'through': True} if one else {}))
    fab.cap = None; fab.io_any = False; rnd = random.Random(seed); n = 0
    for i in range(K):
        p, d = M.load_program(fab, 'p%d' % i, W, rnd, 100)
        if p: n += 1
    return n
print("grid %dx%d = %d cells, %d programs asked, %d runs" % (W, W, W * W, K, SEEDS))
print("%-26s | 8 src + 7 compute | 4 src + 11 compute" % "cell")
for kind, name in (('one', 'one plane'), ('two', 'two layers + link'), ('two_nb1', 'two layers, nodes on A')):
    row = []
    for ns, dp in ((8, 0), (4, 8)): row.append("%5.1f" % (sum(loaded(kind, ns, dp, s) for s in range(SEEDS)) / float(SEEDS)))
    print("%-26s | %-17s | %s" % (name, row[0], row[1]), flush=True)
