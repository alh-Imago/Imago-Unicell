#!/usr/bin/env python3
"""tang_ping_v1.py - ask a Tang Nano 20K running sc_top_tang_v2 for its V reply over each serial port (115200 8N1).
Use:  python3 tang_ping_v1.py [DEVICE ...]      with no device it tries every /dev/serial/by-id entry whose name contains SIPEED.
The V reply is 8 bytes: 'S' 'C' version(1) slices(1) code words(2, little-endian) data words(2).  Version 12, 2 slices, 256 code words, 16 data words is expected
for the build of ledger #1629.  The port that answers is the UART; the other one is the JTAG side of the adapter.  Ledger #1630 (not logged yet)."""
import glob, os, sys, time
try:
    import serial
except ImportError:
    sys.exit('pyserial is missing:  pip install pyserial')
devs = sys.argv[1:] or [os.path.realpath(p) for p in sorted(glob.glob('/dev/serial/by-id/*')) if 'sipeed' in p.lower()]
if not devs: sys.exit('no SIPEED serial device found (is the Tang card plugged in?)')
for d in devs:
    try:
        s = serial.Serial(d, 115200, timeout=1.0); s.reset_input_buffer(); s.write(b'V'); r = s.read(8); s.close()
    except Exception as e:
        print('%s: cannot open (%s)' % (d, e)); continue
    if len(r) == 8 and r[:2] == b'SC':
        print('%s: ANSWERS  version %d, %d slices, %d code words, %d data words' % (d, r[2], r[3], r[4] | r[5] << 8, r[6] | r[7] << 8))
    else:
        print('%s: no valid answer (got %d bytes: %s)' % (d, len(r), r.hex()))
