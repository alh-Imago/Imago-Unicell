#!/usr/bin/env python3
"""wfram10_sim_v1.py (ledger #2136): the 1024-word RAM and the page command (gen_grid_v39 --ram10) in the RTL simulation. A route source -> ID 3 -> sink on a W x H grid whose RAM words are written with the PAGE MAP: page 1 (0x100 + cell) sink table, page 2 (0x200 + cell) source words, page 0 script, config 0xC0 and TOL 0xC1.
  python3 wfram10_sim_v1.py 8 4      the 8 x 4 grid (32 cells)
  python3 wfram10_sim_v1.py 12 6     the 12 x 6 grid (72 cells): source cell 64, which the old map collides with the config word
Expected: H answers `H 79 p`, G gives status 3, the sink cell and the word 0x1234 (word of the source)."""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import wfgrid_sim_v38 as simm
W, H = int(sys.argv[1]), int(sys.argv[2]); N = W * H
SRC = 64 if N > 64 else 0; SNK = N - 1
KINDS = ''.join('S' if c == SRC else 'K' if c == SNK else 'W' for c in range(N))
def ent(s, port, dst, last=0, role=0): return (s << 8) | (role << 16) | (port << 18) | dst | (last << 31)
d = simm.Design(W, H, kinds=KINDS, watch=40, anysink=True, idcell=True, hold=True, killable=True, cells=True, failmap=True, cellstate=True, routes=True, tol=True,
                tb=os.path.join(HERE, 'tb_wfgrid_cmd_v12.v'), ram10=True)
lines = ['H 1', 'W %02x %08x' % (SNK & 255, (0x100 | 3) << 16), 'H 2', 'W %02x %08x' % (SRC & 255, 0x1234), 'H 0', 'W c0 0000000f', 'W c1 00000000', 'W 00 %08x' % ent(SRC, 6, 3, 1), 'G 00', 'T', 'H 1', 'R %02x' % (SNK & 255), 'H 0', 'R c0']
out = d._exec(lines, 0)
print(out[-1500:])
