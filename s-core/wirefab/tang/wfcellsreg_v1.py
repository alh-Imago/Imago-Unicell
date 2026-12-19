#!/usr/bin/env python3
"""wfcellsreg_v1.py (ledger #2101): runs an existing wirefab simulation test unchanged on the design WITH the cell lists (gen_grid_v33 --cells): every wfgrid_sim_v2x module a test imports is replaced by wfgrid_sim_v31 and WF_CELLS=1 is set (only Designs with the route table get the flag).
  python3 wfcellsreg_v1.py TEST.py"""
import os, sys, runpy
os.environ['WF_CELLS'] = '1'
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import wfgrid_sim_v31
for n in range(20, 32): sys.modules['wfgrid_sim_v%d' % n] = wfgrid_sim_v31
sys.argv = sys.argv[1:]
runpy.run_path(os.path.join(HERE, sys.argv[0]), run_name='__main__')
