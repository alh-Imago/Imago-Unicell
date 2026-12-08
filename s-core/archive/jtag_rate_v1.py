#!/usr/bin/env python3
"""jtag_rate_v1.py (ledger #1822): how fast one JTAG scan goes through OpenOCD, with nothing to send (empty scans, read-only; no JPROGRAM, no data sent to the design).
Run: nix shell nixpkgs#openocd --command python3 jtag_rate_v1.py [--scans 2000] [--speed 6000]
Prints scans per second, microseconds per scan, and the wire time a scan needs at the cable clock (W bits at `adapter speed` kHz) so the two can be compared."""
import argparse, sys, time, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import jtagport as J
ap = argparse.ArgumentParser(); ap.add_argument('--scans', type=int, default=2000); ap.add_argument('--speed', type=int, default=6000, help='the cable clock in kHz the config uses (only for the wire-time line)')
a = ap.parse_args()
port = J.JtagSerial('jtag')
try:
    t0 = time.time()
    for _ in range(a.scans): port.exchange()
    dt = time.time() - t0
finally:
    port.close()
per = dt / a.scans; wire = J.W / (a.speed * 1000.0)
print('%d empty scans of %d bits in %.2f s: %.0f scans/s, %.0f us per scan' % (a.scans, J.W, dt, a.scans / dt, per * 1e6))
print('wire time of one scan at %d kHz: %.0f us (%.0f%% of the measured time per scan)' % (a.speed, wire * 1e6, 100 * wire / per))
print('a scan can carry up to %d bytes, so at this rate the best case is %.0f bytes/s one way if every scan carried a full window' % (J.K, J.K / per))
