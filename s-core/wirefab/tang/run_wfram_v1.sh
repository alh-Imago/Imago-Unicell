#!/bin/sh
# run_wfram_v1.sh (ledger #1991, Linux): load a RAM test bitstream onto the Tang Nano 20K and run the host test.   sh run_wfram_v1.sh IMPL [PORT]     (IMPL 0 = LUT RAM, 1 = block RAM; build with build_wfram_v1.sh IMPL first)
cd "$(dirname "$0")" || exit 1
openFPGALoader -b tangnano20k wfram/wfram_i$1.fs || { echo "load failed"; exit 1; }
echo "loaded; waiting 4 s for the serial port"; sleep 4
P=${2:-$(ls /dev/ttyUSB* 2>/dev/null | sort -V | tail -1)}
echo "serial port: $P"
python3 wfram_host_v1.py "$P"
