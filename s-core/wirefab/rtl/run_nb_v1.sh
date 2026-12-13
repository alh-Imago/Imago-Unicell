#!/bin/sh
# ledger #1977: the existing two-bank testbenches run on wf_mut2_v5 with NB=0 (must equal wf_mut2_v4) and NB=1 (node on bank A only). The testbench copies are made with sed (wf_mut2_v4 -> wf_mut2_v5); the originals are not touched. Usage: run_nb_v1.sh NB tb1 tb2 ...
cd "$(dirname "$0")" || exit 1
NB=$1; shift; D=/tmp/nb_$NB; mkdir -p $D
sed "s/parameter NB = 0/parameter NB = $NB/" wf_mut2_v5.v > $D/wf_mut2_v5.v
for t in "$@"; do
  sed 's/wf_mut2_v4/wf_mut2_v5/g' $t.v > $D/$t.v
  iverilog -g2012 -o $D/$t.vvp -I. $D/$t.v $D/wf_mut2_v5.v wf_cell_v5.v wf_cell_v4.v wf_func_v4.v wf_nodes_v4.v wf_nodes_v3.v wf_nodes_v2.v 2>&1 | head -3
  echo "NB=$NB $t: $(vvp $D/$t.vvp | grep -E 'RESULT|ERROR' | head -4 | tr '\n' ' ')"
done
