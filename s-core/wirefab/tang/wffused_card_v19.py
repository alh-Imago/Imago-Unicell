#!/usr/bin/env python3
"""wffused_card_v19.py (ledger #2201): THE REAL HEX-N DETECTOR (build wfhex = gen_grid_v53 --ram10 --rsel 4 --scret ... + wf_hexn_adapter_v2 with power-up settings, top v9): wffused_card_v19.py (left as is) with the Hex-N layer 1 (3 detectors over 18 wires, class k = wires 4k..4k+3, threshold 25, no negative weights, hold length 1) instead of the toy bank. Class 0 -> sink 100, 1 -> 101, 2 -> the S-Core (answer 2x+1 at 127), NONE (class 15, no answer or a tie) -> reject sink 103 (stored-route slot 15). RAM: stored-route slots at 0x40 + 4*class (page 0), sink table words on page 1 (0x100 + cell), headers 0x34..0x37 as before. Words: 18 wires | 10 random bits << 18; the wires are the window and the payload is the whole word. Noise flips each wire with chance p (0, 0.10, 0.20, 0.30). The expected class of a window comes from a Python model of the bank (acc = 10 x ones in the detector's 4 wires, reach if acc >= 25, burst = min(6, acc - 25) + 1 clocks, class = the one detector with the longest burst, a tie or none = NONE); the model was checked against the real bank in simulation on 80 windows, 0 mismatches (#2201). Per word: the word must arrive intact (class 2: 2x+1) at the sink the model gives (bad = 0); it also tallies, per noise level, where words of each TRUE class landed (right / wrong / reject). Stops at the first model mismatch. Nothing is written to any flash. Run from s-core/wirefab/tang inside `nix shell nixpkgs#openocd`, bitstream wfhex loaded (SRAM only). usage: python3 wffused_card_v19.py [--n N] [--fail]  (--selftest: Python check against a model card, no hardware)"""
import os, sys, time, random, datetime
HERE = os.path.dirname(os.path.abspath(__file__)); S = os.path.join(HERE, '..', '..')
sys.path.insert(0, HERE); sys.path.insert(0, S)
IR_USER1, IR_USER2 = 0x02, 0x03
IN = 113        # S-Core input cell (class 2 goes there)
SRC, SRC2, DIN, DOUT, ANS, OUTC = 0, 2, 10, 9, 127, 16
RSNK = {0: 100, 1: 101, 2: 102, 15: 103}   # class 15 = NONE of the Hex-N layer
THR = 25; NW = 18; PL = 10
def bank_class(b):
    cnt = []
    for k in range(3):
        net = bin((b >> (4 * k)) & 0xF).count('1'); acc = min(127, PL * net)
        cnt.append(0 if acc < THR else min(6, acc - THR) + 1)
    m = max(cnt)
    return 15 if m == 0 or cnt.count(m) > 1 else cnt.index(m)
def sample(true, p, rnd):
    w = 0xF << (4 * true)
    for j in range(NW):
        if rnd.random() < p: w ^= 1 << j
    return w

NOISE = (0.0, 0.10, 0.20, 0.30)
def ent(s, port, dst, last=0, role=0): return (s << 8) | (role << 16) | (port << 18) | dst | (last << 31)

class View:
    def __init__(self, sc, ir): self.sc, self.ir, self.on = sc, ir, False
    def scan(self, width, value):
        if not self.on: self.sc.cmd('irscan %s 0x%02x' % (self.sc.tap, self.ir)); self.on = True
        return self.sc.scan(width, value)
    def close(self): pass
class PortLike:
    def __init__(self, js): self.s = js
    def write(self, b): self.s.write(b); self.s.flush()
    def read(self, n, timeout=1.0): self.s.timeout = timeout; return self.s.read(n)

