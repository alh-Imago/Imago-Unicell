"""jtagport_v3.py (ledger #1839): jtagport_v2.py (left as it is) with the host's own work per scan made cheaper, the bytes on the wire and the behaviour unchanged.
What v2 does per scan that grows with the window: it ORs the data bytes into the 1,040-bit word one at a time (a new big number for every byte), takes the reply apart one byte at a time with a shift of the whole number for each, cuts the word into 32-bit fields with a shift of the whole number for each, and ORs the 33 reply fields together one at a time.  v3 does each of those in one step through int.to_bytes / int.from_bytes.
The class names and the interface are the same (JtagSerial, split_window, LinkError, the constants), so `import jtagport_v3 as jtagport` is a drop-in; the scanner is a subclass of jtagport.OpenOcdScanner that only replaces `scan` (so the shell's link watcher and the timing probe, which act on OpenOcdScanner's __init__ and cmd, see it as before).
One experiment is built in and OFF by default: the environment variable SCORE_JTAG_FIELD (8, 16, 32 or 64; default 32, which is what v2 sends) sets how many bits go in each drscan field.  OpenOCD's cost per scan looked proportional to the number of bits (#1838); 64-bit fields halve the number of fields.  Whether OpenOCD accepts 64-bit fields and whether it is faster is not known (a refusal shows as a LinkError, no scan is made); only a card run can tell.
Differences, all in replies a healthy card never gives: v2 let a reply token wider than its field spill its extra bits into the next field; v3 cuts each token to its field's width.  The text of every drscan command is the same as v2's, byte for byte (tested)."""
import os
import jtagport as _JP
import jtagport_v2 as _J2
from jtagport import OpenOcdScanner, LinkError, IR_USER1
from jtagport_v2 import split_window

K = _J2.K; W = _J2.W        # the defaults other files read (32 bytes)

FIELD = int(os.environ.get('SCORE_JTAG_FIELD') or 32)
if FIELD not in (8, 16, 32, 64): raise ValueError('SCORE_JTAG_FIELD must be 8, 16, 32 or 64, not %r' % FIELD)

class FastOpenOcdScanner(OpenOcdScanner):
    """OpenOcdScanner with a cheaper scan(): the same drscan text (with FIELD = 32), the same result"""
    FIELD = FIELD
    def scan(self, width, value):
        F = self.FIELD; fb = F // 8
        full, tail = divmod(width, F)
        raw = (value & ((1 << width) - 1)).to_bytes((width + 7) // 8, 'little')
        fields = ['%d 0x%x' % (F, int.from_bytes(raw[fb * i:fb * i + fb], 'little')) for i in range(full)]
        if tail: fields.append('%d 0x%x' % (tail, int.from_bytes(raw[fb * full:], 'little')))
        out = self.cmd('drscan %s %s' % (self.tap, ' '.join(fields))).split()
        if len(out) != len(fields): raise LinkError('unexpected drscan answer: %r' % out)
        mask = (1 << F) - 1
        parts = [(int(t, 16) & mask).to_bytes(fb, 'little') for t in out[:full]]
        if tail: parts.append((int(out[full], 16) & ((1 << tail) - 1)).to_bytes((tail + 7) // 8, 'little'))
        return int.from_bytes(b''.join(parts), 'little')

class JtagSerial(_J2.JtagSerial):
    """jtagport_v2.JtagSerial with a cheaper exchange(); everything else (write, flush, read, close, the attributes) is v2's"""
    def __init__(self, port='jtag', timeout=2, scanner=None, k=None):
        if scanner is None:
            p, _ = split_window(port); scanner = FastOpenOcdScanner(p)
        _J2.JtagSerial.__init__(self, port, timeout, scanner, k)
    def exchange(self):
        send = bytes(self.txq[:self.K]) if self.ready else b''
        n = len(send)
        word = n | (0x100 if self.ack_pending else 0) | (0xA << 12)
        if n: word |= int.from_bytes(send, 'little') << 16
        was_ack = self.ack_pending
        v = self.sc.scan(self.W, word)
        self.scans += 1
        if (v >> 12) & 0xF != 0x5: raise LinkError('the JTAG link answered with a wrong marker (%#x): is the Kintex S-Core bitstream loaded, and is its scan window %d bytes? (a build named ...j128 has a window of 128; no j in the name means 32)' % ((v >> 12) & 0xF, self.K))
        del self.txq[:n]
        nout, self.ready = v & 0xFF, bool((v >> 8) & 1)
        if nout > self.K: raise LinkError('window of %d bytes (more than %d)' % (nout, self.K))
        self.ack_pending = False
        if not was_ack and nout:
            self.rxq += ((v >> 16) & ((1 << (8 * nout)) - 1)).to_bytes(nout, 'little')
            self.ack_pending = True
