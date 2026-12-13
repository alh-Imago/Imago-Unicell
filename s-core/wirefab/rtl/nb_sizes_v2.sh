#!/bin/bash
# nb_sizes_v2.sh (ledger #1978, clone of nb_sizes_v1.sh for wf_mut2_v6; NOSELF given as 5th argument of cell()): sizes of wf_mut2_v6 NB=0 and NB=1 (nodes on bank A only), VIA=1. yosys, before place and route; Xilinx xc7 LUT6 and Gowin LUT4.
HERE="$(cd "$(dirname "$0")" && pwd)"; cd "$HERE" || exit 1
F="wf_mut2_v6.v wf_cell_v5.v wf_cell_v4.v wf_func_v4.v wf_nodes_v4.v"
mkdir -p /tmp/nbs
cell() { sed "s/parameter C1 = 1/parameter C1 = $1/; s/parameter C2 = 1/parameter C2 = $2/; s/parameter IO = 1/parameter IO = $3/; s/parameter NB = 0/parameter NB = $4/; s/parameter NOSELF = 1/parameter NOSELF = $6/" wf_mut2_v6.v > /tmp/nbs/wf_mut2_v6.v
  for f in wf_cell_v5.v wf_cell_v4.v wf_func_v4.v wf_nodes_v4.v wf_ports_v2.vh wf_ports12_v1.vh; do cp $f /tmp/nbs/; done
  ( cd /tmp/nbs; yosys -q -l x.log -p "read_verilog -sv -I . $F; hierarchy -top wf_mut2_v6; synth_xilinx -family xc7 -top wf_mut2_v6 -flatten" >/dev/null 2>&1
    x=$(grep -E '^ +LUT[1-6] ' x.log | awk '{s+=$2} END{print s}'); xf=$(grep -E '^ +FD[A-Z]* ' x.log | awk '{s+=$2} END{print s}')
    yosys -q -l g.log -p "read_verilog -sv -I . $F; hierarchy -top wf_mut2_v6; synth_gowin -nowidelut -top wf_mut2_v6" >/dev/null 2>&1
    g=$(grep -E '^ +LUT[1-4] ' g.log | awk '{s+=$2} END{print s}'); gf=$(grep -E '^ +DFF[A-Z]* ' g.log | awk '{s+=$2} END{print s}')
    printf "NB=%s %-58s Xilinx %4s LUT %4s FF | Gowin %4s LUT4 %4s FF\n" "$4" "$5" "$x" "$xf" "$g" "$gf" ); }
for ns in 0 1; do for nb in 0 1; do
  cell 1 0 1 $nb "NOSELF=$ns one cluster: core 1 | source | sink, one role at a time" $ns
  cell 0 1 1 $nb "NOSELF=$ns core 2 + source/sink at once" $ns
  cell 1 0 0 $nb "NOSELF=$ns compute-only cell" $ns
  cell 0 0 1 $nb "NOSELF=$ns source/sink-only cell" $ns
  cell 0 0 0 $nb "NOSELF=$ns plain two-bank wire cell" $ns
done
done
