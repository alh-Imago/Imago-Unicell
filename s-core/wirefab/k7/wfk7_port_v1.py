"""wfk7_port_v1.py (ledger #2122): a Port look-alike (write(b), read(n, timeout)) for the wirefab on the Kintex card, over the JTAG byte link (s-core/jtagport_v3.py JtagSerial).
The wirefab suites talk to a serial port; on the Kintex card there is none, so this class is what they get instead.  The grid inside the chip is unchanged: wfk7_bridge_v1.v turns the bytes into its serial form.
UNTESTED on the card.  Needs OpenOCD (-c ft232) as for the S-Core builds; the bitstream must already be loaded (SRAM).  Usage: p = JtagPort(); p.write(b'...'); p.read(n, 1.0)"""
import os, sys, time
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..'))
import jtagport_v3 as jp

class JtagPort:
    def __init__(self, path='jtag'):
        self.s = jp.JtagSerial(path, timeout=0.5)
    def write(self, b):
        self.s.write(b); self.s.flush()
    def read(self, n, timeout=1.0):
        self.s.timeout = timeout
        return self.s.read(n)
    def close(self):
        self.s.close()
