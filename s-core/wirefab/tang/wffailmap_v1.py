#!/usr/bin/env python3
"""wffailmap_v1.py (ledger #2109): the FAILURE MAP in the RTL simulation (gen_grid_v35 --failmap, wfgrid_sim_v34, 6 x 4). One route (source 0 -> ID 3 -> sink 19) is set up with one or more cells dead from the first clock (the card's kill command). After the run the host reads X (byte 0x58): valid flag, header number, source, destination, the wave marks of every cell (the cells the scout wave passed through) and the locks. From these the host works out the SUSPECTS: cells that are not marked, not locked by a route and have a marked neighbour.
Scenarios: S0 nothing dead (no failure: valid 0); S1 sink 19 dead; S2 source 0 dead; S3 the four neighbours of sink 19 dead (13, 14, 18, 20: the sink is alive but walled off); S4 cells 7 and 8 dead (the route has to go round, no failure expected); S5 the ID does not exist (nobody answers).
What the map is: a dead cell (outputs silenced) still RECEIVES the wave, so it is MARKED but passes nothing on; the cells behind it stay unmarked. The wave is stopped (halt) when the destination answers, so a header whose destination ANSWERED but whose way back failed shows a partial wave (flag bit 6 = 1); when nobody answers the wave floods everything it can reach. The host reads: POCKET = unmarked, unlocked cells other than the source; RING = marked cells next to the pocket (the candidates for the break). A dead source marks nothing at all.
Checks: S0 and S4 valid 0; S1 valid 1 (answered flag printed); S2 valid 1, not answered, nothing marked; S3 valid 1, not answered, pocket = {19}, ring = the four dead cells; S5 valid 1, not answered, pocket empty.
  python3 wffailmap_v1.py"""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
os.environ['WF_FAILMAP'] = '1'; os.environ['WF_KILLABLE'] = '1'
import wfgrid_sim_v34 as simm
import wfhold_v1 as h
import wfroutes_v3 as r3
import wfcells_v1 as c1
W, H = 6, 4
SC = [r3.ent(0, 6, 3, 1)]; WD = {0: (r3.A(1), 1)}
SCEN = [('S0 nothing dead', set()), ('S1 sink 19 dead', {19}), ('S2 source 0 dead', {0}), ('S3 neighbours of sink 19 dead (13 14 18 20)', {13, 14, 18, 20}), ('S4 cells 7 and 8 dead, route goes round', {7, 8}), ('S5 the ID does not exist', set())]
def cells(m): return {c for c in range(W * H) if (m >> c) & 1}
def parse_x(out):
    for ln in out.splitlines():
        p = ln.split()
        if p and p[0] == 'X': return dict(valid=int(p[1]), ans=int(p[2]), hdr=int(p[3]), src=int(p[4]), dst=int(p[5]), marks=int(p[6], 16), locks=int(p[7], 16))
def main():
    d = simm.Design(W, H, kinds=h.KINDS, watch=40, anysink=True, idcell=True, hold=True, routes=True, tol=True, stream=True, killable=True, failmap=True)
    bad = 0
    for name, dead in SCEN:
        mask = sum(1 << c for c in dead)
        sc = [r3.ent(0, 6, 7 if name.startswith('S5') else 3, 1)]
        setup = r3.run(WD, sc, r3.HOLD, 0, 0)
        lines = ['Z', 'K %x 0' % mask] + setup[:-2] + ['G %02x' % r3.HOLD, 'T', 'X']
        out = d._exec(lines, 0); x = parse_x(out); q = simm.parse_q(out, None, [])
        if x is None: print(out[-800:]); raise SystemExit('no X reply')
        marked, locked = cells(x['marks']), cells(x['locks'])
        pocket = {c for c in range(W * H) if c not in marked and c not in locked and c != x['src']} if x['valid'] else set()
        ring = {c for c in marked if c1.nbrs(c) & pocket}
        if name.startswith(('S0', 'S4')): ok = x['valid'] == 0 and q[0]['status'] == 3
        elif name.startswith('S1'): ok = x['valid'] == 1 and x['src'] == 0
        elif name.startswith('S2'): ok = x['valid'] == 1 and x['src'] == 0 and not x['ans'] and not marked
        elif name.startswith('S3'): ok = x['valid'] == 1 and not x['ans'] and pocket == {19} and ring == dead
        else: ok = x['valid'] == 1 and not x['ans'] and not pocket
        bad += not ok
        print('%-44s run status %d  X valid %d answered %d src %d dst %d  marked %d cells  pocket %s  ring %s  %s' % (name, q[0]['status'], x['valid'], x['ans'], x['src'], x['dst'], len(marked), sorted(pocket), sorted(ring), 'OK' if ok else 'FAIL'))
    print('FAILMAP RESULT %s scenarios=%d bad=%d' % ('PASS' if not bad else 'FAIL', len(SCEN), bad)); sys.exit(1 if bad else 0)
if __name__ == '__main__': main()
