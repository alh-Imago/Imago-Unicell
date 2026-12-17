#!/bin/sh
# flag_sizes_v2.sh (ledger #2058): yosys size (synth_gowin -nowidelut) of the header-flag build of gen_grid_v20 (--flag) and of the several-groups build of gen_grid_v21 (--flag2), 5 x 4 full cells, fork cells 14,9,4,19,5, slice-in on all 20, framed.   usage: sh flag_sizes_v2.sh
SD=$(cd "$(dirname "$0")" && pwd); R=$SD/../rtl
A="--w 5 --h 4 --anysink --idcell --fork 14,9,4,19,5 --sliceout --slicein 0,1,2,3,4,5,6,7,8,9,10,11,12,13,14,15,16,17,18,19 --framed --name x --date 20261217"
for V in 20 21; do
  D=/tmp/fs2_$V; rm -rf $D; mkdir -p $D
  if [ $V = 20 ]; then python3 $SD/gen_grid_v20.py --out $D $A --flag >/dev/null; else python3 $SD/gen_grid_v21.py --out $D $A --flag2 >/dev/null; fi
  cp $R/wf_ports_v2.vh $R/wf_ports12_v1.vh $SD/wfram/board_uart_rx.v $SD/wfram/board_uart_tx.v $D/
  ( cd $D && yosys -q -p "read_verilog -sv -I. board_top_wfgrid.v board_uart_rx.v board_uart_tx.v $R/wf_ram_v1.v $R/wf_hdr_eng_v1.v $R/wf_hdr_eng_v2.v $R/wf_mut2_v10.v $R/wf_mut2_v12.v $R/wf_mut2_v13.v $R/wf_mut2_v16.v $R/wf_func_v8.v $R/wf_mut2_v17.v $R/wf_func_v9.v $R/wf_sinkp_v2.v $R/wf_mut2_v11.v $R/wf_cell_v7.v $R/wf_func_v5.v $R/wf_cell_v5.v $R/wf_cell_v4.v $R/wf_func_v4.v $R/wf_nodes_v4.v $R/wf_mut2_v18.v $R/wf_func_v10.v $R/wf_sinkp_v3.v $R/wf_cell_v8.v $R/wf_mut2_v19.v $R/wf_func_v11.v; hierarchy -check -top board_top_wfgrid; synth_gowin -top board_top_wfgrid -nowidelut -json w.json; tee -o w.stat stat" ) &
done
wait
for V in 20 21; do echo "== gen_grid_v$V"; grep -E "^ +(LUT[1-4]|DFF[A-Z]*|ALU) " /tmp/fs2_$V/w.stat | awk '{n[$1]=$2} END{l=n["LUT1"]+n["LUT2"]+n["LUT3"]+n["LUT4"]; d=n["DFF"]+n["DFFE"]+n["DFFR"]+n["DFFRE"]+n["DFFS"]+n["DFFSE"]; print "LUT total", l, " DFF total", d, " ALU", n["ALU"]}'; done
