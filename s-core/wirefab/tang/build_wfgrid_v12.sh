#!/bin/sh
# build_wfgrid_v12.sh (ledger #2070): build_wfgrid_v11.sh (left as is) with rtl/wf_ebufr_v1.v (the registered group copies of gen_grid_v24 --ebufreg) in the file list.
# build_wfgrid_v11.sh (ledger #2063): build_wfgrid_v10.sh (left as is) with rtl/wf_ebuf_v1.v (the LUT buffers of gen_grid_v22 --ebuf) in the file list (and `hierarchy` without -check, so the LUT4 primitive is resolved by synth_gowin).
# build_wfgrid_v10.sh (ledger #2059): build_wfgrid_v9.sh (left as is) with the header-flag files in the list: cell wf_mut2_v19.v / core wf_func_v11.v (and wf_mut2_v18.v / wf_func_v10.v), sink wf_sinkp_v3.v, wire cell wf_cell_v8.v, for designs made by gen_grid_v20 --flag / gen_grid_v21 --flag2.
# build_wfgrid_v9.sh (ledger #2054): build_wfgrid_v8.sh (left as is) with the header engine wf_hdr_eng_v2.v (slice operation in the header) and the framed cell wf_mut2_v17.v / core wf_func_v9.v in the file list, for designs made by gen_grid_v17 / v18 / v19.
# build_wfgrid_v8.sh (ledger #2046): build_wfgrid_v7.sh (left as is) with the fork cell wf_mut2_v16.v and the core wf_func_v8.v (fork-only cores), for designs made by gen_grid_v15.py.
#   usage: sh build_wfgrid_v1.sh DIR [SEED]     DIR relative to tang/ or absolute; writes DIR/wfgrid.fs (git-ignored), DIR/wfgrid.usage.txt
SD=$(cd "$(dirname "$0")" && pwd)
case "$1" in /*) cd "$1" || exit 1;; *) cd "$SD/$1" || exit 1;; esac
SEED=${2:-1}; NAME=wfgrid; R=$SD/../rtl
cp $R/wf_ports_v2.vh $R/wf_ports12_v1.vh .
cp $SD/wfram/board_uart_rx.v $SD/wfram/board_uart_tx.v . 2>/dev/null
cp $SD/pins_wfmult_v1.cst $NAME.cst   # pristine pin file each time (gowin_pack -s rewrites the file it is given)
yosys -q -p "read_verilog -sv -I. board_top_wfgrid.v board_uart_rx.v board_uart_tx.v $R/wf_ram_v1.v $R/wf_hdr_eng_v1.v $R/wf_hdr_eng_v2.v $R/wf_mut2_v10.v $R/wf_mut2_v12.v $R/wf_mut2_v13.v $R/wf_mut2_v16.v $R/wf_func_v8.v $R/wf_mut2_v17.v $R/wf_func_v9.v $R/wf_sinkp_v2.v $R/wf_mut2_v11.v $R/wf_cell_v7.v $R/wf_func_v5.v $R/wf_cell_v5.v $R/wf_cell_v4.v $R/wf_func_v4.v $R/wf_nodes_v4.v $R/wf_mut2_v18.v $R/wf_func_v10.v $R/wf_sinkp_v3.v $R/wf_cell_v8.v $R/wf_mut2_v19.v $R/wf_func_v11.v $R/wf_ebuf_v1.v $R/wf_ebufr_v1.v; hierarchy -top board_top_wfgrid; synth_gowin -top board_top_wfgrid -nowidelut -json $NAME.json; tee -o $NAME.stat stat" || exit 1
OK=0
for PNR in nextpnr-himbaechel nextpnr-himbaechel-gowin yowasp-nextpnr-himbaechel-gowin; do
  command -v $PNR >/dev/null || continue
  echo "== nextpnr: $(command -v $PNR) =="
  if $PNR --device 'GW2AR-LV18QN88C8/I7' --vopt family=GW2A-18C --vopt cst=$NAME.cst --seed $SEED --json $NAME.json --write ${NAME}_r.json --report ${NAME}_rep.json --freq 27 > $NAME.pnr.log 2>&1; then OK=1; break; fi
  echo "this nextpnr failed:"; grep -E "^ERROR" $NAME.pnr.log | head -3
done
[ $OK = 1 ] || { echo "no nextpnr routed the design"; exit 1; }
{
  echo "== $NAME resource usage (nextpnr, GW2AR-18, seed $SEED) =="
  awk '/Device utilisation/ { blk = "" } /Device utilisation/, /^Info: Placed/ { blk = blk $0 "\n" } END { printf "%s", blk }' $NAME.pnr.log | grep -E "LUT4|ALU:|DFF:|IOB|BSRAM|SSRAM|RAM16|RPLL|PLL" | grep -vE ":\s+0/" | sed 's/^Info: *//'
  grep -E "Max frequency|FAIL" $NAME.pnr.log | tail -2 | sed 's/^Info: *//'
  echo "cells in the grid: $(grep -c '^wf_mut2_v1' board_top_wfgrid.v)"
} | tee $NAME.usage.txt
gowin_pack -d 'GW2AR-LV18QN88C8/I7' -o $NAME.fs -s $NAME.phys.cst ${NAME}_r.json && echo "bitstream: $PWD/$NAME.fs"
