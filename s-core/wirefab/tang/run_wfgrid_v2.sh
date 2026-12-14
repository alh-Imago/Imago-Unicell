#!/bin/sh
# run_wfgrid_v2.sh (ledger #1997, Linux; run_wfgrid_v1.sh left as proven): load a general grid bitstream (build_wfgrid_v1.sh DIR) onto the Tang Nano 20K and run the host test.   sh run_wfgrid_v2.sh DIR [PORT] [host options, e.g. --scale 2, --failover]
# (first version stopped silently after "serial port:" because `shift` with no argument left ends a POSIX shell; fixed 14 Dec 2026)
cd "$(dirname "$0")" || exit 1
DIR=$1; [ $# -gt 0 ] && shift
FS=$DIR/wfgrid.fs; [ -f "$FS" ] || { echo "no $FS (build it first: sh build_wfgrid_v1.sh $DIR)"; exit 1; }
openFPGALoader -b tangnano20k "$FS" || { echo "load failed"; exit 1; }
echo "loaded $FS; waiting 4 s for the serial port"; sleep 4
P=${1:-$(ls /dev/ttyUSB* 2>/dev/null | sort -V | tail -1)}; [ $# -gt 0 ] && shift
echo "serial port: $P"
python3 wfgrid_host_v2.py "$P" "$@"
echo "host test finished, exit code $?"
