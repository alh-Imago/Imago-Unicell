#!/usr/bin/env python3
"""wfbank_sim_v1.py (ledger #2131): the BANK command (gen_grid_v38, 0x4E) on a 12 x 6 grid of 72 cells (two banks: cells 0-63 and 64-71): source cell 64, sink cell 71 (ID 3), both in bank 1; the path runs along cells 65-70.
One simulation: a run with the route 64 -> 71 (cell list of route 0 in both banks), then kill and revive cell 68 (a cell on the path) through bank 1 (K, M, R); then the failure map X in both banks; bank 0 must stay untouched.
  python3 wfbank_sim_v1.py"""
import os, sys, re
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import wfgrid_sim_v37 as simm
W, H = 12, 6; SRC, SNK = 64, 71   # both in bank 1: the straight path runs along the bottom row, cells 65 to 70
KINDS = ''.join('S' if c == SRC else 'K' if c == SNK else 'W' for c in range(W * H))
def ent(s, port, dst, last=0, role=0): return (s << 8) | (role << 16) | (port << 18) | dst | (last << 31)
d = simm.Design(W, H, kinds=KINDS, watch=40, anysink=True, idcell=True, hold=True, killable=True, cells=True, failmap=True, cellstate=True, routes=True,
                tb=os.path.join(HERE, 'tb_wfgrid_cmd_v11.v'))
lines = ['W %02x %08x' % (0x40 + SNK, (0x100 | 3) << 16), 'W %02x %08x' % (0x80 + SRC, 0x1234), 'W c0 0000000f', 'W 00 %08x' % ent(SRC, 6, 3, 1), 'G 00']
lines += ['N 0', 'C 0', 'N 1', 'C 0',                      # the cell list of the route in both banks: bank 1 holds the locked cells 65-70
          'N 1', 'K 80 0', 'M', 'G 00', 'M',                 # K arms cell 68 (bit 4 of bank 1) for the next run: M reads 0 before the run, 0x10 after it
          'N 1', 'X', 'N 0', 'X', 'N 0', 'M', 'N 1', 'R 80', 'M', 'N 0', 'M']
out = d._exec(lines, 0)
print(out[-1800:])
