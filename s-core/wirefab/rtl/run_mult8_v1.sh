#!/bin/sh
# ledger #1973: regenerates and runs the 8 x 8 multiplier on the five cell models (takes about 30 minutes); the results of the run made for the ledger are in rtl_results_v11.txt
cd "$(dirname "$0")" || exit 1
python3 gen_mult_v2.py 8 one two twonov split split0
M1="wf_mut_v2.v wf_cell_v4.v wf_func_v4.v wf_nodes_v4.v"; M2="wf_mut2_v4.v wf_cell_v5.v wf_cell_v4.v wf_func_v4.v wf_nodes_v4.v"
for k in one two twonov split split0; do
  if [ $k = one ]; then M="$M1"; else M="$M2"; fi
  iverilog -g2012 -o /tmp/e8_$k.vvp -I. tb_mult8_$k.v $M && vvp /tmp/e8_$k.vvp | grep RESULT
done
