#!/bin/sh
# build_wfgrid_v18.sh (ledger #2109): build_wfgrid_v17.sh (left as is) plus rtl/wf_mut2_v26.v and wf_mut2_v27.v (cells with the wave-mark output for the failure map).
# build_wfgrid_v17.sh (ledger #2103): build_wfgrid_v16.sh (left as is) plus rtl/wf_mut2_v24.v and wf_mut2_v25.v (cells with the face output for the offset records).
# build_wfgrid_v16.sh (ledger #2101): build_wfgrid_v15.sh (left as is) plus rtl/wf_mut2_v22.v and wf_mut2_v23.v (the cell pair with the lock output for the cell lists). Was build_wfgrid_v15.sh (ledger #2091): build_wfgrid_v14.sh (left as is) with wf_bram_v1.v (the serial buffer) added. Was build_wfgrid_v14.sh (ledger #2089): build_wfgrid_v13.sh (left as is) with the time-out files wf_mut2_v21.v, wf_cell_v12.v, wf_srcp_v3.v, wf_sinkp_v5.v added. Was build_wfgrid_v13.sh (ledger #2084): build_wfgrid_v6.sh (left as is) with the held-route files wf_mut2_v20.v, wf_cell_v9.v, wf_srcp_v2.v, wf_sinkp_v4.v in the file list (designs made by gen_grid_v27.py --hold) and the cell count of the usage file counting every wf_mut2_v* cell. Was build_wfgrid_v6.sh:
# build_wfgrid_v6.sh (ledger #2035): build_wfgrid_v5.sh (left as is) with the cell wf_mut2_v13.v (scout-carried ID) in the file list, for designs made by gen_grid_v12.py --anysink --idcell. Was build_wfgrid_v5.sh (ledger #2033): build_wfgrid_v4.sh (left as is) with the any-sink cell wf_mut2_v12.v and the sink wf_sinkp_v2.v in the file list, for designs made by gen_grid_v11.py --anysink [--idtab N]. Was build_wfgrid_v4.sh (ledger #2014; also for gen_grid_v7 designs): build_wfgrid_v3.sh (left as is) for designs made by gen_grid_v6.py (cells wf_mut2_v10, or wf_mut2_v11 + wf_cell_v7 with --locks, kinds F W I C S K). Was build_wfgrid_v1.sh (ledger #1994): build a general grid design (made by gen_grid_v1.py) for the Tang Nano 20K: yosys synth_gowin -nowidelut, nextpnr-himbaechel-gowin at 27 MHz, gowin_pack. Same flow and pin file as build_wfmult_v2.sh.
#   usage: sh build_wfgrid_v1.sh DIR [SEED]     DIR relative to tang/ or absolute; writes DIR/wfgrid.fs (git-ignored), DIR/wfgrid.usage.txt
SD=$(cd "$(dirname "$0")" && pwd)
case "$1" in /*) cd "$1" || exit 1;; *) cd "$SD/$1" || exit 1;; esac
SEED=${2:-1}; NAME=wfgrid; R=$SD/../rtl
cp $R/wf_ports_v2.vh $R/wf_ports12_v1.vh .
cp $SD/wfram/board_uart_rx.v $SD/wfram/board_uart_tx.v . 2>/dev/null
cp $SD/pins_wfmult_v1.cst $NAME.cst   # pristine pin file each time (gowin_pack -s rewrites the file it is given)
yosys -q -p "read_verilog -sv -I. board_top_wfgrid.v board_uart_rx.v board_uart_tx.v $R/wf_ram_v1.v $R/wf_hdr_eng_v1.v $R/wf_mut2_v10.v $R/wf_mut2_v12.v $R/wf_mut2_v13.v $R/wf_bram_v1.v $R/wf_mut2_v21.v $R/wf_mut2_v22.v $R/wf_mut2_v23.v $R/wf_mut2_v24.v $R/wf_mut2_v25.v $R/wf_mut2_v26.v $R/wf_mut2_v27.v $R/wf_cell_v12.v $R/wf_srcp_v3.v $R/wf_sinkp_v5.v $R/wf_mut2_v20.v $R/wf_cell_v9.v $R/wf_srcp_v2.v $R/wf_sinkp_v4.v $R/wf_sinkp_v2.v $R/wf_mut2_v11.v $R/wf_cell_v7.v $R/wf_func_v5.v $R/wf_cell_v5.v $R/wf_cell_v4.v $R/wf_func_v4.v $R/wf_nodes_v4.v; hierarchy -check -top board_top_wfgrid; synth_gowin -top board_top_wfgrid -nowidelut -json $NAME.json; tee -o $NAME.stat stat" || exit 1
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
  echo "cells in the grid: $(grep -c '^wf_mut2_v' board_top_wfgrid.v)"
} | tee $NAME.usage.txt
gowin_pack -d 'GW2AR-LV18QN88C8/I7' -o $NAME.fs -s $NAME.phys.cst ${NAME}_r.json && echo "bitstream: $PWD/$NAME.fs"
