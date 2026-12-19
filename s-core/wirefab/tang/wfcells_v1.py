#!/usr/bin/env python3
"""wfcells_v1.py (ledger #2101): the CELL LIST of each route in the RTL simulation (gen_grid_v33 --cells, wfgrid_sim_v31). The 8 runs of wfroutes_v3.py plus M1 (two headers in one run) on the design with the cell lists; after each run the testbench reads the lock flags of every cell straight from the grid (L, ground truth) and the card-side cell lists with the command C n (n = 0..3).
Per run it checks:
  1  the lists of the routes the table shows as HELD, together, are exactly the locked cells of the grid (nothing missing, nothing extra)
  2  the lists of two different routes share no lock bit
  3  every valid route's list is ONE connected chain of cells (hex neighbours) that touches the source cell and the sink cell (the source and the sink do not lock themselves, only the cells between)
  4  the table (T) is what wfroutes_v3 expects (the cell lists did not disturb it)
  python3 wfcells_v1.py"""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import wfgrid_sim_v31 as simm
import wfhold_v1 as h
import wfroutes_v3 as r3
W, H = 6, 4
RUNS = list(r3.R) + [('M1  HOLD: two headers in ONE run (source 0 -> ID 3, source 3 -> ID 9)', {0: (r3.A(1), 1), 3: (r3.B(2), 1)}, [r3.ent(0, 6, 3, 0), r3.ent(3, 6, 9, 1)], r3.HOLD, 0, 0, {0: (0, 19, 1), 1: (3, 22, 1)}, False)]
def parse(out):
    res = []; cur = None
    for ln in out.splitlines():
        p = ln.split()
        if not p: continue
        if p[0] == 'T': cur = {'t': r3.parse_t(ln + '\n')[0] if False else None, 'raw': [int(x) for x in p[1:]], 'c': {}, 'l': None}; res.append(cur)
        elif p[0] == 'L' and cur is not None: cur['l'] = int(p[1], 16)
        elif p[0] == 'C' and cur is not None: cur['c'][int(p[1])] = (int(p[2]), int(p[3], 16), int(p[4], 16))
    return res
DQR = [(1, 0), (1, -1), (0, -1), (-1, 0), (-1, 1), (0, 1)]
def nbrs(c):
    q, r = c % W, c // W; o = set()
    for dq, dr in DQR:
        nq, nr = q + dq, r + dr
        if 0 <= nq < W and 0 <= nr < H: o.add(nr * W + nq)
    return o
def chain_ok(cells, s, k):
    cs = {c for c in range(W * H) if (cells >> c) & 1}
    if not cs or not (nbrs(s) & cs) or not (nbrs(k) & cs): return False
    seen = {min(cs)}; todo = [min(cs)]
    while todo:
        x = todo.pop()
        for y in nbrs(x) & cs - seen: seen.add(y); todo.append(y)
    return seen == cs
def vec(a, b):
    """interleaved lock bits: bit 2k = slot a of cell k, bit 2k+1 = slot b"""
    v = 0
    for k in range(64):
        if (a >> k) & 1: v |= 1 << (2 * k)
        if (b >> k) & 1: v |= 1 << (2 * k + 1)
    return v
def main():
    d = simm.Design(W, H, kinds=h.KINDS, watch=40, anysink=True, idcell=True, hold=True, routes=True, tol=True, stream=True, cells=True); lines = []
    for r in RUNS: lines += r3.run(r[1], r[2], r[3], r[4], r[5]) + ['L'] + ['C %d' % n for n in range(4)]
    out = d._exec(lines, 0); qs = simm.parse_q(out, None, []); runs = parse(out)
    if len(runs) != len(RUNS): print(out[-1500:]); raise SystemExit('simulation gave %d runs for %d' % (len(runs), len(RUNS)))
    bad = 0
    for r, run in zip(RUNS, runs):
        tab = {}
        for i in range(8):
            f, s, k = run['raw'][3 * i:3 * i + 3]
            if f & 128: tab[i] = (s, k, (f >> 6) & 1)
        ok_t = tab == r[6]
        held = 0; seen = 0; ok_dis = True; ok_in = True; lists = {}
        for n in range(4):
            fl, a, b = run['c'][n]; v = vec(a, b); lists[n] = v
            if n in tab:
                s, k, hd = tab[n]
                if hd:
                    if held & v: ok_dis = False
                    held |= v
                cells = (a | b)
                if not chain_ok(cells, s, k): ok_in = False
        ok_union = (held == run['l'])
        ok = ok_t and ok_union and ok_dis and ok_in; bad += not ok
        print('%-56s table %s  locked cells %d  lists %s  union %s disjoint %s chain from source to sink %s  %s' % (r[0], 'ok' if ok_t else 'WRONG', bin(run['l']).count('1'), {n: bin(v).count('1') for n, v in lists.items() if n in tab}, ok_union, ok_dis, ok_in, 'OK' if ok else 'FAILED'))
    print('CELLS RESULT %s runs=%d bad=%d' % ('PASS' if not bad else 'FAIL', len(RUNS), bad)); sys.exit(1 if bad else 0)
if __name__ == '__main__': main()
