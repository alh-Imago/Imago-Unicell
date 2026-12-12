#!/usr/bin/env python3
"""LUT / flip-flop counts for the wirefab cells with yosys. Writes rtl_synth_v1.txt.
Gowin (Tang Nano 20K family, 4-input LUTs, no wide-LUT muxes, no IO pads) and
Xilinx 7-series (Kintex-7, 6-input LUTs). Counts are from yosys 'stat' after synthesis only
(no place and route, no timing)."""
import os, re, subprocess, sys
os.chdir(os.path.dirname(os.path.abspath(__file__)))

def count(top, flow, params, files='wf_cell.v wf_nodes.v'):
    cp = ''.join(f' chparam -set {k} {v} {top};' for k, v in params.items())
    cmd = f"read_verilog -sv -I. {files};{cp} {flow} -top {top}; tee -o /tmp/wf_s.txt stat"
    r = subprocess.run(['yosys', '-q', '-p', cmd], capture_output=True, text=True)
    if r.returncode:
        return 'yosys error: ' + r.stderr[-200:]
    c = {}
    for l in open('/tmp/wf_s.txt'):
        m = re.match(r'^\s+(\S+)\s+(\d+)\s*$', l)
        if m: c[m.group(1)] = int(m.group(2))
    lut = sum(v for k, v in c.items() if re.fullmatch(r'LUT[1-6]', k))
    ff = sum(v for k, v in c.items() if re.match(r'(DFF|FD[CPRS]E?)', k))
    other = {k: v for k, v in c.items() if k not in ('cells', 'GND', 'VCC') and not re.fullmatch(r'LUT[1-6]', k)
             and not re.match(r'(DFF|FD[CPRS]E?)', k)}
    return f"LUTs={lut}  flip-flops={ff}  other={other}"

GOWIN = 'synth_gowin -noiopads -nowidelut'
XIL = 'synth_xilinx -family xc7 -nowidelut'
out = ['# ' + subprocess.run(['yosys', '-V'], capture_output=True, text=True).stdout.strip()[:40],
       '# synthesis only (yosys stat): no place and route, no timing. wf_cell = wire cell, wf_func = compute cell',
       '# (wf_src / wf_sink are loader-side test pins and are not counted)']
for top in ('wf_cell', 'wf_func'):
    out.append(f"{top:8s} Gowin 4-LUT   : " + count(top, GOWIN, {}))
    out.append(f"{top:8s} Xilinx 6-LUT  : " + count(top, XIL, {}))
out.append('# ablation on the wire cell: what the request-id and hop-budget logic cost (IDW = id bits, TW = hop-budget bits)')
for p in ({'IDW': 4, 'TW': 5}, {'IDW': 3, 'TW': 4}, {'IDW': 2, 'TW': 4}, {'IDW': 1, 'TW': 1}):
    out.append(f"wf_cell  IDW={p['IDW']} TW={p['TW']} Gowin   : " + count('wf_cell', GOWIN, p))
    out.append(f"wf_cell  IDW={p['IDW']} TW={p['TW']} Xilinx  : " + count('wf_cell', XIL, p))
print('\n'.join(out))
open('rtl_synth_v1.txt', 'w').write('\n'.join(out) + '\n')
