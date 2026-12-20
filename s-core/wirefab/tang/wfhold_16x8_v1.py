# wfhold_16x8_v1.py (ledger #2128): wfhold_v1.py (left as is) on a 16 x 8 grid of 128 cells (sources 0, 3, 6; sinks 8, 19, 22, the same cell numbers), generator gen_grid_v37, simulator wfgrid_sim_v36.
#!/usr/bin/env python3
"""wfhold_v1.py (ledger #2084): HELD ROUTES in the RTL simulation (gen_grid_v27 --hold, wfgrid_sim_v25). Plugboard 6 x 4: sources 0, 3, 6; sinks 8, 19, 22 holding IDs 5, 3, 9. The mode byte of G: KEEP = 0x08, HOLD = 0x10, REL = 0x20. A source takes part in a KEEP run (sends again) when bit 31 of its word is set. One simulation, runs in this order, the RAM words rewritten before each run (the sweep loads them):
 H1  HOLD: source 0 -> ID 3 (sink 19), word A1                         -> sink 19 gets A1, status 3 (no leftover: status bit 2 clear)
 H2  KEEP, script = one NOP header, readout sink 19, source 0 word A2   -> sink 19 gets A2 (same route, no header phase of a real header)
 H3  KEEP+HOLD: source 3 -> ID 9 (sink 22), source 0 resends A3         -> sink 22 gets the word of source 3; both routes held
 H4  KEEP, readout 19, source 0 word A4, source 3 word B4 (both resend)  -> sink 19 gets A4
 H5  KEEP, readout 22, source 3 word B5 and source 0 word A5              -> sink 22 gets B5
 H6  KEEP+HOLD: source 6 -> ID 3 (sink 19 is held): refused               -> status bit 0 clear, failing header 0; the held routes still work (H7)
 H7  KEEP, readout 19 (source 0 word A7)                                  -> sink 19 gets A7
 H8  KEEP+REL, only source 0 sends (bit 31)                               -> the route 0 -> 19 is released
 H9  KEEP+HOLD: source 6 -> ID 3 (sink 19 is free now)                    -> locks, sink 19 gets the word of source 6
 H10 KEEP, readout 22, source 3 resends B10                               -> the route 3 -> 22 still holds: sink 22 gets B10
 H11 plain run (mode 0, cells reset): source 0 -> ID 3                    -> as v26: sink 19, status 3 (the held routes are gone with the reset)
 H12 plain run, source 3 -> ID 9 after H11                                -> sink 22, status 3
 Controls: H13 plain run (not held) source 0 -> ID 3 locks and delivers; H14 KEEP, source 0 sends again -> NOT delivered (the tail released the route, nothing was held); H15 HOLD source 3 -> ID 9; H16 plain run with a NOP script (the cells are reset); H17 KEEP, source 3 sends again -> NOT delivered (the reset removed the held route).
  python3 wfhold_v1.py"""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import wfgrid_sim_v36 as simm
W, H = 16, 8; KINDS = ''.join('S' if c in (0, 3, 6) else 'K' if c in (8, 19, 22) else 'W' for c in range(W * H)); SRCS = [0, 3, 6]; SLEN = 15
KEEP, HOLD, REL = 0x08, 0x10, 0x20; SINKS = {8: 5, 19: 3, 22: 9}
def ent(s, port, dst, last=0, role=0): return (s << 8) | (role << 16) | (port << 18) | dst | (last << 31)
NOP = ent(0, 0, 0, 1, role=1)
def run(words, script, mode, rd):
    """RAM writes + the G command of one run. words: {source: (16-bit word, resend flag)}; rd: sink cell read out by a KEEP run (config bits 31:24)"""
    ws = [(0x40 + c, ((0x100 | SINKS[c]) << 16) if c in SINKS else 0) for c in range(W * H)]
    ws += [(0x80 + k, (words[k][0] | (words[k][1] << 31)) if k in words else 0) for k in SRCS]
    ws += [(0xC0, SLEN | (rd << 24))] + [(i, e) for i, e in enumerate(script)]
    return ['W %02x %08x' % (a, d) for a, d in ws] + ['G %02x' % mode]
