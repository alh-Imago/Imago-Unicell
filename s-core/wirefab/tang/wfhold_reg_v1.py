#!/usr/bin/env python3
"""wfhold_reg_v1.py (ledger #2084): REGRESSION of the held-route build: the scout-ID suite of #2035 (wfid_scout_v1, 10 cases) and the in-band ID suite of #2078 (wfsrcid_v1, 9 cases) run on the gen_grid_v27 --hold design (mode byte without KEEP/HOLD/REL: every run is a v26 run). Right = the same cases pass.
  python3 wfhold_reg_v1.py"""
import os, sys, functools
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import wfgrid_sim_v25 as S
class Sim:
    Design = staticmethod(lambda *a, **k: S.Design(*a, **dict(k, hold=True)))
    parse_q = staticmethod(S.parse_q)
rc = 0
for name in ('wfid_scout_v1', 'wfsrcid_v1'):
    m = __import__(name); m.simm = Sim; print('== %s on the --hold design ==' % name, flush=True)
    try: m.main()
    except SystemExit as e: rc |= (e.code or 0)
print('HOLD REGRESSION', 'PASS' if rc == 0 else 'FAIL'); sys.exit(rc)
