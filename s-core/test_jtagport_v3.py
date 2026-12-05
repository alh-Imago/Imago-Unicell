"""test_jtagport_v3.py (ledger #1839): jtagport_v3 must behave exactly like jtagport_v2.
Checks: (1) the drscan text of v3's scan is byte for byte the text of OpenOcdScanner.scan for random widths and values, and the value it returns is the same; (2) the same with a 64-bit field setting: the text splits the value correctly and a reply is put back together to the same number; (3) JtagSerial v3 and v2 on the link model (test_jtagport_v2.LinkModel) at windows 32, 64, 128, 255: same bytes back, same number of scans, same errors; (4) the wrong-marker and too-long-window errors; (5) a reply with the wrong number of fields is an error."""
import os, sys, random
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import jtagport as JP, jtagport_v2 as J2, jtagport_v3 as J3
import test_jtagport_v2 as T2

def fake(cls, reply_fn):
    s = cls.__new__(cls); s.tap = 'xc7.tap'; s.log = []
    def cmd(c): s.log.append(c); return reply_fn(c)
    s.cmd = cmd; return s

def main():
    bad = 0
    def check(name, cond, extra=''):
        nonlocal bad
        print('%-92s %s %s' % (name, 'ok' if cond else 'FAIL', extra)); bad += (not cond)
    r = random.Random(11)
    # (1) same text and same result as the original scan, field 32
    same = True; n = 0
    for width in (16, 31, 32, 33, 63, 64, 65, 272, 1040, 2056, 1000, 1001):
        for _ in range(40):
            v = r.getrandbits(width)
            toks = []
            full, tail = divmod(width, 32)
            for i in range(full): toks.append('%x' % r.getrandbits(32))
            if tail: toks.append('%x' % r.getrandbits(tail))
            reply = ' '.join(toks)
            a = fake(JP.OpenOcdScanner, lambda c: reply); b = fake(J3.FastOpenOcdScanner, lambda c: reply)
            ra = a.scan(width, v); rb = b.scan(width, v)
            same &= (a.log == b.log and ra == rb); n += 1
    check('field 32: drscan text and returned value equal OpenOcdScanner.scan (%d random scans)' % n, same)
    # (2) field 64
    class S64(J3.FastOpenOcdScanner): FIELD = 64
    ok = True
    for width in (16, 63, 64, 65, 128, 200, 1040):
        for _ in range(30):
            v = r.getrandbits(width)
            def rep(c):
                fl = c.split()[2:]; return ' '.join(fl[1::2])
            s = fake(S64, rep); got = s.scan(width, v)
            fl = s.log[0].split()[2:]; widths = [int(x) for x in fl[0::2]]
            rebuilt = 0; sh = 0
            for w, t in zip(widths, fl[1::2]): rebuilt |= int(t, 16) << sh; sh += w
            ok &= (sum(widths) == width and max(widths) <= 64 and rebuilt == v and got == v)
    check('field 64: fields add up to the width, none wider than 64, value splits and returns intact', ok)
    # (3) JtagSerial v3 against v2 on the link model
    for k in (32, 64, 128, 255):
        comp = lambda b: [b ^ 0xFF]
        data = bytes(r.randrange(256) for _ in range(3000))
        res = []
        for J in (J2, J3):
            m = T2.LinkModel(comp, rx_fifo=512 if k <= 64 else 1024 if k <= 128 else 2048, k=k)
            s = J.JtagSerial(scanner=m, timeout=2, k=k)
            for i in range(0, len(data), 37): s.write(data[i:i + 37])
            got = s.read(len(data)); s.flush(); res.append((got, m.scans, s.scans))
        check('(K=%d) v3 and v2 give the same 3000 bytes back with the same scan counts' % k, res[0] == res[1] and res[1][0] == bytes(b ^ 0xFF for b in data), '%d scans' % res[1][1])
        outs = []
        for J in (J2, J3):
            m = T2.LinkModel(lambda b: [0x11] * 8 if b == 0x56 else [], k=k, rx_fifo=512 if k <= 64 else 1024 if k <= 128 else 2048); s = J.JtagSerial(scanner=m, timeout=2, k=k)
            s.write(b'\x56'); s.flush(); a = s.read(8); b = s.read(8); outs.append((a, b))
        check('(K=%d) an 8-byte reply and a timeout read match v2' % k, outs[0] == outs[1] and outs[1][0] == bytes([0x11] * 8))
    # (4) errors
    for J in (J2, J3):
        try: J.JtagSerial(scanner=T2.LinkModel(lambda b: [b], marker_bug=True), timeout=2); e = None
        except J.LinkError as x: e = str(x)
        except Exception as x: e = 'other ' + repr(x)
        if J is J2: e2 = e
    check('wrong marker: both raise LinkError with the same text', e2 is not None and e == e2 and 'marker' in e, (e or '')[:50])
    class Long:
        K = 32; W = 272
        def scan(self, w, v): return 0x5000 | 33
    try: J3.JtagSerial(scanner=Long(), timeout=2); e = None
    except J3.LinkError as x: e = str(x)
    check('a reply claiming more bytes than the window is a LinkError', e is not None and 'window' in e, (e or '')[:40])
    # (5) wrong number of fields
    s = fake(J3.FastOpenOcdScanner, lambda c: '1 2')
    try: s.scan(272, 5); e = None
    except J3.LinkError as x: e = str(x)
    check('a reply with the wrong number of fields is a LinkError', e is not None and 'drscan' in e)
    # (6) the setting
    check('default field is 32', J3.FIELD == 32 and J3.FastOpenOcdScanner.FIELD == 32)
    print('\n%s' % ('ALL OK' if not bad else '%d FAILED' % bad)); return bad

if __name__ == '__main__': sys.exit(1 if main() else 0)
