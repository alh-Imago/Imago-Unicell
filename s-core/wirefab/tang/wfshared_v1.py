#!/usr/bin/env python3
"""wfshared_v1.py (ledger #2097): runs an existing wirefab simulation test unchanged on the design with ONE shared buffer RAM (gen_grid_v32 --sharedbuf): every wfgrid_sim_v2x module a test imports is replaced by wfgrid_sim_v30 and WF_SHAREDBUF=1 is set.
  usage: python3 wfshared_v1.py TEST.py [args]"""
import os, sys, runpy
os.environ['WF_SHAREDBUF'] = '1'
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import wfgrid_sim_v30
for n in range(20, 30): sys.modules['wfgrid_sim_v%d' % n] = wfgrid_sim_v30
sys.argv = sys.argv[1:]
runpy.run_path(os.path.join(HERE, sys.argv[0]), run_name='__main__')
