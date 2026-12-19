#!/usr/bin/env python3
"""wfbyter_v1.py (ledger #2094): runs an existing wirefab simulation test unchanged on the design with the byte-indexed reply (gen_grid_v31 --bytereply): every wfgrid_sim_v2x module a test imports is replaced by wfgrid_sim_v29 and WF_BYTEREPLY=1 is set.
  usage: python3 wfbyter_v1.py TEST.py [args]"""
import os, sys, runpy
os.environ['WF_BYTEREPLY'] = '1'
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import wfgrid_sim_v29
for n in range(20, 30): sys.modules['wfgrid_sim_v%d' % n] = wfgrid_sim_v29
sys.argv = sys.argv[1:]
runpy.run_path(os.path.join(HERE, sys.argv[0]), run_name='__main__')
