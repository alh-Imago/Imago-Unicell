"""jtagport_v2.py (ledger #1825): jtagport.py (left as proven; its OpenOcdScanner, LinkError and constants are imported, not copied, so the shell still watches and closes every OpenOCD link) with the scan WINDOW K as a setting of the link, because a build can now have a window other than 32 bytes (make_mb_v21.py, name suffix j<K>, up to 255).
K comes from, in this order: the port string ('jtag?k=128' or 'jtag:HOST:PORT?k=128'), the environment variable SCORE_JTAG_K, else 32 (a build without the j suffix; then it behaves exactly as jtagport.py).
The module constants K and W still hold the default 32 (other files read them).  A window that does not match the card's gives the "wrong marker" error of v1, now with a hint about the window.
(Text of jtagport.py follows.)
"""

_V1_DOC = """jtagport.py - the host side of the Kintex card's JTAG byte link (fpga/jtag_link_v1.v).  It looks like a serial port (write / read / flush /
reset_input_buffer / close / timeout) so host_sc.Board, sdt_host, batch and scbatch work unchanged:   Board('jtag')  or  Board('jtag:HOST:PORT').

How it talks: OpenOCD (the same one k7_tree4_jtag used) holds the cable; this module sends it `irscan` / `drscan` commands over OpenOCD's TCL port.
    'jtag'            start openocd here with s-core/k7/openocd_ft232h.cfg (needs openocd on PATH: `nix shell nixpkgs#openocd`), then connect to it
    'jtag:HOST:PORT'  connect to an OpenOCD that is already running (it must have `tcl_port PORT` and the card's tap named xc7.tap)
Each exchange is one scan of USER1 (IR 0x02) of W = 16 + 8*K bits: see the header of fpga/jtag_link_v1.v for the word layout.  Rules this module follows:
  * a word shifted in is acted on by the design only at the START OF THE NEXT scan, so write() data needs one more scan to take effect (flush() does it);
  * an ack (we have taken the window we were shown) is also acted on one scan late, so the response to a scan that carries an ack shows the old window:
    its payload is ignored here;
  * bytes are only sent while the design's last response said ready;
  * every response must carry the marker 4'h5 in bits 15:12, otherwise the link is not what we think it is and an error is raised."""
import os, socket, subprocess, time, shutil, tempfile, atexit
from jtagport import HERE, K, W, IR_USER1, DEFAULT_CFG, LinkError, OpenOcdScanner      # the SAME classes as jtagport.py (the shell watches and closes the OpenOCD links through jtagport.OpenOcdScanner; a second copy would escape it)


def split_window(port):
    """'jtag:H:P?k=128' -> ('jtag:H:P', 128); no ?k= -> the environment variable SCORE_JTAG_K, else 32"""
    k = None
    if '?' in port:
        port, q = port.split('?', 1)
        for kv in q.split('&'):
            if kv.startswith('k='): k = int(kv[2:])
    if k is None and os.environ.get('SCORE_JTAG_K'): k = int(os.environ['SCORE_JTAG_K'])
    k = 32 if k is None else k
    if not 1 <= k <= 255: raise LinkError('the scan window K must be 1 to 255 bytes (the count of the scan word is 8 bits), not %d' % k)
    return port, k


class JtagSerial:
    """serial.Serial look-alike over the JTAG link.  `scanner` is anything with scan(width, value) -> value (tests pass a model)."""
    def __init__(self, port='jtag', timeout=2, scanner=None, k=None):
        port, k_port = split_window(port)
        self.K = k if k is not None else k_port; self.W = 16 + 8 * self.K
        self.timeout = timeout
        self.sc = scanner if scanner is not None else OpenOcdScanner(port)
        self.txq, self.rxq = bytearray(), bytearray()
        self.ready, self.ack_pending = True, False
        self.scans = 0
        self.exchange(); self.exchange()           # settle: the first scans only prime the pipeline

    # ---- one scan
    def exchange(self):
        send = bytes(self.txq[:self.K]) if self.ready else b''
        word = len(send) | (1 << 8 if self.ack_pending else 0) | (0xA << 12)
        for i, b in enumerate(send): word |= b << (16 + 8 * i)
        was_ack = self.ack_pending
        v = self.sc.scan(self.W, word)
        self.scans += 1
        if (v >> 12) & 0xF != 0x5: raise LinkError('the JTAG link answered with a wrong marker (%#x): is the Kintex S-Core bitstream loaded, and is its scan window %d bytes? (a build named ...j128 has a window of 128; no j in the name means 32)' % ((v >> 12) & 0xF, self.K))
        del self.txq[:len(send)]
        nout, self.ready = v & 0xFF, bool((v >> 8) & 1)
        if nout > self.K: raise LinkError('window of %d bytes (more than %d)' % (nout, self.K))
        self.ack_pending = False
        if not was_ack and nout:
            self.rxq += bytes((v >> (16 + 8 * i)) & 0xFF for i in range(nout))
            self.ack_pending = True

    # ---- serial-like API
    def write(self, b):
        self.txq += bytes(b); return len(b)

    def flush(self):
        """get everything written so far to the design and acted on (two scans per K bytes, plus one to make the last word take effect)"""
        n = 0
        while self.txq and n < 100000: self.exchange(); n += 1
        self.exchange()

    def read(self, n):
        t0 = time.time()
        while len(self.rxq) < n:
            self.exchange()
            if time.time() - t0 > self.timeout: break
        out = bytes(self.rxq[:n]); del self.rxq[:n]; return out

    @property
    def in_waiting(self): return len(self.rxq)

    def reset_input_buffer(self):
        for _ in range(4): self.exchange()
        self.rxq.clear()

    def close(self):
        if hasattr(self.sc, 'close'): self.sc.close()
