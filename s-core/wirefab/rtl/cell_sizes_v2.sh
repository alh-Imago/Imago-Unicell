#!/bin/bash
# cell_sizes_v2.sh - REAL synthesised sizes (yosys synth_gowin -nowidelut, before place and route) of the cells written for the layered fabric. Ledger #1953.
cd "$(dirname "$0")" || exit 1
one() { top=$1; shift; yosys -q -l /tmp/sz_$top.log -p "read_verilog -sv -I . $*; hierarchy -top $top; synth_gowin -nowidelut -top $top" >/dev/null 2>&1
  lut=$(grep -E "^ +LUT[1-4] " /tmp/sz_$top.log | awk '{s+=$2} END{print s}'); ff=$(grep -E "^ +DFF[A-Z]* " /tmp/sz_$top.log | awk '{s+=$2} END{print s}'); printf "%-14s %4s LUT4 %4s FF\n" "$top" "$lut" "$ff"; }
one wf_cell_v3 wf_cell_v3.v
one wf_func_v3 wf_func_v3.v
one wf_cell2_v1 wf_cell2_v1.v wf_cell_v4.v
one wf_work_v1 wf_work_v1.v wf_func_v4.v wf_cell_v4.v wf_cell2_v1.v
