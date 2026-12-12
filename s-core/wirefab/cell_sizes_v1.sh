#!/bin/bash
# cell_sizes_v1.sh - synthesis size (yosys synth_gowin -nowidelut, before place and route) of the two building blocks and the cell kinds built from them.
# Usage: ./cell_sizes_v1.sh      (needs yosys). Ledger #1951.
cd "$(dirname "$0")/rtl" || exit 1
for top in wf_cell_v3 wf_func_v3; do
  yosys -q -l /tmp/size_$top.log -p "read_verilog -sv -I . $top.v; hierarchy -top $top; synth_gowin -nowidelut -top $top" >/dev/null 2>&1
  lut=$(grep -E "^ +LUT[1-4] " /tmp/size_$top.log | awk '{s+=$2} END{print s}'); ff=$(grep -E "^ +DFF[A-Z]* " /tmp/size_$top.log | awk '{s+=$2} END{print s}')
  echo "$top: $lut LUT, $ff flip-flops"; eval "L_$top=$lut; F_$top=$ff"
done
w=$L_wf_cell_v3; c=$L_wf_func_v3; wf=$F_wf_cell_v3; cf=$F_wf_func_v3
echo "lower bounds, parts added up with nothing shared and no layer arbitration:"
echo "  routing cell, two path layers : $((2*w)) LUT, $((2*wf)) FF"
echo "  work cell, compute + one path : $((w+c)) LUT, $((wf+cf)) FF"
echo "  3-in-1 cell, compute + two paths : $((2*w+c)) LUT, $((2*wf+cf)) FF"
echo "12 x 8 grid, cells only: one layer $((96*w)); Hex-N lattice $((64*2*w+32*(w+c))); two layers everywhere $((96*2*w)); 3-in-1 everywhere $((96*(2*w+c)))   (Tang Nano 20K has 20736 LUT4)"
