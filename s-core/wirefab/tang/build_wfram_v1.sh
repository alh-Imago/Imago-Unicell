#!/bin/sh
# build_wfram_v1.sh (ledger #1991): build the RAM card test (wfram/board_top_wfram.v + rtl/wf_ram_v1.v) for the Tang Nano 20K, same open flow and pin file as build_wfmult_v2.sh.
#   usage: sh build_wfram_v1.sh IMPL [SEED]     IMPL 0 = LUT RAM, 1 = block RAM (8 blocks of 32 x 32, the shape that read right in the board probe)
#   writes wfram/wfram_iIMPL.fs and wfram/wfram_iIMPL.usage.txt (both git-ignored). Load: openFPGALoader -b tangnano20k wfram/wfram_i0.fs ; then python3 wfram_host_v1.py PORT
SD=$(cd "$(dirname "$0")" && pwd); cd "$SD/wfram" || exit 1
IMPL=${1:-0}; SEED=${2:-1}; NAME=wfram_i$IMPL; R=$SD/../rtl
cp $SD/pins_wfmult_v1.cst $NAME.cst
yosys -q -p "read_verilog -sv board_top_wfram.v board_uart_rx.v board_uart_tx.v $R/wf_ram_v1.v; chparam -set IMPL $IMPL board_top_wfram; hierarchy -check -top board_top_wfram; synth_gowin -top board_top_wfram -nowidelut -json $NAME.json; tee -o $NAME.stat stat" || exit 1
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
} | tee $NAME.usage.txt
gowin_pack -d 'GW2AR-LV18QN88C8/I7' -o $NAME.fs -s $NAME.phys.cst ${NAME}_r.json && echo "bitstream: $PWD/$NAME.fs"
