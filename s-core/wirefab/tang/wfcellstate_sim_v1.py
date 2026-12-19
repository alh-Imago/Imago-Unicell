#!/usr/bin/env python3
"""wfcellstate_sim_v1.py (ledger #2111): the cell states in the RTL simulation (6 x 4, gen_grid_v36 --cells --killable --failmap --cellstate, wfgrid_sim_v35) with the host library wfcellstate_v1.py. One route (source 0 -> ID 3 -> sink 19).
  A  RESTING cells: the four neighbours of sink 19 (13, 14, 18, 20) are retired for the first run (K), the header fails, the failure map blames the ring = those four (SUSPECT, 1 strike each, none dead); the cells come back (L = revive those cells); the retry succeeds: the suspects of that header are cleared (all ok), nothing dead, the log has two entries.
  B DEAD cells: the same four stay retired; the retry fails again with the same ring: 2 strikes = DEAD; the host retires them (K again: the mask is unchanged, so the epoch does not move).
  C the version number (epoch): M after K shows the mask and a higher epoch; L of ONE cell of two removes only that cell and counts the epoch up again; Z clears and counts up; a cell dying in the MIDDLE of a run (testbench command g) changes the mask and the epoch.
  python3 wfcellstate_sim_v1.py"""
import os, sys, json, tempfile
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
os.environ['WF_CELLS'] = '1'; os.environ['WF_KILLABLE'] = '1'; os.environ['WF_FAILMAP'] = '1'; os.environ['WF_CELLSTATE'] = '1'
import wfgrid_sim_v35 as simm
import wfhold_v1 as h
import wfroutes_v3 as r3
import wfcells_v1 as c1
import wfcellstate_v1 as cs
W, H = 6, 4
RING = {13, 14, 18, 20}
SC = [r3.ent(0, 6, 3, 1)]; WD = {0: (r3.A(1), 1)}
def cells(m): return {c for c in range(W * H) if (m >> c) & 1}
def lines_of(out, tag):
    return [ln.split() for ln in out.splitlines() if ln.startswith(tag + ' ')]
def probe(): return ['T', 'X', 'M', 'C 0']
def parse_probe(out, i):
    """the i-th probe (T, X, M, C 0) of one simulation"""
    x = lines_of(out, 'X')[i]; m = lines_of(out, 'M')[i]; c = lines_of(out, 'C')[i]
    xd = dict(valid=int(x[1]), ans=int(x[2]), src=int(x[4]), marked=cells(int(x[6], 16)), locked=cells(int(x[7], 16)))
    return xd, int(m[1], 16), int(m[2]), (cells(int(c[3], 16) | int(c[4], 16)) if xd['valid'] == 0 else set())
def go(): return ['G %02x' % r3.HOLD]
def main():
    d = simm.Design(W, H, kinds=h.KINDS, watch=40, anysink=True, idcell=True, hold=True, routes=True, tol=True, stream=True, cells=True, killable=True, failmap=True, cellstate=True)
    log = os.path.join(tempfile.gettempdir(), 'wfcellstate_sim_log.jsonl')
    if os.path.exists(log): os.remove(log)
    bad = 0; mk = sum(1 << c for c in RING)
    def chk(name, ok, info=''):
        nonlocal bad; bad += not ok; print('%-70s %s  %s' % (name, 'OK' if ok else 'FAIL', info))
    setup = r3.run(WD, SC, r3.HOLD, 0, 0)[:-2]
    # A: resting cells (ONE simulation = one card: the program stays in its RAM between the runs)
    st = cs.CellStates(W, H, c1.nbrs, log); key = (0, 3)
    out = d._exec(['Z', 'K %x 0' % mk] + setup + go() + probe() + ['R %x' % mk] + go() + probe(), 0)
    qs = simm.parse_q(out, None, [])
    x, mask, ep1, lst = parse_probe(out, 0)
    r = st.after_run(key, x, epoch=ep1, mask=mask)
    chk('A1 run 1 fails; failure map blames the ring', r['event'] == 'region cut off' and set(r['blamed']) == RING and not r['retire'], str(r))
    chk('A2 the four cells are SUSPECT, none dead; the card mask holds them', st.suspect() == RING and not st.dead() and cells(mask) == RING, 'mask %s epoch %d' % (sorted(cells(mask)), ep1))
    x, mask2, ep2, lst = parse_probe(out, 1)
    r = st.after_run(key, x, {0: lst}, epoch=ep2, mask=mask2)
    chk('A3 the cells come back (L), retry succeeds: suspects cleared', r['event'] == 'ok' and not st.suspect() and not st.dead() and mask2 == 0 and qs[1]['status'] == 3, 'epoch %d -> %d, cells of the route %s' % (ep1, ep2, sorted(lst)))
    chk('A4 the epoch counted up when the cells were revived', ep2 > ep1)
    # B: dead cells
    st = cs.CellStates(W, H, c1.nbrs, log)
    out = d._exec(['Z', 'K %x 0' % mk] + setup + go() + probe() + ['K %x 0' % mk] + go() + probe(), 0)
    x, mask, epa, lst = parse_probe(out, 0); st.after_run(key, x, epoch=epa, mask=mask)
    x, mask, epb, lst = parse_probe(out, 1); r = st.after_run(key, x, epoch=epb, mask=mask)
    chk('B1 retry fails again: two strikes = DEAD, the host retires them', st.dead() == RING and set(r['retire']) == RING and not st.suspect(), str(r))
    chk('B2 the mask is unchanged by retiring them again, so the epoch does not move', epb == epa and cells(mask) == RING, 'epoch %d, %d' % (epa, epb))
    # C: epoch and mask commands
    out = d._exec(['Z', 'M', 'K 6000 0', 'M'] + r3.run(WD, SC, r3.HOLD, 0, 0)[:-2] + ['G %02x' % r3.HOLD, 'M', 'R 2000', 'M', 'Z', 'M'], 0)
    ms = [(int(p[1], 16), int(p[2])) for p in lines_of(out, 'M')]
    chk('C1 Z: mask 0; K after a run starts: the mask holds cells 13, 14 and the epoch is higher', ms[0][0] == 0 and ms[2][0] == 0x6000 and ms[2][1] > ms[0][1], str(ms[:3]))
    chk('C2 L of cell 13 only: cell 14 stays retired, epoch up', ms[3][0] == 0x4000 and ms[3][1] > ms[2][1], str(ms[3]))
    chk('C3 Z clears all, epoch up', ms[4][0] == 0 and ms[4][1] > ms[3][1], str(ms[4]))
    out = d._exec(['Z', 'M'] + r3.run(WD, SC, r3.HOLD, 0, 0)[:-2] + ['g %02x 40 %x' % (r3.HOLD, 1 << 7), 'M'], 0)
    ms = [(int(p[1], 16), int(p[2])) for p in lines_of(out, 'M')]
    chk('C4 a cell dying in the MIDDLE of a run (cell 7): mask and epoch change', ms[1][0] == (1 << 7) and ms[1][1] > ms[0][1], str(ms))
    n = sum(1 for _ in open(log))
    chk('L  the log holds one entry per run (A: 2, B: 2)', n == 4, '%d entries in %s' % (n, log))
    print('CELLSTATE SIM RESULT %s checks=%d bad=%d' % ('PASS' if not bad else 'FAIL', 11, bad)); sys.exit(1 if bad else 0)
if __name__ == '__main__': main()
