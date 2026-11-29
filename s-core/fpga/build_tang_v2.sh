#!/bin/bash
# build_tang_v2.sh - synthesise, place and route the CURRENT S-Core dispatcher (sc_top_tang_v2: sc_sys_v29 blocks, host_bridge_v13, UART, SDRAM far RAM) for the Tang Nano 20K
# with the same open flow as build_tang.sh (yosys synth_gowin -nowidelut -> nextpnr-himbaechel-gowin -> gowin_pack).  Ledger #1629.  build_tang.sh (pools 1-11) is left as proven.
# Usage: ./build_tang_v2.sh [--out DIR] [--slices S] [--code WORDS] [--mulu 0..5] [--units NU] [--shared WORDS] [--data DMW] [--seed N] [--synth-only]
set -euo pipefail
HERE=$(cd "$(dirname "$0")" && pwd); SC=$HERE/..
OUT=$HERE/build_v2; S=4; IMW=512; MULU=0; NU=2; DSH=256; DMW=16; SEED=1; ONLY=0; PNR_EXTRA=""; CODERAM=lut; ULW=2
while [ $# -gt 0 ]; do case "$1" in
  --out) OUT=$2; shift 2;; --slices) S=$2; shift 2;; --code) IMW=$2; shift 2;; --mulu) MULU=$2; shift 2;; --units) NU=$2; shift 2;;
  --shared) DSH=$2; shift 2;; --data) DMW=$2; shift 2;; --seed) SEED=$2; shift 2;; --ulw) ULW=$2; shift 2;; --allow-timing-fail) PNR_EXTRA=--timing-allow-fail; shift;; --code-ram) CODERAM=$2; shift 2;; --synth-only) ONLY=1; shift;;
  -h|--help) sed -n '2,4p' "$0"; exit 0;; *) echo "unknown option $1"; exit 1;; esac; done
W=$((1 << ULW)); TOP=sc_top_tang_v2; DEVICE="GW2AR-LV18QN88C8/I7"
SRCS="$HERE/$TOP.v $HERE/sc_block_v10.v $HERE/host_bridge_v13.v $HERE/blk_cmd_v1.v $HERE/blk_rd_v2.v $HERE/far_arb.v $HERE/sdram_ctl.v $HERE/uart.v $HERE/far_copy.v $HERE/batch_seq_v2.v $SC/sc_sys_v29.v $SC/fit_search_tree_v2.v $SC/uc_core_v2w.v $SC/uc_unity$W.v $SC/uc_unitm$W.v"
mkdir -p "$OUT"; cd "$OUT"
# The shared code store is a simple-dual-port RAM (own write and read address); the open place-and-route tool has no site for the Gowin SDPX9 / DPX9 block RAM modes (single-port SPX9 places).
# So the code store goes into LUT-RAM here: a copy of sc_sys_v29.v with ram_style "distributed" on imem_sh is made in the build folder (the proven file is not touched).  --code-ram block keeps it in block RAM (does not place today).
if [ "$CODERAM" = lut ]; then sed '/reg \[31:0\] imem_sh /s/ram_style = "block"/ram_style = "distributed"/' "$SC/sc_sys_v29.v" > sc_sys_v29_lutcode.v; SRCS="${SRCS//$SC\/sc_sys_v29.v/$OUT/sc_sys_v29_lutcode.v}"; grep -c 'distributed.*imem_sh' sc_sys_v29_lutcode.v | sed 's/^/imem_sh lines made distributed: /'; fi
printf "top=%s slices=%s code_words=%s mulu=%s units=%s shared=%s data=%s seed=%s built=%s\n" $TOP $S $IMW $MULU $NU $DSH $DMW $SEED "$(date -u +%FT%TZ)" | tee build_info.txt
YS=$(command -v yosys || command -v yowasp-yosys)
echo "== 1/3 yosys synth_gowin -nowidelut =="
$YS -q -l synth.log -p "read_verilog -sv $SRCS ; chparam -set S $S -set IMEM_WORDS $IMW -set MULU $MULU -set NU $NU -set ULW $ULW -set DSH $DSH -set DMW $DMW $TOP ; hierarchy -top $TOP ; synth_gowin -nowidelut -top $TOP -json $TOP.json"
grep -E "^ +(LUT4|ALU|DFF|DFFE|DFFR|DFFC|DFFS|RAM16SDP4|SDPB|DPB|MULT18X18|MULT9X9|MULTALU)" synth.log | tail -n 20 || true
[ "$ONLY" = 1 ] && exit 0
echo "== 2/3 nextpnr-himbaechel-gowin place and route (27 MHz) =="
cp "$HERE/sc_top_tang_v2.cst" "$TOP.cst"
PNR=$(command -v nextpnr-himbaechel || command -v nextpnr-himbaechel-gowin || command -v yowasp-nextpnr-himbaechel-gowin)
$PNR --device "$DEVICE" --vopt family=GW2A-18C --vopt cst="$TOP.cst" --seed $SEED $PNR_EXTRA --json "$TOP.json" --write "${TOP}_routed.json" --report "${TOP}_report.json" --freq 27 2>&1 | tee pnr.log | tail -n 15
echo "== 3/3 gowin_pack =="
gowin_pack -d "$DEVICE" -o "$TOP.fs" -s "$TOP.cst" "${TOP}_routed.json"
python3 - "$TOP" << 'PYEOF'
import json, sys
r = json.load(open(sys.argv[1] + "_report.json")); u = r["utilization"]
for k in ("LUT4", "ALU", "DFF", "RAM16SDP4", "BSRAM", "IOB", "MULT18X18", "MULT9X9"):
    if k in u: print("%-10s %6d / %d" % (k, u[k]["used"], u[k]["available"]))
for c, f in r["fmax"].items(): print("Fmax %s: %.1f MHz (target %.0f)" % (c, f["achieved"], f["constraint"]))
PYEOF
echo "Bitstream: $OUT/$TOP.fs   Load (SRAM only): openFPGALoader -b tangnano20k $OUT/$TOP.fs"