A = lambda n: 0x1000 + n * 0x111; B = lambda n: 0x2000 + n * 0x131; C = lambda n: 0x4000 + n * 0x71
R = [  # (name, words, script, mode, readout cell, expect sink, expect word, expect locked)
 ('H1  HOLD: source 0 -> ID 3', {0: (A(1), 1)}, [ent(0, 6, 3, 1)], HOLD, 0, 19, A(1), True),
 ('H2  KEEP + NOP: source 0 sends A2 on the held route', {0: (A(2), 1)}, [NOP], KEEP, 19, 19, A(2), True),
 ('H3  KEEP+HOLD: source 3 -> ID 9, source 0 resends A3', {0: (A(3), 1), 3: (B(3), 0)}, [ent(3, 6, 9, 1)], KEEP | HOLD, 0, 22, B(3), True),
 ('H4  KEEP: readout 19, source 0 word A4', {0: (A(4), 1), 3: (B(4), 1)}, [NOP], KEEP, 19, 19, A(4), True),
 ('H5  KEEP: readout 22, source 3 word B5', {0: (A(5), 1), 3: (B(5), 1)}, [NOP], KEEP, 22, 22, B(5), True),
 ('H6  KEEP+HOLD: source 6 -> ID 3 while sink 19 is held: refused', {6: (C(6), 0)}, [ent(6, 6, 3, 1)], KEEP | HOLD, 19, None, None, False),
 ('H7  KEEP: the held route 0 -> 19 still works', {0: (A(7), 1)}, [NOP], KEEP, 19, 19, A(7), True),
 ('H8  KEEP+REL: source 0 sends, its route is released', {0: (A(8), 1)}, [NOP], KEEP | REL, 19, 19, A(8), True),
 ('H9  KEEP+HOLD: source 6 -> ID 3 (sink 19 free now)', {6: (C(9), 0)}, [ent(6, 6, 3, 1)], KEEP | HOLD, 0, 19, C(9), True),
 ('H10 KEEP: route 3 -> 22 still held, source 3 sends B10', {3: (B(10), 1)}, [NOP], KEEP, 22, 22, B(10), True),
 ('H11 plain run (cells reset): source 0 -> ID 3', {0: (A(11), 0)}, [ent(0, 6, 3, 1)], 0, 0, 19, A(11), True),
 ('H12 plain run: source 3 -> ID 9', {3: (B(12), 0)}, [ent(3, 6, 9, 1)], 0, 0, 22, B(12), True),
 ('H13 control: plain run (not held), source 0 -> ID 3', {0: (A(13), 1)}, [ent(0, 6, 3, 1)], 0, 0, 19, A(13), True),
 ('H14 control: KEEP, source 0 sends again: not delivered', {0: (A(14), 1)}, [NOP], KEEP, 19, None, None, 'nd'),
 ('H15 control: HOLD, source 3 -> ID 9', {3: (B(15), 1)}, [ent(3, 6, 9, 1)], HOLD, 0, 22, B(15), True),
 ('H16 control: plain run with a NOP script (cells reset)', {}, [NOP], 0, 22, None, None, 'any'),
 ('H17 control: KEEP, source 3 sends again: not delivered', {3: (B(17), 1)}, [NOP], KEEP, 22, None, None, 'nd')]
def main():
    d = simm.Design(W, H, kinds=KINDS, watch=40, anysink=True, idcell=True, hold=True, tb=os.path.join(HERE, 'tb_wfgrid_cmd_v10.v')); lines = []
    for r in R: lines += run(r[1], r[2], r[3], r[4])
    out = d._exec(lines, 0); res = simm.parse_q(out, None, [])
    if len(res) != len(R): print(out[-800:]); raise SystemExit('simulation gave %d results for %d runs' % (len(res), len(R)))
    bad = 0
    for r, q in zip(R, res):
        if r[7] == 'any': ok = True
        elif r[7] == 'nd': ok = bool(not q['status'] & 2)
        elif r[7]: ok = bool(q['status'] == 3 and q['sink'] == r[5] and q['word'] == r[6])
        else: ok = bool(not q['status'] & 1 and q['fail'] == 0)
        bad += not ok; print('%-66s status %d sink %2d word %04x (want %s) header %3d fail %d  %s' % (r[0], q['status'], q['sink'], q['word'], ('%04x' % r[6]) if r[6] is not None else ('refused' if r[7] is False else 'nothing'), q['setup'], q['fail'], 'OK' if ok else 'FAILED'))
    print('HOLD RESULT %s runs=%d bad=%d' % ('PASS' if not bad else 'FAIL', len(R), bad)); sys.exit(1 if bad else 0)
if __name__ == '__main__': main()
