#!/bin/bash
# xilinx_sizes_v1.sh - yosys synth_xilinx (xc7, LUT6 family) size of the same cells, before place and route; a guide for the Kintex projection, NOT a Vivado number. Ledger #1953.
cd "$(dirname "$0")" || exit 1
for t in "wf_cell_v3 wf_cell_v3.v" "wf_func_v3 wf_func_v3.v" "wf_cell2_v1 wf_cell2_v1.v wf_cell_v4.v" "wf_work_v1 wf_work_v1.v wf_func_v4.v wf_cell_v4.v wf_cell2_v1.v"; do
  set -- $t; top=$1; shift
  yosys -q -l /tmp/xz_$top.log -p "read_verilog -sv -I . $*; hierarchy -top $top; synth_xilinx -family xc7 -top $top -flatten" >/dev/null 2>&1
  echo "$top: $(grep -E '^ +LUT[1-6] ' /tmp/xz_$top.log | awk '{s+=$2} END{print s}') LUT (all sizes) | FF $(grep -E '^ +FD[A-Z]* ' /tmp/xz_$top.log | awk '{s+=$2} END{print s}')"
done
