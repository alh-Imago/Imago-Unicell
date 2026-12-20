"""wfk7_ptyproxy_v1.py (ledger #2124): makes the Kintex card look like a serial port to the unchanged wirefab suites.
It opens a pseudo-terminal, prints its name (/dev/pts/N) and carries bytes between that and the JTAG byte link (s-core/jtagport_v3.JtagSerial, OpenOCD, cable ft232).
Run it in one terminal (inside `nix shell nixpkgs#openocd`), then give the printed /dev/pts/N as the port= of any suite or of wffeat_cli (the CLI's own load step is the Tang's: skip it, the Kintex is loaded with openFPGALoader).
UNTESTED on the card.  `python3 wfk7_ptyproxy_v1.py` (card) or `python3 wfk7_ptyproxy_v1.py --selftest` (no card: loop-back model)."""
import os, sys, pty, tty, select, time
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..'))

def serve(link, stop=lambda: False, say=print):
    m, s = pty.openpty(); tty.setraw(s)
    say('PORT %s' % os.ttyname(s))
    try:
        while not stop():
            r, _, _ = select.select([m], [], [], 0.002)
            if r:
                d = os.read(m, 4096)
                if d: link.write(d)
            link.exchange()
            if link.rxq:
                n = len(link.rxq); out = bytes(link.rxq[:n]); del link.rxq[:n]; os.write(m, out)
    finally:
        os.close(m)

if __name__ == '__main__':
    if '--selftest' in sys.argv:
        import threading
        class Loop:   # bytes written come back +1
            def __init__(self): self.txq = bytearray(); self.rxq = bytearray()
            def write(self, b): self.txq += b
            def exchange(self):
                if self.txq: self.rxq += bytes((x + 1) & 255 for x in self.txq); self.txq.clear()
        got = {}; ev = threading.Event(); names = []
        t = threading.Thread(target=serve, args=(Loop(), ev.is_set, lambda x: names.append(x))); t.start()
        while not names: time.sleep(0.01)
        path = names[0].split()[1]
        try:
            fd = os.open(path, os.O_RDWR | os.O_NOCTTY); tty.setraw(fd)
            os.write(fd, bytes([1, 2, 255])); time.sleep(0.3); r = os.read(fd, 3)
        finally:
            ev.set(); t.join(); print('SELFTEST', 'PASS' if r == bytes([2, 3, 0]) else 'FAIL %r' % r)
    else:
        import jtagport_v3 as jp
        link = jp.JtagSerial('jtag', timeout=0.5)
        serve(link)
