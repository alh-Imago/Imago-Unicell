#!/bin/bash
# mult_sizes_v1.sh - yosys sizes (before place and route; Xilinx xc7 LUT6 and Gowin LUT4) of the cell variants used in the 4 x 4 multiplier layouts (ledger #1972)
HERE="$(cd "$(dirname "$0")" && pwd)"; cd "$HERE" || exit 1
F2="wf_mut2_v4.v wf_cell_v5.v wf_cell_v4.v wf_func_v4.v wf_nodes_v4.v"; F1="wf_mut_v2.v wf_cell_v4.v wf_func_v4.v wf_nodes_v4.v"
one() { name=$1; top=$2; files=$3; cp=$4
  yosys -q -l /tmp/ms_x.log -p "read_verilog -sv -I . $files; hierarchy -top $top; $cp synth_xilinx -family xc7 -top $top -flatten" >/dev/null 2>&1
  x=$(grep -E '^ +LUT[1-6] ' /tmp/ms_x.log | awk '{s+=$2} END{print s}'); xf=$(grep -E '^ +FD[A-Z]* ' /tmp/ms_x.log | awk '{s+=$2} END{print s}')
  yosys -q -l /tmp/ms_g.log -p "read_verilog -sv -I . $files; hierarchy -top $top; $cp synth_gowin -nowidelut -top $top" >/dev/null 2>&1
  g=$(grep -E '^ +LUT[1-4] ' /tmp/ms_g.log | awk '{s+=$2} END{print s}'); gf=$(grep -E '^ +DFF[A-Z]* ' /tmp/ms_g.log | awk '{s+=$2} END{print s}')
  printf "%-44s Xilinx %4s LUT %4s FF | Gowin %4s LUT4 %4s FF\n" "$name" "$x" "$xf" "$g" "$gf"; }
mkdir -p /tmp/ms_v
two() { sed "s/parameter C1 = 1/parameter C1 = $1/; s/parameter C2 = 1/parameter C2 = $2/; s/parameter IO = 1/parameter IO = $3/" wf_mut2_v4.v > /tmp/ms_v/wf_mut2_v4.v; for f in wf_cell_v5.v wf_cell_v4.v wf_func_v4.v wf_nodes_v4.v wf_ports_v2.vh wf_ports12_v1.vh; do cp $f /tmp/ms_v/; done; ( cd /tmp/ms_v && one "$4" wf_mut2_v4 "$F2" "" ); }
one "one plane, any one role (wf_mut_v2)" wf_mut_v2 "$F1" ""
two 0 1 1 "two banks, core 2 + source/sink role"
two 0 1 0 "two banks, core 2 only"
two 0 0 1 "two banks, source/sink role only"
two 0 0 0 "two banks, no role (plain wire cell)"
rm -rf /tmp/ms_v
