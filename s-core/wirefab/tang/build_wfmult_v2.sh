#!/bin/sh
# build_wfmult_v2.sh (ledger #1988): build_wfmult_v1.sh (left as proven) taking a DIR that is relative to tang/ OR an absolute path (the wfab CLI builds in its own store folder); same steps. The text below is v1's.
# build_wfmult_v1.sh (ledger #1982): open flow for the Tang Nano 20K, as tools/board_mutability2_v1.py does it: yosys synth_gowin -nowidelut, nextpnr-himbaechel-gowin at 27 MHz, gowin_pack.
#   usage: sh build_wfmult_v1.sh DIR [SEED]        DIR = wfmult4 or wfmult8 (made by python3 gen_tang_v1.py N NB); writes DIR/wfmultN.fs when timing is met (the .fs is git-ignored)
# Needs: yosys, pip install yowasp-nextpnr-himbaechel-gowin apycula (gives yowasp-nextpnr-himbaechel-gowin and gowin_pack). Load: openFPGALoader -b tangnano20k DIR/wfmultN.fs
SD=$(cd "$(dirname "$0")" && pwd)
case "$1" in /*) cd "$1" || exit 1;; *) cd "$SD/$1" || exit 1;; esac
SEED=${2:-1}; N=$(ls board_top_wfmult*.v | sed 's/board_top_wfmult\(.*\)\.v/\1/'); NAME=wfmult$N; R=$SD/../rtl
cp $R/wf_ports_v2.vh $R/wf_ports12_v1.vh .
cp $SD/pins_wfmult_v1.cst $NAME.cst   # always start from the pristine pin file: gowin_pack -s REWRITES the file it is given (it did, in the first version of this script, and the rewritten file was committed)
yosys -q -p "read_verilog -sv -I. board_top_$NAME.v board_uart_rx.v board_uart_tx.v $R/wf_mut2_v7.v $R/wf_func_v5.v $R/wf_cell_v5.v $R/wf_cell_v4.v $R/wf_func_v4.v $R/wf_nodes_v4.v; hierarchy -check -top board_top_$NAME; synth_gowin -top board_top_$NAME -nowidelut -json $NAME.json; tee -o $NAME.stat stat" || exit 1
# same choice of nextpnr as build_tang.sh (native nextpnr-himbaechel first); every binary found is tried in turn until one routes (ledger #1984: a build on Alan's machine stopped with "Unconstrained IO" with the yowasp binary)
OK=0
for PNR in nextpnr-himbaechel nextpnr-himbaechel-gowin yowasp-nextpnr-himbaechel-gowin; do
  command -v $PNR >/dev/null || continue
  echo "== nextpnr: $(command -v $PNR) =="; $PNR --version 2>&1 | head -1
  if $PNR --device 'GW2AR-LV18QN88C8/I7' --vopt family=GW2A-18C --vopt cst=$NAME.cst --seed $SEED --json $NAME.json --write ${NAME}_r.json --report ${NAME}_rep.json --freq 27 > $NAME.pnr.log 2>&1; then OK=1; break; fi
  echo "this nextpnr failed:"; grep -E "^ERROR" $NAME.pnr.log | head -3
done
[ $OK = 1 ] || { echo "no nextpnr routed the design"; exit 1; }
# resource usage (ledger #1986): the last "Device utilisation" block of the nextpnr log (placed and routed), the wf cells count and the timing; also written to $NAME.usage.txt
{
  echo "== $NAME resource usage (nextpnr, GW2AR-18, seed $SEED) =="
  awk '/Device utilisation/ { blk = "" } /Device utilisation/, /^Info: Placed/ { blk = blk $0 "\n" } END { printf "%s", blk }' $NAME.pnr.log | grep -E "LUT4|ALU:|DFF:|IOB|BSRAM|SSRAM|RAM16|RPLL|PLL" | grep -vE ":\s+0/" | sed 's/^Info: *//'
  grep -E "Max frequency|FAIL" $NAME.pnr.log | tail -2 | sed 's/^Info: *//'
  echo "cells in the layout: $(grep -c '^ *wf_mut2_v7' board_top_$NAME.v)"
} | tee $NAME.usage.txt
gowin_pack -d 'GW2AR-LV18QN88C8/I7' -o $NAME.fs -s $NAME.phys.cst ${NAME}_r.json && echo "bitstream: $PWD/$NAME.fs"
