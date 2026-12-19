#!/usr/bin/env python3
"""wfcellstate_retry_sim_v1.py (ledger #2118): the one-retry rule (wfcellstate_v2.py) in the RTL simulation (6 x 4, same design as wfcellstate_sim_v1.py). Source 0 -> ID 3 -> sink 19.
  D  DEAD SINK: sink 19 retired (K); run 1 fails with answered = 1: action retry, nobody blamed; run 2 (same header) fails again with answered = 1: the SINK is dead and retired; the other cells stay ok.
  E  SINK ALIVE after a transient: run 1 with sink 19 retired fails (answered = 1: retry); the cell is revived (L, a resting cell); run 2 succeeds: sink alive, nobody blamed, no strikes left.
  F  A different failure between the two answered failures resets the pending retry: answered failure, then a dead-source failure (nothing marked), then an answered failure again = a first failure again (retry), not a dead sink.
  python3 wfcellstate_retry_sim_v1.py"""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import wfcellstate_sim_v1 as b
import wfcellstate_v2 as cs2
simm, h, r3, c1 = b.simm, b.h, b.r3, b.c1
W, H, key, SINK = b.W, b.H, (0, 3), 19
def main():
    d = simm.Design(W, H, kinds=h.KINDS, watch=40, anysink=True, idcell=True, hold=True, routes=True, tol=True, stream=True, cells=True, killable=True, failmap=True, cellstate=True)
    setup = r3.run(b.WD, b.SC, r3.HOLD, 0, 0)[:-2]; bad = 0
    def chk(name, ok, info=''):
        nonlocal bad; bad += not ok; print('%-74s %s  %s' % (name, 'OK' if ok else 'FAIL', info))
    ks = 1 << SINK
    # D
    st = cs2.CellStates(W, H, c1.nbrs, None)
    out = d._exec(['Z', 'K %x 0' % ks] + setup + b.go() + b.probe() + ['K %x 0' % ks] + b.go() + b.probe(), 0)
    x, mk, ep, lst = b.parse_probe(out, 0); r1 = st.after_run(key, x, epoch=ep, mask=mk, sink=SINK)
    x, mk, ep, lst = b.parse_probe(out, 1); r2 = st.after_run(key, x, epoch=ep, mask=mk, sink=SINK)
    chk('D1 first answered failure: action retry, nobody blamed, nothing retired', r1['action'] == 'retry once' and not r1['blamed'] and not r1['retire'] and not r1['dead'], str(r1))
    chk('D2 the retry fails again: the sink is DEAD and retired; no other cell touched', r2['retire'] == [SINK] and st.dead() == {SINK} and not st.suspect(), str(r2))
    # E
    st = cs2.CellStates(W, H, c1.nbrs, None)
    out = d._exec(['Z', 'K %x 0' % ks] + setup + b.go() + b.probe() + ['R %x' % ks] + b.go() + b.probe(), 0)
    x, mk, ep, lst = b.parse_probe(out, 0); r1 = st.after_run(key, x, epoch=ep, mask=mk, sink=SINK)
    x, mk, ep, lst = b.parse_probe(out, 1); r2 = st.after_run(key, x, {0: lst}, epoch=ep, mask=mk, sink=SINK)
    chk('E1 first failure answered: retry', r1['action'] == 'retry once', str(r1))
    chk('E2 the retry succeeds: sink alive, nobody blamed, nothing dead or suspect', r2['event'].startswith('ok after an answered') and not st.dead() and not st.suspect() and not st.answered and st.strikes[SINK] == 0, str(r2))
    # F
    st = cs2.CellStates(W, H, c1.nbrs, None)
    out = d._exec(['Z', 'K %x 0' % ks] + setup + b.go() + b.probe() + ['Z', 'K 1 0'] + b.go() + b.probe() + ['Z', 'K %x 0' % ks] + b.go() + b.probe(), 0)
    rs = []
    for i in range(3):
        x, mk, ep, lst = b.parse_probe(out, i); rs.append(st.after_run(key, x, epoch=ep, mask=mk, sink=SINK))
    chk('F1 answered, then a dead source, then answered again: the last is a FIRST failure (retry), not a dead sink', rs[0]['action'] == 'retry once' and rs[1]['event'] == 'source dead' and rs[2]['action'] == 'retry once' and SINK not in st.dead(), str([r['event'][:30] for r in rs]))
    print('RETRY SIM RESULT %s checks=%d bad=%d' % ('PASS' if not bad else 'FAIL', 5, bad)); sys.exit(1 if bad else 0)
if __name__ == '__main__': main()
