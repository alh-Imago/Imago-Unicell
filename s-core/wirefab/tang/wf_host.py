#!/usr/bin/env python3
"""wf_host.py - talk to the wf_top_bram design on the Tang Nano 20K over its USB serial port.

  python3 wf_host.py ping
  python3 wf_host.py run --a 0x1234 --b 7 --c 99 --op1 add --op2 xor [--order 0,1,2,3,4]
  python3 wf_host.py selftest -n 50 [--shuffle]       random words and ops, answers checked here
  python3 wf_host.py read 0x40 5                      dump RAM bytes

Port: --port /dev/ttyUSB1 (default). Standard library only. See wf_top_bram.v for the RAM map.
Words are 32-bit; the fabric works on 33 bits (the extra bit is the carry out of an adder)."""
import argparse, os, random, sys, termios, time

MASK = (1 << 33) - 1
TT = {"xor": (0x3C, 0x00), "add": (0x96, 0xE8)}     # output table, next-state table
HEADERS = ["A->F1.a", "B->F1.b", "F1->F2.a", "C->F2.b", "F2->S"]

class Dev:
    def __init__(self, port, timeout=3.0):
        self.fd = os.open(port, os.O_RDWR | os.O_NOCTTY)
        a = termios.tcgetattr(self.fd)
        a[0] = 0; a[1] = 0; a[3] = 0
        a[2] = termios.CS8 | termios.CREAD | termios.CLOCAL
        a[4] = a[5] = termios.B115200
        a[6][termios.VMIN] = 0; a[6][termios.VTIME] = 1
        termios.tcsetattr(self.fd, termios.TCSANOW, a)
        self.timeout = timeout
        termios.tcflush(self.fd, termios.TCIOFLUSH)
        self.drain()
    def drain(self, quiet=0.4):
        """Throw away anything the board is still sending (text from a design that was running before)."""
        n = 0; last = time.time()
        while time.time() - last < quiet:
            b = os.read(self.fd, 256)
            if b: n += len(b); last = time.time()
        return n
    def send(self, data):
        os.write(self.fd, bytes(data))
    def recv(self, n):
        out = b""; end = time.time() + self.timeout
        while len(out) < n and time.time() < end:
            out += os.read(self.fd, n - len(out))
        if len(out) < n:
            raise RuntimeError("no answer: got %d of %d bytes (%r); is the wf_top_bram bitstream loaded, and is this the right port?" % (len(out), n, out))
        return out
    def ping(self):
        self.drain(0.2); self.send(b"P")
        try: return self.recv(1) == b"P"
        except RuntimeError: return False
    def write(self, addr, data):
        for i in range(0, len(data), 255):                  # chunks of up to 255 bytes
            c = bytes(data[i:i + 255]); self.send(b"W" + bytes([addr + i, len(c)]) + c)
            if self.recv(1) != b".": raise RuntimeError("write not acknowledged")
    def read(self, addr, n):
        self.send(b"R" + bytes([addr, n])); return self.recv(n)
    def go(self):
        self.send(b"G"); r = self.recv(2)
        if r[0:1] != b"G": raise RuntimeError("bad reply to G: %r" % r)
        return r[1]

def word(w): return bytes([w & 255, (w >> 8) & 255, (w >> 16) & 255, (w >> 24) & 255, (w >> 32) & 1])
def expected(a, b, c, op1, op2):
    r1 = (a + b) & MASK if op1 == "add" else a ^ b
    return (r1 + c) & MASK if op2 == "add" else r1 ^ c

def do_run(dev, a, b, c, op1, op2, order):
    script = bytes(order) + bytes([7]) if len(order) < 16 else bytes(order[:16])
    dev.write(0x00, script)
    dev.write(0x10, bytes(TT[op1] + TT[op2]))
    dev.write(0x20, word(a)); dev.write(0x28, word(b)); dev.write(0x30, word(c))
    st = dev.go()
    r = dev.read(0x40, 5); got = r[0] | r[1] << 8 | r[2] << 16 | r[3] << 24 | (r[4] & 1) << 32
    t = dev.read(0x4A, 4)
    return st, got, t[0] | t[1] << 8, t[2] | t[3] << 8

