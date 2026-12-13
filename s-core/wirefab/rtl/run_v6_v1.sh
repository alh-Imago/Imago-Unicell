#!/bin/sh
# ledger #1978: the existing two-bank testbenches on wf_mut2_v6. Usage: run_v6_v1.sh NB NOSELF tb1 tb2 ...  (NB=0, NOSELF=1 is the repaired two-layer cell; NB=0 NOSELF=0 is wf_mut2_v4 behaviour)
cd "$(dirname "$0")" || exit 1
NB=$1; NS=$2; shift; shift; D=/tmp/v6_${NB}_$NS; mkdir -p $D
sed "s/parameter NB = 0/parameter NB = $NB/; s/parameter NOSELF = 1/parameter NOSELF = $NS/" wf_mut2_v6.v > $D/wf_mut2_v6.v
for t in "$@"; do
  sed 's/wf_mut2_v4/wf_mut2_v6/g' $t.v > $D/$t.v
  iverilog -g2012 -o $D/$t.vvp -I. $D/$t.v $D/wf_mut2_v6.v wf_cell_v5.v wf_cell_v4.v wf_func_v4.v wf_nodes_v4.v wf_nodes_v3.v wf_nodes_v2.v 2>&1 | head -3
  echo "NB=$NB NOSELF=$NS $t: $(vvp $D/$t.vvp | grep -E 'RESULT|ERROR' | head -4 | tr '\n' ' ')"
done
