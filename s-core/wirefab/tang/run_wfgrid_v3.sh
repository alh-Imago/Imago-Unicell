#!/bin/sh
# run_wfgrid_v3.sh (ledger #1999, Linux; v2 left as proven): load a general grid bitstream (build_wfgrid_v1.sh DIR [SEED]) onto the Tang Nano 20K and run wfgrid_host_v3.py.   sh run_wfgrid_v3.sh DIR [PORT] [host options, e.g. --preload, --preload --times 170 245 --cells 5 6]
cd "$(dirname "$0")" || exit 1
DIR=$1; [ $# -gt 0 ] && shift
FS=$DIR/wfgrid.fs; [ -f "$FS" ] || { echo "no $FS (build it first: sh build_wfgrid_v1.sh $DIR [SEED])"; exit 1; }
openFPGALoader -b tangnano20k "$FS" || { echo "load failed"; exit 1; }
echo "loaded $FS; waiting 4 s for the serial port"; sleep 4
P=${1:-$(ls /dev/ttyUSB* 2>/dev/null | sort -V | tail -1)}; [ $# -gt 0 ] && shift
echo "serial port: $P"
python3 wfgrid_host_v3.py "$P" "$@"
echo "host test finished, exit code $?"
