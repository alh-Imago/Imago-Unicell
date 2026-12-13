#!/usr/bin/env python3
"""run_multi_v1.py (ledger #1979): crowded-grid RTL runs (gen_multi_v1.py) on wf_mut2_v6 with NB and NOSELF. Usage: run_multi_v1.py W H P NB NOSELF MODE STALL seed1,seed2,... ; each run has its own build directory (/tmp/multi_<NB>_<NOSELF>_<pid>)."""
import sys, os, subprocess, re
here = os.path.dirname(os.path.abspath(__file__)); os.chdir(here)
W, H, P, NB, NS, MODE, STALL = [int(x) for x in sys.argv[1:8]]; seeds = [int(x) for x in sys.argv[8].split(',')]
d = '/tmp/multi_%d_%d_%d' % (NB, NS, os.getpid()); os.makedirs(d, exist_ok=True)
open(d + '/wf_mut2_v6.v', 'w').write(open('wf_mut2_v6.v').read().replace('parameter NB = 0', 'parameter NB = %d' % NB).replace('parameter NOSELF = 1', 'parameter NOSELF = %d' % NS))
for s in seeds:
    tb = subprocess.run([sys.executable, 'gen_multi_v1.py'] + [str(x) for x in (W, H, P, s, MODE, STALL)], capture_output=True, text=True).stdout
    open(d + '/tb.v', 'w').write(tb)
    subprocess.run(['iverilog', '-g2012', '-o', d + '/t.vvp', '-I.', d + '/tb.v', d + '/wf_mut2_v6.v', 'wf_cell_v5.v', 'wf_cell_v4.v', 'wf_func_v4.v', 'wf_nodes_v4.v'], check=True, capture_output=True)
    o = subprocess.run(['vvp', d + '/t.vvp'], capture_output=True, text=True).stdout
    m = re.search(r'RESULT multi.*', o); print('seed %d NB=%d NOSELF=%d: %s' % (s, NB, NS, m.group(0) if m else 'NO RESULT'), flush=True)
