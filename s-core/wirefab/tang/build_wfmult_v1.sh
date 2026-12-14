#!/bin/sh
# build_wfmult_v1.sh (ledger #1982): open flow for the Tang Nano 20K, as tools/board_mutability2_v1.py does it: yosys synth_gowin -nowidelut, nextpnr-himbaechel-gowin at 27 MHz, gowin_pack.
#   usage: sh build_wfmult_v1.sh DIR [SEED]        DIR = wfmult4 or wfmult8 (made by python3 gen_tang_v1.py N NB); writes DIR/wfmultN.fs when timing is met (the .fs is git-ignored)
# Needs: yosys, pip install yowasp-nextpnr-himbaechel-gowin apycula (gives yowasp-nextpnr-himbaechel-gowin and gowin_pack). Load: openFPGALoader -b tangnano20k DIR/wfmultN.fs
cd "$(dirname "$0")/$1" || exit 1
SEED=${2:-1}; N=$(ls board_top_wfmult*.v | sed 's/board_top_wfmult\(.*\)\.v/\1/'); NAME=wfmult$N; R=../../rtl
cp $R/wf_ports_v2.vh $R/wf_ports12_v1.vh . 
yosys -q -p "read_verilog -sv -I. board_top_$NAME.v board_uart_rx.v board_uart_tx.v $R/wf_mut2_v6.v $R/wf_cell_v5.v $R/wf_cell_v4.v $R/wf_func_v4.v $R/wf_nodes_v4.v; hierarchy -check -top board_top_$NAME; synth_gowin -top board_top_$NAME -nowidelut -json $NAME.json; tee -o $NAME.stat stat" || exit 1
yowasp-nextpnr-himbaechel-gowin --device 'GW2AR-LV18QN88C8/I7' --vopt family=GW2A-18C --vopt cst=$NAME.cst --seed $SEED --json $NAME.json --write ${NAME}_r.json --report ${NAME}_rep.json --freq 27 > $NAME.pnr.log 2>&1
tail -5 $NAME.pnr.log
grep -E "Max frequency|FAIL" $NAME.pnr.log | tail -3
gowin_pack -d 'GW2AR-LV18QN88C8/I7' -o $NAME.fs -s $NAME.cst ${NAME}_r.json && echo "bitstream: $PWD/$NAME.fs"