def run(card, n, say, selftest=False, FAIL=False):
    rnd = random.Random(2201)
    def page(p_):
        r_ = card.ask(b"\x4f" + bytes([p_]), 2, 5.0); assert r_[0:1] == b"\x4f", r_
    card.w(0xC0, 0x1f); card.w(0xC1, 0)
    card.w(0x34, ent(SRC, 2, DIN, 1, 0)); card.w(0x35, ent(DOUT, 2, ANS, 1, 0))
    card.w(0x36, ent(OUTC, 2, ANS, 1, 0))                       # the return header of the S-Core (source 16 -> answer sink 127)
    card.w(0x37, ent(DOUT, 6, 0, 1, 0))                       # template of the search by ID (the loop puts BASE + class into its dst field)
    page(1)
    for sel, sk in RSNK.items(): card.w(IN if sel == 2 else sk, (0x100 | (0x10 + sel)) << 16)   # page 1 = 0x100 + cell: the sink of class sel holds the ID 0x10 + sel (bit 8 = valid); class 2 = the S-Core input cell 113
    page(0)
    for sel in RSNK:
        for i in range(3): card.w(0x40 + 4 * sel + i, 0)     # the stored-route slots (0x40 + 4 x class) start EMPTY: the grid learns them
    if FAIL: card.w(0x40, ent(DOUT, 2, 50, 1, 0))             # --fail: slot of class 0 holds a BAD route (cell 50 is not a sink)
    # no setup frames: the Hex-N adapter loads its three detectors at power-up
    def upload(words):
        data = b''.join(x.to_bytes(4, 'big') for x in words)
        r = card.ask(b"U" + len(words).to_bytes(2, 'big') + data, 3, 30.0); return r[0:1] == b"U" and int.from_bytes(r[1:3], 'big') == len(words)
    def readback(m):
        r = card.ask(b"Y" + m.to_bytes(2, 'big'), 1 + 4 * m, 30.0)
        if r[0:1] != b"Y": return None
        return [int.from_bytes(r[1 + 4 * i:5 + 4 * i], 'big') for i in range(m)]
    def try_ask(cmd, nb, t):
        if hasattr(card, 'p'): card.p.write(cmd); return card.p.read(nb, t)
        return card.ask(cmd, nb, t)
    def wait_rec(limit):
        # v16: the card answers A only when the loop is back in idle; an A sent while the loop runs may get no answer (v15 raised on that). Wait first, then poll with a short timeout and an empty answer is only "not yet".
        time.sleep(0.05); t1 = time.time()
        while time.time() - t1 < limit:
            r = try_ask(b"A", 10, 0.3)
            if len(r) == 10 and r[0:1] == b"A" and (r[1] & 0x60): return r
            time.sleep(0.1)
        return None
    bad = 0; tot = 0; t0 = time.time(); tl = 0.0; firsts = []; repeats = []; nfirst = 0; nsc = 0; clk_sc = []; clk_sink = []
    for p in NOISE:
        wins = [sample(i % 3, p, rnd) for i in range(n)]; words = [w | (rnd.getrandbits(10) << 18) for w in wins]
        cls = [bank_class(w) for w in wins]; want = [ANS if c == 2 else RSNK[c] for c in cls]; wantw = [((2 * words[i] + 1) & 0xFFFFFFFF) if cls[i] == 2 else words[i] for i in range(n)]
        if not upload(words): say('noise %.2f: upload failed' % p); return 1
        t1 = time.time()
        ra = card.ask(b"h" + n.to_bytes(2, 'big'), 2, 5.0)
        if ra != b"h\x00": say('noise %.2f: loop start refused %r' % (p, ra)); return 1
        rec = wait_rec(60.0); dt = time.time() - t1; tl += dt
        if rec is None: say('noise %.2f: no done report (60 s)' % p); return 1
        cnt = int.from_bytes(rec[7:9], 'big')
        if (rec[1] & 0x20) or not (rec[1] & 0x40) or cnt != n: say('noise %.2f: record done=%d bad=%d count=%d (want done, not bad, %d)  NOT OK' % (p, bool(rec[1] & 0x40), bool(rec[1] & 0x20), cnt, n)); return 1
        ys = readback(2 * n)
        if ys is None or len(ys) != 2 * n: say('noise %.2f: readback failed' % p); return 1
        right = wrong = rej = 0
        for i in range(n):
            tc = i % 3; sk = ys[n + i] & 255; via = (ys[n + i] >> 30) & 1; ok = ys[i] == wantw[i] and sk == want[i] and via == (1 if cls[i] == 2 else 0); tot += 1; nsc += via; fst = ys[n + i] >> 31; clk = (ys[n + i] >> 8) & 0xFFFF; (firsts if fst else repeats).append(clk); (clk_sc if via else clk_sink).append(clk); nfirst += fst
            if not ok: say('noise %.2f word %d (%08x, wires %03x): model sink %d; got word %08x sink %d  NOT OK' % (p, i, words[i], wins[i], want[i], ys[i], ys[n + i])); bad += 1; break
            snk = sk
            if snk == (ANS if tc == 2 else RSNK[tc]): right += 1
            elif snk == RSNK[15]: rej += 1
            else: wrong += 1
        say('noise %.2f: %d words: right stream %d, wrong stream %d, reject stream %d; loop %.1f ms (%.2f ms per word, record polled over the link)' % (p, right + wrong + rej, right, wrong, rej, 1000 * dt, 1000 * dt / n))
        if bad: break
    say('words through the S-Core: %d, clocks min %s max %s; words to a sink: %d, clocks min %s max %s' % (nsc, min(clk_sc) if clk_sc else None, max(clk_sc) if clk_sc else None, len(clk_sink), min(clk_sink) if clk_sink else None, max(clk_sink) if clk_sink else None))
    say('first arrivals (searched): %d, clocks %s; repeats (replayed): %d, clocks min %s max %s' % (len(firsts), firsts[:8], len(repeats), min(repeats) if repeats else None, max(repeats) if repeats else None))
    say('%d words, grid-side loop time %.3f s = %.2f ms per word (includes the link polling of the record; the host does NOT handle each word)' % (tot, tl, 1000 * tl / max(tot, 1)))
    say('HEX-N DETECTOR CARD RESULT %s words=%d bad=%d' % ('PASS' if not bad else 'FAIL', tot, bad))
    return 1 if bad else 0

