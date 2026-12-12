#!/bin/bash
# build_tang.sh - synthesise, place and route the wirefab self-test for the Tang Nano 20K with the
# same open flow as s-core/fpga/build_tang_v2.sh (yosys synth_gowin -nowidelut -> nextpnr-himbaechel
# -> gowin_pack). Usage: ./build_tang.sh [--out DIR] [--cols W] [--rows H] [--seed N] [--design tang|chain|bram|bram_blk|bram2] [--layout 0|1] [--synth-only] [--allow-timing-fail]
set -euo pipefail
HERE=$(cd "$(dirname "$0")" && pwd); RTL=$HERE/../rtl
DEFS=""; XP=""; LAYOUT=0; DESIGN=tang; OUT=$HERE/build; W=12; H=8; SEED=1; ONLY=0; PNR_EXTRA=""
while [ $# -gt 0 ]; do case "$1" in
  --out) OUT=$2; shift 2;; --cols) W=$2; shift 2;; --rows) H=$2; shift 2;; --seed) SEED=$2; shift 2;;
  --synth-only) ONLY=1; shift;; --design) DESIGN=$2; shift 2;; --layout) LAYOUT=$2; shift 2;; --allow-timing-fail) PNR_EXTRA=--timing-allow-fail; shift;;
  -h|--help) sed -n '2,4p' "$0"; exit 0;; *) echo "unknown option $1"; exit 1;; esac; done
DEVICE="GW2AR-LV18QN88C8/I7"
case "$DESIGN" in
  tang)  TOP=wf_top_tang;  SRCS="$HERE/wf_top_tang.v $HERE/wf_loader_v2.v $HERE/wf_fabric_v2.v $HERE/wf_uart_tx.v $RTL/wf_cell_v3.v $RTL/wf_nodes_v2.v";;
  chain) TOP=wf_top_chain; SRCS="$HERE/wf_top_chain.v $HERE/wf_loader_v3.v $HERE/wf_fabric_v3.v $HERE/wf_uart_tx.v $RTL/wf_cell_v3.v $RTL/wf_nodes_v2.v"; [ "$OUT" = "$HERE/build" ] && OUT=$HERE/build_chain;;
  bram)  TOP=wf_top_bram; DEFS=""; SRCS="$HERE/wf_top_bram.v $HERE/wf_loader_v4.v $HERE/wf_fabric_v3.v $HERE/wf_uart_tx.v $HERE/wf_uart_rx.v $RTL/wf_cell_v3.v $RTL/wf_nodes_v2.v"; [ "$OUT" = "$HERE/build" ] && OUT=$HERE/build_bram;;
  bram_blk) TOP=wf_top_bram; DEFS="-DWF_BLOCK_RAM";  SRCS="$HERE/wf_top_bram.v $HERE/wf_loader_v4.v $HERE/wf_fabric_v3.v $HERE/wf_uart_tx.v $HERE/wf_uart_rx.v $RTL/wf_cell_v3.v $RTL/wf_nodes_v2.v"; [ "$OUT" = "$HERE/build" ] && OUT=$HERE/build_bram_blk;;
  bram2) TOP=wf_top_bram_v2; DEFS=""; XP="-set LAYOUT $LAYOUT"; SRCS="$HERE/wf_top_bram_v2.v $HERE/wf_loader_v4.v $HERE/wf_fabric_v4.v $HERE/wf_uart_tx.v $HERE/wf_uart_rx.v $RTL/wf_cell_v3.v $RTL/wf_func_v3.v $RTL/wf_nodes_v2.v"; [ "$OUT" = "$HERE/build" ] && OUT=$HERE/build_bram2_l$LAYOUT;;
  *) echo "unknown design $DESIGN (tang, chain, bram, bram_blk or bram2)"; exit 1;;
esac
mkdir -p "$OUT"; cd "$OUT"
printf "top=%s W=%s H=%s seed=%s built=%s\n" $TOP $W $H $SEED "$(date -u +%FT%TZ)" | tee build_info.txt
YS=$(command -v yosys || command -v yowasp-yosys || true)
[ -n "$YS" ] || { echo "MISSING: yosys (sudo apt install yosys)"; exit 1; }
echo "== 1/3 yosys synth_gowin -nowidelut =="
$YS -q -l synth.log -p "read_verilog -sv $DEFS -I$RTL $SRCS ; chparam -set W $W -set H $H $XP $TOP ; hierarchy -top $TOP ; synth_gowin -nowidelut -top $TOP -json $TOP.json"
grep -E "^ +(LUT1|LUT2|LUT3|LUT4|ALU|DFF|DFFE|DFFR|DFFRE|DFFC|DFFCE|DFFS|DFFSE|DFFP|DFFPE|DFFN|RAM16SDP4|SDPB|MULT18X18)( |$)" synth.log | tail -n 20 || true
[ "$ONLY" = 1 ] && exit 0
echo "== 2/3 nextpnr-himbaechel-gowin place and route (27 MHz) =="
cp "$HERE/$TOP.cst" "$TOP.cst"
PNR=$(command -v nextpnr-himbaechel || command -v nextpnr-himbaechel-gowin || command -v yowasp-nextpnr-himbaechel-gowin || true)
[ -n "$PNR" ] || { echo "MISSING: nextpnr for Gowin. Install: pip install --break-system-packages yowasp-nextpnr-himbaechel-gowin apycula   (apycula gives gowin_pack)"; exit 1; }
command -v gowin_pack >/dev/null || { echo "MISSING: gowin_pack (pip install --break-system-packages apycula)"; exit 1; }
$PNR --device "$DEVICE" --vopt family=GW2A-18C --vopt cst="$TOP.cst" --seed $SEED $PNR_EXTRA --json "$TOP.json" --write "${TOP}_routed.json" --report "${TOP}_report.json" --freq 27 2>&1 | tee pnr.log | tail -n 15
echo "== 3/3 gowin_pack =="
gowin_pack -d "$DEVICE" -o "$TOP.fs" -s "$TOP.cst" "${TOP}_routed.json"
python3 - "$TOP" << 'PYEOF'
import json, sys
r = json.load(open(sys.argv[1] + "_report.json")); u = r["utilization"]
for k in ("LUT4", "ALU", "DFF", "RAM16SDP4", "BSRAM", "IOB"):
    if k in u: print("%-10s %6d / %d" % (k, u[k]["used"], u[k]["available"]))
for c, f in r["fmax"].items(): print("Fmax %s: %.1f MHz (target %.0f)" % (c, f["achieved"], f["constraint"]))
PYEOF
echo "Bitstream: $OUT/$TOP.fs"
echo "Load (SRAM only, lost at power-off):  openFPGALoader -b tangnano20k $OUT/$TOP.fs"
echo "Read the result:  a serial terminal on the Tang's USB-UART at 115200 8N1 (for example: stty -F /dev/ttyUSB1 115200 raw; cat /dev/ttyUSB1)"
