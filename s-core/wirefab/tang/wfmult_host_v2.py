#!/usr/bin/env python3
"""wfmult_host_v2.py -- ledger #1988: wfmult_host.py (left as proven) plus the build id: the card (a gen_tang_v2 build) answers 'I' with its name, date, type, bits and cells; printed first, and `--id` prints only that. A v1 bitstream does not answer 'I' (the host says so and goes on). The text below is v1's.
wfmult_host.py -- ledger #1982. PC side of the wirefab multiplier test on the Tang Nano 20K (bitstream wfmultN.fs, N = 4 or 8; see README.md).
  python3 wfmult_host.py [PORT] [--mhz 27] [--quick]   V check, 40 single products (both sink modes), then the exhaustive test ON THE CARD (every x with every y), without and with a stalling sink
  python3 wfmult_host.py --selftest                    no board: checks the framing against a small software model of the card's protocol
Serial protocol (115200 8N1):
  'V'            -> 'V' n ncells NB
  'M' x y mode   -> 'P' status prod(2) setup_clk(2) data_clk(2)    status bit0 all headers locked, bit1 sink done, bit2 leftover state in a cell, bit3 product wrong (the card checks x*y itself); mode bit0 = sink stalls, bits 2:1 = stall rate (0 every clock, 1 every 2, 2 every 4, 3 every 16)
  'T' mode xmax  -> 'E' ntest(4) errors(4) bad_x bad_y bad_got(2) clocks(4)     every x in 0..xmax with every y, in hardware; clocks counted on the card
Clock counts are exact (27 MHz = 37.04 ns a clock). Results go to wfmult_results.txt and wfmult_results.json (keep a copy of both)."""
import json, os, sys, time, random, datetime
HERE = os.path.dirname(os.path.abspath(__file__))

class Port:
    def __init__(self, path):
        try:
            import serial
            self.s = serial.Serial(path, 115200, timeout=0.05)
        except ImportError:
            import termios, tty
            self.fd = os.open(path, os.O_RDWR | os.O_NOCTTY); tty.setraw(self.fd)
            a = termios.tcgetattr(self.fd); a[4] = a[5] = termios.B115200; a[2] |= termios.CLOCAL | termios.CREAD
            termios.tcsetattr(self.fd, termios.TCSANOW, a); self.s = None
    def write(self, b):
        if self.s: self.s.write(b); self.s.flush()
        else: os.write(self.fd, b)
    def read(self, n, timeout):
        out, end = b"", time.time() + timeout
        while len(out) < n and time.time() < end:
            if self.s: out += self.s.read(n - len(out))
            else:
                import select
                r, _, _ = select.select([self.fd], [], [], 0.05)
                if r: out += os.read(self.fd, n - len(out))
        return out

