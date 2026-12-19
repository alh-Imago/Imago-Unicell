#!/usr/bin/env python3
"""wfcellso_v1.py (ledger #2103): the ROUTE RECORD AS OFFSETS in the RTL simulation (gen_grid_v34 --celloffs, wfgrid_sim_v32). The 8 runs of wfroutes_v3 plus M1 (two headers in one run) as in wfcells_v1.py. The 88-bit record of each route (first cell, in-face, bank, truncated, hops, 3 bits a hop) is decoded here on the host by walking from the source cell with the hex neighbour table, and compared with the REAL locks of the grid (testbench command L). Per run:
  1  the cells the records of the HELD routes decode to (cell, bank) together are exactly the locked cell slots of the grid
  2  two routes never share a (cell, bank)
  3  every record decodes to a chain that starts next to its source and ends next to its sink, not truncated, no walker overrun
  4  the table (T) is what wfroutes_v3 expects
  python3 wfcellso_v1.py"""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import wfgrid_sim_v32 as simm
import wfhold_v1 as h
import wfroutes_v3 as r3
import wfcells_v1 as c1
W, H = 6, 4
DQR = c1.DQR
def decode(rec, w, hh, src):
    """rec: the 88-bit record. Returns (cells, bank, truncated, ok) where cells is the ordered list of cells from the first one."""
    first = (rec >> 82) & 63; inf = (rec >> 79) & 7; bank = (rec >> 78) & 1; tr = (rec >> 77) & 1; cnt = (rec >> 72) & 31; offs = rec & ((1 << 72) - 1)
    if cnt == 0: return [], bank, tr, True, 0
    cells = [first]; face_in = inf; ok = True
    # the first cell must be the neighbour of the source through the face opposite to its in-face
    sq, sr = src % w, src // w; dq, dr = DQR[(face_in + 3) % 6]
    if (sq + dq) + (sr + dr) * w != first or not (0 <= sq + dq < w and 0 <= sr + dr < hh): ok = False
    cur = first
    for i in range(cnt):
        off = (offs >> (3 * (cnt - 1 - i))) & 7
        out = (face_in + off) % 6
        if i == cnt - 1: break
        q, r = cur % w, cur // w; dq, dr = DQR[out]; nq, nr = q + dq, r + dr
        if not (0 <= nq < w and 0 <= nr < hh): ok = False; break
        cur = nr * w + nq; cells.append(cur); face_in = (out + 3) % 6
    return cells, bank, tr, ok, out
def main():
    d = simm.Design(W, H, kinds=h.KINDS, watch=40, anysink=True, idcell=True, hold=True, routes=True, tol=True, stream=True, celloffs=True); lines = []
    for r in c1.RUNS: lines += r3.run(r[1], r[2], r[3], r[4], r[5]) + ['L'] + ['C %d' % n for n in range(4)]
    out = d._exec(lines, 0); runs = c1.parse(out)
    if len(runs) != len(c1.RUNS): print(out[-1500:]); raise SystemExit('simulation gave %d runs for %d' % (len(runs), len(c1.RUNS)))
    bad = 0
    for r, run in zip(c1.RUNS, runs):
        tab = {}
        for i in range(8):
            f, s, k = run['raw'][3 * i:3 * i + 3]
            if f & 128: tab[i] = (s, k, (f >> 6) & 1)
        ok_t = tab == r[6]; held = 0; ok_dis = True; ok_ch = True; info = {}
        for n in range(4):
            fl, a, b = run['c'][n]
            if n not in tab: continue
            s, k, hd = tab[n]; rec = ((a << 64) | b) >> 40
            res = decode(rec, W, H, s)
            cells, bank, tr, ok = res[0], res[1], res[2], res[3]
            v = 0
            for c in cells: v |= 1 << (2 * c + bank)
            end_ok = bool(cells) and ok and not tr and not (fl & 32)
            if end_ok:
                lastc = cells[-1]; out = res[4]; dq, dr = DQR[out]; lq, lr = lastc % W + dq, lastc // W + dr
                end_ok = (0 <= lq < W and 0 <= lr < H and lr * W + lq == k)
            if not end_ok: ok_ch = False
            if hd:
                if held & v: ok_dis = False
                held |= v
            info[n] = len(cells)
        ok_union = (held == run['l']); ok = ok_t and ok_union and ok_dis and ok_ch; bad += not ok
        print('%-56s table %s  locked slots %d  records %s  union %s disjoint %s chain source->sink %s  %s' % (r[0], 'ok' if ok_t else 'WRONG', bin(run['l']).count('1'), info, ok_union, ok_dis, ok_ch, 'OK' if ok else 'FAIL'))
    print('CELLOFFS RESULT %s runs=%d bad=%d' % ('PASS' if not bad else 'FAIL', len(c1.RUNS), bad)); sys.exit(1 if bad else 0)
if __name__ == '__main__': main()
