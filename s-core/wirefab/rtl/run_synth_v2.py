#!/usr/bin/env python3
"""v2 (leaner) cell counts with yosys, same method as run_synth.py. Writes rtl_synth_v2.txt."""
import os, sys, subprocess
os.chdir(os.path.dirname(os.path.abspath(__file__)))
sys.argv = ['x']
src = open('run_synth.py').read().split("GOWIN = ")[0]
exec(src)
V2 = 'wf_cell_v2.v wf_nodes_v2.v'
GOWIN = 'synth_gowin -noiopads -nowidelut'
XIL = 'synth_xilinx -family xc7 -nowidelut'
out = ['# ' + subprocess.run(['yosys', '-V'], capture_output=True, text=True).stdout.strip()[:40],
       '# v2 (one header at a time, no ids, global halt and clr_all): synthesis only, no place and route',
       '# compare with rtl_synth_v1.txt (v1: wf_cell 135 Gowin LUTs + 9 ALU, 29 FF; wf_func 52 LUTs, 39 FF)']
for top in ('wf_cell_v2', 'wf_func_v2'):
    out.append(f"{top:11s} Gowin 4-LUT  : " + count(top, GOWIN, {}, V2))
    out.append(f"{top:11s} Xilinx 6-LUT : " + count(top, XIL, {}, V2))
print('\n'.join(out)); open('rtl_synth_v2.txt', 'w').write('\n'.join(out) + '\n')
