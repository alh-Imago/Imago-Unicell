#!/bin/sh
# fork_size_v2.sh (ledger #2038): fork on chosen cells only (--fork CELLS). Was fork_size_v1.sh (ledger #2038): yosys size of the fork (--fork, cell wf_mut2_v14, core wf_func_v6) against --idcell alone, 5 x 4 all-F. Made from idcell_size_v1.sh. Was: idcell_size_v1.sh (ledger #2035): yosys size of the scout-carried ID (--idcell, cell wf_mut2_v13) against --anysink alone and against the RAM table in the top (--idtab 16), 5 x 4 all-F. Made from anysink_size_v1.sh. Was: anysink_size_v1.sh (ledger #2029): yosys size (LUT4, before place and route) of the same 5 x 4 all-F grid (card cell, 1+1) from gen_grid_v8.py (no any-sink route), gen_grid_v9.py without --anysink (must equal v8) and gen_grid_v9.py --anysink (any-sink route, cell wf_mut2_v12). Made from feature_sizes_v1.sh.   sh feature_sizes_v1.sh [OUTFILE]
SD=$(cd "$(dirname "$0")" && pwd); R=$SD/../rtl; OUT=${1:-$SD/fork_size_results_v2.txt}; T=$(mktemp -d); K=FFFFFFFFFFFFFFFFFFFF
python3 - <<PY
import json
json.dump({'words': [[0, 790801], [1, 1051665], [0xc0, 15]], 'expect': 1}, open('$T/boot.json', 'w'))
PY
size() {  # name, generator options
  N=$1; G=$2; D=$T/$N; mkdir -p $D; shift; shift
  python3 $SD/$G --out $D --w 5 --h 4 --kinds $K --name sz --date 20261215 "$@" > /dev/null || return
  cp $R/wf_ports_v2.vh $R/wf_ports12_v1.vh $SD/wfram/board_uart_rx.v $SD/wfram/board_uart_tx.v $D
  ( cd $D && yosys -q -p "read_verilog -sv -I. board_top_wfgrid.v board_uart_rx.v board_uart_tx.v $R/wf_ram_v1.v $R/wf_hdr_eng_v1.v $R/wf_mut2_v10.v $R/wf_mut2_v12.v $R/wf_mut2_v13.v $R/wf_mut2_v14.v $R/wf_func_v6.v $R/wf_sinkp_v2.v $R/wf_mut2_v11.v $R/wf_cell_v7.v $R/wf_func_v5.v $R/wf_cell_v5.v $R/wf_cell_v4.v $R/wf_func_v4.v $R/wf_nodes_v4.v; hierarchy -check -top board_top_wfgrid; synth_gowin -top board_top_wfgrid -nowidelut -json x.json; tee -o x.stat stat" ) || return
  H=$(cat $D/x.stat); L=$(echo "$H" | grep -E "^ +LUT[1-4] " | awk '{s+=$2} END {print s}'); F=$(echo "$H" | grep -E "^ +DFF[A-Z]* " | awk '{s+=$2} END {print s}'); echo "$N $L LUT4 $F FF"
}
{
echo "# feature sizes: 5 x 4 all-F grid, card cell 1+1, yosys synth_gowin -nowidelut LUT4 and flip-flops before place and route (ledger #2028)"

size fork1_cell14 gen_grid_v13.py --ram 1 --anysink --idcell --fork 14
size fork3_cells gen_grid_v13.py --ram 1 --anysink --idcell --fork 4,9,14
} | tee $OUT
rm -rf $T