class ModelCard:
    """selftest card: answers like the real one for U, h, A, Y (model of bank A; route memory: the first word of a class is searched, later ones replayed)"""
    def __init__(self):
        self.ram = {}; self.buf = []; self.n = 0; self.seen = set()
    def w(self, a, v):
        self.ram[a] = v
        if 0x40 <= a < 0x80 and a % 4 == 0: (self.seen.add((a - 0x40) // 4) if v else self.seen.discard((a - 0x40) // 4))
    def ask(self, cmd, n, t):
        if cmd[:1] == b"\x4f": return cmd
        if cmd[:1] == b"U":
            m = int.from_bytes(cmd[1:3], 'big'); self.buf = [int.from_bytes(cmd[3 + 4 * i:7 + 4 * i], 'big') for i in range(m)]; return b"U" + cmd[1:3]
        if cmd[:1] == b"h":
            self.n = int.from_bytes(cmd[1:3], 'big'); self.in_ = list(self.buf); self.sk = []
            for x in self.in_:
                c = bank_class(x & 0x3ffff); f = c not in self.seen; self.seen.add(c)
                sc = (c == 2); self.sk.append((f << 31) | (sc << 30) | (9500 if sc else 1870) << 8 | (127 if sc else RSNK[c]))
                if sc: self.in_[len(self.sk) - 1] = (2 * x + 1) & 0xFFFFFFFF
            return b"h\x00"
        if cmd == b"A": return b"A" + bytes([0x40, 3]) + b"\0\0\0\0" + self.n.to_bytes(2, 'big') + b"\x00"
        if cmd[:1] == b"Y":
            m = int.from_bytes(cmd[1:3], 'big'); fr = self.in_ + self.sk; return b"Y" + b"".join(x.to_bytes(4, 'big') for x in fr[:m])
class Shared:
    """one scanner (one OpenOCD) and the IR it is on"""
    def __init__(self, sc, ir=IR_USER1): self.sc, self.ir = sc, ir
    def select(self, ir):
        if ir != self.ir: self.sc.cmd('irscan %s 0x%02x' % (self.sc.tap, ir)); self.ir = ir
class View2:
    def __init__(self, shared, ir): self.sh, self.ir = shared, ir
    def scan(self, width, value): self.sh.select(self.ir); return self.sh.sc.scan(width, value)
    def close(self): pass
def main(argv, card=None):
    import jtagport_v3 as jp, wfgrid_host_v3 as v3, wfgrid_host_v1 as v1
    n = int(argv[argv.index('--n') + 1]) if '--n' in argv else 50
    log = []
    def say(s): print(s, flush=True); log.append(s)
    say('== HEX-N DETECTOR card test, %d words per noise level, %s ==' % (n, datetime.datetime.now().strftime('%Y-%m-%d %H:%M')))
    if '--selftest' in argv: rc = run(ModelCard(), n, say, True, '--fail' in argv); return rc
    import host_sc as hs, sdt_host as H, fused_image_v2 as FI
    sh = Shared(jp.FastOpenOcdScanner('jtag'))
    b = hs.Board.__new__(hs.Board); b.s = jp.JtagSerial('jtag', timeout=2, scanner=View2(sh, IR_USER1)); b.flush_input()
    v = b.version(); say('S-Core: version %d, %d slices' % (v['version'], v['S']))
    d = FI.build(1, 'vscale'); img = d['image']
    assert (d['in_base'], d['len_a'], d['out_base'], d['script'], d['outw']) == (570, 563, 4096, 256, 1), 'the build was made for IN_BASE 570, LEN_A 563, OUT_BASE 4096, SCRIPT_A 256'
    b.s.write(H.c_D(0x100, 0x1000))
    for a_ in sorted(img): b.s.write(H.c_w(a_, img[a_]))
    b.s.flush(); time.sleep(0.3)
    def far_r(a_): b.s.write(H.c_r(a_)); b.s.flush(); return H.dec_r(b._rd(4))
    sw = [far_r(d['script'] + i) for i in range(4)]
    if sw != [img[d['script'] + i] for i in range(4)]: say('S-Core image NOT read back correctly: %r' % sw); return 1
    hdr = [far_r(d['len_a'] + k) for k in (0, 2)]
    if hdr != [1, 1]: say('S-Core job header wrong: %r (want 1 word in, 1 out)' % hdr); return 1
    say('S-Core: image of %d words written and read back, job = 1 word in, 1 word out (answer 2x+1)' % len(img))
    js2 = jp.JtagSerial('jtag', timeout=2, scanner=View2(sh, IR_USER2))
    for _ in range(3):
        time.sleep(0.3); js2.reset_input_buffer(); js2.write(b'V'); js2.flush(); r = js2.read(5)
        if len(r) == 5 and r[0:1] == b'V': break
    else: say('wirefab link: no V answer after 3 flushes (got %r)' % r); return 1
    card = v3.Card(PortLike(js2)); v1.show_id(card)
    rc = run(card, n, say, False, '--fail' in argv)
    for _ in range(2): js2.reset_input_buffer(); b.s.reset_input_buffer()
    with open(os.path.join(HERE, 'wffused_card_results.txt'), 'a') as f: f.write('\n'.join(log) + '\n')
    return rc
if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
