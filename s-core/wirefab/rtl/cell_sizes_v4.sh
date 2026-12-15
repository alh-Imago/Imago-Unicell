#!/bin/bash
# cell_sizes_v4.sh (ledger #2009) - yosys synth_gowin -nowidelut sizes (before place and route) of the card cell wf_mut2_v7 (1 lock per bank) and the 2+1 cell wf_mut2_v9 by KIND: W wire only, I source+sink only (no compute core), C core only, F full (core + source + sink).
cd "$(dirname "$0")" || exit 1
F="wf_func_v5.v wf_nodes_v4.v wf_cell_v5.v wf_cell_v4.v wf_func_v4.v wf_cell_v6.v wf_cell_v7.v"
one() { tag=$1; top=$2; params=$3; src=$4; log=/tmp/sz4_$tag.log
  yosys -q -l $log -p "read_verilog -sv -I . $src $F; hierarchy -top $top $params; synth_gowin -nowidelut -top $top" >/dev/null 2>&1
  lut=$(grep -E "^ +LUT[1-4] " $log | awk '{s+=$2} END{print s}'); ff=$(grep -E "^ +DFF[A-Z]* " $log | awk '{s+=$2} END{print s}'); printf "%-26s %5s LUT4 %5s FF\n" "$tag" "$lut" "$ff"; }
kind() { case $1 in W) echo "-chparam C1 0 -chparam C2 0 -chparam IO 0";; I) echo "-chparam C1 0 -chparam C2 0 -chparam IO 1";; C) echo "-chparam C1 0 -chparam C2 1 -chparam IO 0";; F) echo "-chparam C1 0 -chparam C2 1 -chparam IO 1";; esac; }
for K in W I C F; do one "v7_1+1_kind_$K" wf_mut2_v7 "$(kind $K)" wf_mut2_v7.v; done
for K in W I C F; do one "v9_2+1_kind_$K" wf_mut2_v9 "-chparam NLA 2 -chparam NLB 1 $(kind $K)" wf_mut2_v9.v; done
# wf_mut2_v10 (ledger #2009): the card cell with the source and sink roles separate: SRC / SNK
for R in "0 0" "0 1" "1 0" "1 1"; do set -- $R
  one "v10_1+1_src$1_snk$2" wf_mut2_v10 "-chparam C1 0 -chparam C2 0 -chparam SRC $1 -chparam SNK $2" wf_mut2_v10.v
done
# wf_mut2_v11 (ledger #2012): S / K / I / W cells with lock slots 2+1 and 2+2 (the multi-lock cell with separate source and sink roles)
for L in "2 1" "2 2"; do set -- $L
  for R in "0 0:W" "1 0:S" "0 1:K" "1 1:I"; do rr=${R%:*}; nm=${R#*:}; set -- $L $rr
    one "v11_$1+$2_kind_$nm" wf_mut2_v11 "-chparam NLA $1 -chparam NLB $2 -chparam C1 0 -chparam C2 0 -chparam SRC $3 -chparam SNK $4" wf_mut2_v11.v
  done
done
