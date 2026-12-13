"""breakeven_v1.py - ledger #1970: universal two-layer cell (B1 everywhere) at LOWER per-cell cost, to find the cost at which it matches B1/3 (500 LUT combined cell + 174 wire cell). usage: python3 breakeven_v1.py NSRC DEPTH COST [COST...] ; model only, many_exp_v8 placer, k=40, seeds 1-6"""
import sys; sys.path.insert(0, '.')
import many_exp_v8 as M
M.set_via(True, True); M.S_ = int(sys.argv[1]); M.DEPTH = int(sys.argv[2])
for c in sys.argv[3:]:
    c = int(c); M.COST['B1'] = (c, 174)
    tot = 0; W = None
    for seed in range(1, 7):
        r = M.run('B1', seed, 40); tot += r['loaded']; W = r['W']
    print('nsrc', sys.argv[1], 'depth', sys.argv[2], 'universal cell', c, 'LUT -> grid', W, 'x', W, 'loaded', tot, 'of 240 (%.1f %%)' % (tot / 2.4), flush=True)