class Card:
    def __init__(self, port): self.p = port; self.nb = 1
    def ask(self, frame, n, timeout=5.0):
        self.p.write(frame); r = self.p.read(n, timeout)
        if len(r) != n: raise SystemExit("no (complete) answer to %r: got %r" % (frame[:1], r))
        return r
    def ident(self):
        self.p.write(b"I"); r = self.p.read(25, 1.5)
        if len(r) != 25 or r[0:1] != b"I": return None
        nm = r[1:17].rstrip(b"\0").decode("ascii", "replace"); d = int.from_bytes(r[17:21], "big")
        return dict(name=nm, date=("%04d-%02d-%02d" % (d // 10000, d // 100 % 100, d % 100)) if d else "none", type={1: "pure multiplier"}.get(r[21], "type %d" % r[21]), bits=r[22], cells=r[23], NB=r[24])
    def version(self):
        r = self.ask(b"V", 4); assert r[0:1] == b"V", r; self.nb = (r[1] + 7) // 8; return r[1], r[2], r[3]
    def mul(self, x, y, mode=0):
        nb = self.nb; r = self.ask(b"M" + x.to_bytes(nb, "big") + y.to_bytes(nb, "big") + bytes([mode]), 6 + 2 * nb); assert r[0:1] == b"P", r
        e = 2 + 2 * nb
        return dict(status=r[1], prod=int.from_bytes(r[2:e], "big"), setup=int.from_bytes(r[e:e + 2], "big"), data=int.from_bytes(r[e + 2:e + 4], "big"))
    def test(self, mode, xmax, timeout=60.0):
        nb = self.nb; r = self.ask(b"T" + bytes([mode]) + xmax.to_bytes(nb, "big"), 13 + 4 * nb, timeout); assert r[0:1] == b"E", r
        a = 9; b = a + nb; c = b + nb; d = c + 2 * nb
        return dict(ntest=int.from_bytes(r[1:5], "big"), errors=int.from_bytes(r[5:9], "big"), bad_x=int.from_bytes(r[a:b], "big"), bad_y=int.from_bytes(r[b:c], "big"), bad_got=int.from_bytes(r[c:d], "big"), clocks=int.from_bytes(r[d:d + 4], "big"))

def run(card, mhz, quick):
    L = []; res = {"date": datetime.datetime.now().isoformat(timespec="seconds"), "mhz": mhz}
    n, ncell, nb = card.version(); res.update(n=n, cells=ncell, NB=nb); mx = (1 << n) - 1
    ident = card.ident(); res["id"] = ident
    L.append("card: %d x %d multiplier, %d cells, NB=%d" % (n, n, ncell, nb))
    L.append(("build on the card: %s, built %s, %s, %d bits, %d cells" % (ident["name"], ident["date"], ident["type"], ident["bits"], ident["cells"])) if ident else "build on the card: no id (a build from before gen_tang_v2: it does not answer I)")
    rnd = random.Random(1); bad = 0; pairs = [(0, 0), (1, 1), (mx, mx), (mx, 1), (1, mx), (mx, 2), (2, mx), (1 << (n - 1), 1 << (n - 1)), (1 << (n - 1), mx), (mx, (1 << (n - 1)) - 1)] + [(rnd.randint(0, mx), rnd.randint(0, mx)) for _ in range(30)]
    first = None
    for i, (x, y) in enumerate(pairs):
        r = card.mul(x, y, i & 1)
        if r["status"] != 3 or r["prod"] != x * y: bad += 1; L.append("  M x=%d y=%d mode=%d: status=%d prod=%d expect %d" % (x, y, i & 1, r["status"], r["prod"], x * y))
        first = first or r
    L.append("%d single products: %d wrong; one product: setup %d clocks, data %d clocks (%.2f us for the multiply once the paths are set)" % (len(pairs), bad, first["setup"], first["data"], first["data"] * 1000.0 / mhz / 1000))
    res["single_wrong"] = bad; res["setup_clk"] = first["setup"]; res["data_clk"] = first["data"]; res["tests"] = {}
    # n <= 8: every x with every y. n > 8: x = i*4099, y = j*31 (low n bits) for i in 0..xmax, j in 0..1023, a spread, not every pair (4 billion pairs)
    ycnt = (1 << n) if n <= 8 else 1024; xmax = (15 if quick else mx) if n <= 8 else (7 if quick else 63)
    for mode in (0, 1):
        t = card.test(mode, xmax, 300.0); secs = t["clocks"] / (mhz * 1e6); res["tests"]["stall" if mode else "plain"] = t
        L.append(("exhaustive" if n <= 8 else "spread (%d x values, 1024 y values)" % (xmax + 1)) + " on the card, sink %s: %d products, %d errors%s, %d clocks = %.3f s (%.0f products a second, %.1f clocks a product)" % ("stalling every other clock" if mode else "always ready", t["ntest"], t["errors"], (" (first bad x=%d y=%d got %d)" % (t["bad_x"], t["bad_y"], t["bad_got"])) if t["errors"] else "", t["clocks"], secs, t["ntest"] / secs, t["clocks"] / float(t["ntest"])))
    for mode, nm in ((3, "stall every 2 clocks"), (5, "stall every 4 clocks"), (7, "stall every 16 clocks")):
        xm = (31 if not quick else 7) if n <= 8 else (7 if not quick else 1); t = card.test(mode, xm, 120.0); res["tests"][nm] = t
        L.append("diagnostic (x 0..%d, y spread), sink %s: %d products, %d errors%s, %.1f clocks a product" % (xm, nm, t["ntest"], t["errors"], (" (first bad x=%d y=%d got %d)" % (t["bad_x"], t["bad_y"], t["bad_got"])) if t["errors"] else "", t["clocks"] / float(t["ntest"])))
    ok = bad == 0 and all(t["errors"] == 0 for t in res["tests"].values())
    L.append("RESULT: %s" % ("PASS" if ok else "FAIL")); res["pass"] = ok
    return L, res

class Fake:
    """software model of the card's protocol (selftest only)"""
    def __init__(self, n): self.n = n; self.nb = (n + 7) // 8; self.buf = b""; self.rx = b""
    def write(self, b): self.rx += b; self._go()
    def _go(self):
        n = self.n; mx = (1 << n) - 1
        while self.rx:
            c = self.rx[:1]
            nb = self.nb
            if c == b"I": self.buf += b"I" + b"selftest".ljust(16, b"\0") + (20261214).to_bytes(4, "big") + bytes([1, n, n + 2, 0]); self.rx = self.rx[1:]
            elif c == b"V": self.buf += b"V" + bytes([n, n + 2, 0]); self.rx = self.rx[1:]
            elif c == b"M" and len(self.rx) >= 2 + 2 * nb: x = int.from_bytes(self.rx[1:1 + nb], "big"); y = int.from_bytes(self.rx[1 + nb:1 + 2 * nb], "big"); self.buf += b"P" + bytes([3]) + (x * y).to_bytes(2 * nb, "big") + (49).to_bytes(2, "big") + (45).to_bytes(2, "big"); self.rx = self.rx[2 + 2 * nb:]
            elif c == b"T" and len(self.rx) >= 2 + nb: xm = int.from_bytes(self.rx[2:2 + nb], "big"); nt = (xm + 1) * ((mx + 1) if n <= 8 else 1024); self.buf += b"E" + nt.to_bytes(4, "big") + bytes(4) + bytes(nb) + bytes(nb) + bytes(2 * nb) + (nt * 105).to_bytes(4, "big"); self.rx = self.rx[2 + nb:]
            else: break
    def read(self, n, timeout): r, self.buf = self.buf[:n], self.buf[n:]; return r

def main():
    a = sys.argv[1:]
    mhz = float(a[a.index("--mhz") + 1]) if "--mhz" in a else 27.0; quick = "--quick" in a
    if "--id" in a:
        pth = next((x for x in a if x.startswith("/dev/")), None) or (sorted(__import__("glob").glob("/dev/ttyUSB*")) or [None])[-1]
        if pth is None: raise SystemExit("no serial port found: give it as an argument")
        i = Card(Port(pth)).ident(); print(("%s  built %s  %s  %d bits  %d cells" % (i["name"], i["date"], i["type"], i["bits"], i["cells"])) if i else "no id: not a gen_tang_v2 build, or no answer"); return
    if "--selftest" in a:
        for n in (4, 8, 16):
            L, res = run(Card(Fake(n)), mhz, False); print("\n".join(L)); assert res["pass"]
        print("selftest ok"); return
    path = next((x for x in a if not x.startswith("--") and x != str(mhz) and not x.replace(".", "").isdigit()), None)
    if path is None:
        import glob; c = sorted(glob.glob("/dev/ttyUSB*")); path = c[-1] if c else None
    if path is None: raise SystemExit("no serial port found: give it as an argument")
    L, res = run(Card(Port(path)), mhz, quick); print("\n".join(L))
    open(os.path.join(HERE, "wfmult_results.txt"), "w").write("\n".join(L) + "\n"); json.dump(res, open(os.path.join(HERE, "wfmult_results.json"), "w"), indent=1)
if __name__ == "__main__": main()
