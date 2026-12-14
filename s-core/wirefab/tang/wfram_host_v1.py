#!/usr/bin/env python3
"""wfram_host_v1.py -- ledger #1991. PC side of the RAM card test (wfram_i0.fs = LUT RAM, wfram_i1.fs = block RAM; see build_wfram_v1.sh).
  python3 wfram_host_v1.py [PORT]      V check, host words (bank edges), the six on-card patterns, then the random read/write mix (default 2,000,000 operations)
  python3 wfram_host_v1.py --selftest  no board: checks the framing against a software model of the card's protocol
Protocol (115200 8N1): 'V' -> 'V' impl 0x01 0x00 32 ; 'W' a d(4) -> 'W' ; 'R' a -> 'R' d(4) ; 'T' k -> 'T' k errs(2) bad_addr got(4) clocks(4) ; 'X' n(3) seed -> 'X' errs(4) ops(4) bad_addr got(4) exp(4) clocks(4)
Clock counts are exact (27 MHz). Result lines are appended to wfram_results.txt (keep a copy)."""
import os, sys, time, datetime
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from wfmult_host_v2 import Port

class Card:
    def __init__(self, p): self.p = p
    def ask(self, frame, n, timeout=5.0):
        self.p.write(frame); r = self.p.read(n, timeout)
        if len(r) != n: raise SystemExit("no (complete) answer to %r: got %r" % (frame[:1], r))
        return r
    def version(self):
        r = self.ask(b"V", 5); assert r[0:1] == b"V", r; return dict(impl=r[1], words=int.from_bytes(r[2:4], "big"), width=r[4])
    def w(self, a, d): assert self.ask(b"W" + bytes([a]) + d.to_bytes(4, "big"), 1) == b"W"
    def r(self, a): r = self.ask(b"R" + bytes([a]), 5); assert r[0:1] == b"R"; return int.from_bytes(r[1:], "big")
    def t(self, k):
        r = self.ask(b"T" + bytes([k]), 13); assert r[0:1] == b"T" and r[1] == k, r
        return dict(errors=int.from_bytes(r[2:4], "big"), bad_addr=r[4], got=int.from_bytes(r[5:9], "big"), clocks=int.from_bytes(r[9:13], "big"))
    def x(self, n, seed=0x11):
        r = self.ask(b"X" + n.to_bytes(3, "big") + bytes([seed]), 22, 60.0); assert r[0:1] == b"X", r
        g = lambda a, b: int.from_bytes(r[a:b], "big")
        return dict(errors=g(1, 5), ops=g(5, 9), bad_addr=r[9], got=g(10, 14), exp=g(14, 18), clocks=g(18, 22))

NAMES = ["hash", "inverted hash", "walking one", "all zero", "all one", "walking zero"]

def run(card, nx, out):
    ok = True
    def say(s): print(s); out.append(s)
    v = card.version(); say("V: impl %d (%s), %d words x %d bits" % (v["impl"], "block RAM" if v["impl"] else "LUT RAM", v["words"], v["width"]))
    bad = 0
    for a in (0, 1, 31, 32, 33, 127, 128, 255):
        card.w(a, (a * 0x01010101 ^ 0xA5C3E1F7) & 0xFFFFFFFF)
    for a in (0, 1, 31, 32, 33, 127, 128, 255):
        e = (a * 0x01010101 ^ 0xA5C3E1F7) & 0xFFFFFFFF; g = card.r(a)
        if g != e: bad += 1; say("  host read %d: got %08x expected %08x" % (a, g, e))
    say("host words (8 addresses at the bank edges): %s" % ("PASS" if not bad else "%d WRONG" % bad)); ok &= not bad
    for k in range(6):
        d = card.t(k); say("T %d %-14s errors %d clocks %d%s" % (k, NAMES[k], d["errors"], d["clocks"], "" if not d["errors"] else "  first bad address %d got %08x" % (d["bad_addr"], d["got"]))); ok &= d["errors"] == 0
    t0 = time.time(); d = card.x(nx); say("X random mix: %d operations, errors %d, clocks %d (%.2f s)%s" % (d["ops"], d["errors"], d["clocks"], time.time() - t0, "" if not d["errors"] else "  first bad address %d got %08x expected %08x" % (d["bad_addr"], d["got"], d["exp"]))); ok &= d["errors"] == 0
    say("RESULT: %s" % ("PASS" if ok else "FAIL")); return ok

class Model:
    """software card: same frames, a Python dict for the RAM (for --selftest)"""
    def __init__(self): self.m = [0] * 256; self.buf = b""; self.out = b""
    def write(self, b):
        self.buf += b; c = self.buf[:1]; need = {b"V": 1, b"W": 6, b"R": 2, b"T": 2, b"X": 5}.get(c, 1)
        if len(self.buf) < need: return
        f, self.buf = self.buf[:need], self.buf[need:]
        if c == b"V": self.out += b"V" + bytes([0, 1, 0, 32])
        elif c == b"W": self.m[f[1]] = int.from_bytes(f[2:6], "big"); self.out += b"W"
        elif c == b"R": self.out += b"R" + self.m[f[1]].to_bytes(4, "big")
        elif c == b"T": self.out += b"T" + bytes([f[1]]) + b"\0\0\0" + b"\0" * 8
        elif c == b"X": n = int.from_bytes(f[1:4], "big"); self.out += b"X" + b"\0" * 4 + (n // 2).to_bytes(4, "big") + b"\0" * 13
    def read(self, n, timeout): r, self.out = self.out[:n], self.out[n:]; return r

def main():
    a = sys.argv[1:]
    if "--selftest" in a:
        out = []; ok = run(Card(Model()), 1000, out); print("selftest:", "PASS" if ok else "FAIL"); sys.exit(0 if ok else 1)
    port = Port(a[0] if a else "/dev/ttyUSB1"); out = ["# %s" % datetime.datetime.now().isoformat(timespec="seconds")]
    nx = 2000000; ok = run(Card(port), nx, out)
    with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "wfram_results.txt"), "a") as f: f.write("\n".join(out) + "\n")
    sys.exit(0 if ok else 1)
if __name__ == "__main__": main()
