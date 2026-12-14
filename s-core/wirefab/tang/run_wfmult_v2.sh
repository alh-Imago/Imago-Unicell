#!/bin/sh
# run_wfmult_v2.sh (ledger #1988, Linux; run_wfmult_v1.sh left as proven; DIR may be an absolute path; uses wfmult_host_v2.py which also prints the build id): load a wfmult bitstream onto the Tang Nano 20K and run the host test.   sh run_wfmult_v1.sh DIR [PORT]
cd "$(dirname "$0")" || exit 1
FS=$(ls "$1"/wfmult*.fs) || exit 1
openFPGALoader -b tangnano20k "$FS" || { echo "load failed"; exit 1; }
echo "loaded $FS; waiting 4 s for the serial port"; sleep 4
P=${2:-$(ls /dev/ttyUSB* 2>/dev/null | sort -V | tail -1)}
echo "serial port: $P"
python3 wfmult_host_v2.py "$P"
