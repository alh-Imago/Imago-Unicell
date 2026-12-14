#!/bin/bash
# cell_sizes_v3.sh (ledger #2005) - REAL synthesised sizes (yosys synth_gowin -nowidelut, before place and route) of the wirefab cell as the grid uses it (wf_mut2_v8) for several lock layouts:
# kind W = wire only (C2=0 IO=0), kind F = full (C2=1 IO=1, the grid's cell). v7 (the card cell, one lock per bank) is measured the same way as the baseline.
cd "$(dirname "$0")" || exit 1
F="wf_func_v5.v wf_nodes_v4.v wf_cell_v5.v wf_cell_v4.v wf_func_v4.v wf_cell_v6.v wf_cell_v7.v"
one() { tag=$1; top=$2; params=$3; src=$4; log=/tmp/sz3_$tag.log
  yosys -q -l $log -p "read_verilog -sv -I . $src $F; hierarchy -top $top $params; synth_gowin -nowidelut -top $top" >/dev/null 2>&1
  lut=$(grep -E "^ +LUT[1-4] " $log | awk '{s+=$2} END{print s}'); ff=$(grep -E "^ +DFF[A-Z]* " $log | awk '{s+=$2} END{print s}'); printf "%-22s %5s LUT4 %5s FF\n" "$tag" "$lut" "$ff"; }
one v7_W wf_mut2_v7 "-chparam C1 0 -chparam C2 0 -chparam IO 0" wf_mut2_v7.v
one v7_F wf_mut2_v7 "-chparam C1 0 -chparam C2 1 -chparam IO 1" wf_mut2_v7.v
for L in "1 1" "2 1" "2 2" "3 3" "4 4"; do set -- $L
  one "v9_W_locks_$1+$2" wf_mut2_v9 "-chparam NLA $1 -chparam NLB $2 -chparam C1 0 -chparam C2 0 -chparam IO 0" wf_mut2_v9.v
  one "v9_F_locks_$1+$2" wf_mut2_v9 "-chparam NLA $1 -chparam NLB $2 -chparam C1 0 -chparam C2 1 -chparam IO 1" wf_mut2_v9.v
  one "v8_W_locks_$1+$2" wf_mut2_v8 "-chparam NLA $1 -chparam NLB $2 -chparam C1 0 -chparam C2 0 -chparam IO 0" wf_mut2_v8.v
  one "v8_F_locks_$1+$2" wf_mut2_v8 "-chparam NLA $1 -chparam NLB $2 -chparam C1 0 -chparam C2 1 -chparam IO 1" wf_mut2_v8.v
done
