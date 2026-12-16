#!/usr/bin/env python3
"""wffork_card_v1.py (ledger #2038): the fork suite for the card (or the RTL simulation of the same grid): a 5 x 4 general grid of full cells built with gen_grid_v13 --anysink --idcell --fork 14 (fork hardware on cell 14 only).
  python3 wffork_card_v1.py PORT        on the card (the build wffork5x4 loaded)
  python3 wffork_card_v1.py --sim       the same suite on the RTL simulation of the same grid (the numbers to compare the card with)
The add3 program (a + b + c, 16 bits) is placed as in the simulation of #2038 (a@4 x@4 b@8 y@14 c@14, first sink 14) and its result is sent to a SECOND sink cell by a fork header (source role 3 of the header script). The second sink word is read with the serial command S.
 A  second sink on every other free cell (17 cells, 4 input sets each): both sinks hold the right word, status 3
 B  with the sinks stalling (modes 1, 3, 5, 7), second sink 0 and 19: both words right
 C  regression: the same program WITHOUT a second sink: right word, and the S reply says no fork header ran
 D  second sink = the first sink's own cell: refused (status bit 0 clear)
 E  the result core on a cell WITHOUT fork hardware (y@9): the fork header (number 5) is refused
Results are appended to wffork_card_results.txt (card) or wffork_card_results_sim.txt (--sim)."""
import os, sys, datetime
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import wfprog_v4 as wp
import wffork_v1 as base
W, H, FORKCELLS = base.W, base.H, base.FORKCELLS
class Sim:
    def __init__(self):
        import wfgrid_sim_v11 as simm; self.d = simm.Design(W, H, watch=40, anysink=True, idcell=True, fork=FORKCELLS); self.src = 'RTL simulation of the grid'
    def run(self, pp, n, mode): return self.d.run(pp, [(i, 0) for i in range(n)], mode=mode)
class CardRun:
    def __init__(self, port):
        import wfgrid_host_v1 as v1, wfgrid_host_v3 as v3
        self.card = v3.Card(v1.Port(port)); v1.show_id(self.card); self.src = 'card %s' % port
    def run(self, pp, n, mode):
        out = []
        for ad, dt in pp.fixed(): self.card.w(ad, dt)
        for i in range(n):
            for ad, dt in pp.per_run(i, 0): self.card.w(ad, dt)
            q = self.card.go(mode); r = self.card.ask(b"S", 7); assert r[0:1] == b"S", r
            q.update(word2=int.from_bytes(r[1:5], "big"), sink2=r[5], fork=bool(r[6] & 1)); out.append(q)
        return out
def case(R, sink2, ins, mode=0, place=None, sink1=None):
    P = wp.Program(base.TEXT + ('sink2 y\n' if sink2 is not None else '')); pp = wp.PlacedProgram(P, place or base.PLACE, sink1 if sink1 is not None else base.SINK1, W, H, ins, sink2_cell=sink2)
    res = R.run(pp, len(ins), mode); out = []
    for i, r in enumerate(res):
        ok1 = r['status'] == 3 and not r['stalled'] and r['word'] == pp.expect(i, 0)
        ok2 = (r['word2'] == pp.expect2(i, 0) and r['sink2'] == sink2 and r['fork']) if sink2 is not None else (not r['fork'])
        out.append((ok1, ok2, r))
    return out
def main():
    a = sys.argv[1:]; sim = '--sim' in a; out = []; bad = 0
    def say(s): print(s, flush=True); out.append(s)
    R = Sim() if sim else CardRun(next((x for x in a if not x.startswith('--')), '/dev/ttyUSB1'))
    say('== Fork test, general grid %d x %d, fork hardware on cell %s, %s, %s ==' % (W, H, FORKCELLS, R.src, datetime.datetime.now().strftime('%Y-%m-%d %H:%M')))
    ins = base.inputs(4, 1)
    for c in range(W * H):
        if c in base.USED: continue
        o = case(R, c, ins); good = all(x and y for x, y, _ in o); bad += not good
        say('A  second sink %2d: %s  (%d runs, first words %04x / %04x, header phase %d clocks)' % (c, 'OK' if good else 'FAILED', len(o), o[0][2]['word'], o[0][2]['word2'] or 0, o[0][2]['setup']))
    for mode in (1, 3, 5, 7):
        for c in (0, 19):
            o = case(R, c, ins, mode); good = all(x and y for x, y, _ in o); bad += not good
            say('B  sinks stalling, mode %d, second sink %2d: %s  (data phase %d clocks)' % (mode, c, 'OK' if good else 'FAILED', o[0][2]['data']))
    o = case(R, None, ins); good = all(x and y for x, y, _ in o); bad += not good
    say('C  no second sink (regression): %s  (header phase %d, data phase %d clocks, S reply: no fork header)' % ('OK' if good else 'FAILED', o[0][2]['setup'], o[0][2]['data']))
    o = case(R, base.SINK1, ins[:1]); r = o[0][2]; good = not (r['status'] & 1); bad += not good
    say('D  second sink = the first sink cell: %s  (status %d, failing header %d)' % ('refused, as expected' if good else 'NOT refused: FAILED', r['status'], r['fail']))
    o = case(R, 19, ins[:1], place={'a': 4, 'x': 4, 'b': 8, 'y': 9, 'c': 9}, sink1=14); r = o[0][2]; good = (not (r['status'] & 1)) and r['fail'] == 5; bad += not good
    say('E  result core on a cell without fork hardware: %s  (status %d, failing header %d, expected 5)' % ('fork header refused, as expected' if good else 'FAILED', r['status'], r['fail']))
    say('FORK TEST RESULT %s failures=%d' % ('PASS' if not bad else 'FAIL', bad))
    open(os.path.join(HERE, 'wffork_card_results_sim.txt' if sim else 'wffork_card_results.txt'), 'a').write('\n'.join(out) + '\n\n')
if __name__ == '__main__': main()