def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--port", default="/dev/ttyUSB1")
    sub = p.add_subparsers(dest="cmd", required=True)
    sub.add_parser("ping")
    r = sub.add_parser("run")
    for n in "abc": r.add_argument("--" + n, type=lambda s: int(s, 0), default=0)
    r.add_argument("--op1", choices=TT, default="add"); r.add_argument("--op2", choices=TT, default="xor")
    r.add_argument("--order", default="0,1,2,3,4", help="header launch order, e.g. 3,1,0,2,4 (0 A->F1.a, 1 B->F1.b, 2 F1->F2.a, 3 C->F2.b, 4 F2->S)")
    s = sub.add_parser("selftest"); s.add_argument("-n", type=int, default=20); s.add_argument("--shuffle", action="store_true"); s.add_argument("--layout", type=int, choices=(0, 1), help="with --shuffle: draw only orders known to work for this layout (orders/good_layout<L>.txt)"); s.add_argument("--seed", type=int)
    sub.add_parser("ramtest", help="write and read back patterns in the RAM (no fabric involved)")
    d = sub.add_parser("read"); d.add_argument("addr", type=lambda s: int(s, 0)); d.add_argument("n", type=lambda s: int(s, 0))
    x = p.parse_args()
    dev = Dev(x.port)
    if x.cmd == "ping":
        ok = dev.ping(); print("pong" if ok else "no pong"); return 0 if ok else 1
    if x.cmd == "ramtest":
        if not dev.ping(): print("no pong: nothing answering on", x.port); return 1
        bad = 0
        for name, pat in (("count up", bytes(range(255))), ("count down", bytes(255 - i for i in range(255))), ("55/AA", bytes([0x55, 0xAA] * 127) + b"\x55")):
            dev.write(0, pat); back = dev.read(0, 255)
            diff = [i for i in range(255) if back[i] != pat[i]]
            dup = sum(1 for i in diff if i > 0 and back[i] == back[i - 1])
            print("%-10s %s" % (name, "OK" if not diff else "%d of 255 bytes wrong (first at %d: wrote %02X read %02X); %d of them equal the byte before" % (len(diff), diff[0], pat[diff[0]], back[diff[0]], dup)))
            bad += bool(diff)
        one = bytes(dev.read(i, 1)[0] for i in range(16)); want = pat[:16]     # pat = last pattern written (55/AA)
        print("one-byte reads of 0..15: %s  %s" % ("OK" if one == want else "WRONG", " ".join("%02X" % v for v in one)))
        bad += one != want
        return 1 if bad else 0
    if x.cmd == "read":
        print(" ".join("%02X" % v for v in dev.read(x.addr, x.n))); return 0
    if x.cmd == "run":
        order = [int(v) for v in x.order.split(",")]
        st, got, ts, td = do_run(dev, x.a, x.b, x.c, x.op1, x.op2, order)
        ex = expected(x.a, x.b, x.c, x.op1, x.op2)
        print("status %s  setup %d clocks  data %d clocks" % (format(st, "03b"), ts, td))
        print("(A %s B) %s C: fabric %#x, expected %#x -> %s" % (x.op1, x.op2, got, ex, "OK" if got == ex and st & 3 == 3 else "MISMATCH"))
        return 0 if got == ex and st & 3 == 3 else 1
    if x.cmd == "selftest":
        rnd = random.Random(x.seed); bad = 0
        good = []
        if x.layout is not None:
            gf = os.path.join(os.path.dirname(os.path.abspath(__file__)), "orders", "good_layout%d.txt" % x.layout)
            good = open(gf).read().split()
            if not good: sys.exit("no orders in " + gf)
            print("layout %d: drawing from %d known-good header orders" % (x.layout, len(good)))
        for i in range(x.n):
            a, b, c = (rnd.getrandbits(32) for _ in range(3)); op1, op2 = rnd.choice(list(TT)), rnd.choice(list(TT))
            order = list(range(5))
            if x.shuffle and x.layout is not None: order = [int(ch) for ch in rnd.choice(good)]
            elif x.shuffle: rnd.shuffle(order)
            st, got, ts, td = do_run(dev, a, b, c, op1, op2, order); ex = expected(a, b, c, op1, op2)
            ok = got == ex and st & 3 == 3 and not st & 4; bad += not ok
            print("%3d %s order %s ops %s/%s status %s s%d d%d %s" % (i, "OK  " if ok else "FAIL", "".join(map(str, order)), op1, op2, format(st, "03b"), ts, td, "" if ok else "got %#x expected %#x" % (got, ex)))
        print("%d runs, %d failed" % (x.n, bad)); return 1 if bad else 0

if __name__ == "__main__":
    sys.exit(main())
