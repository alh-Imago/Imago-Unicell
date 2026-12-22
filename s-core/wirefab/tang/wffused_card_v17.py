#!/usr/bin/env python3
"""wffused_card_v17.py (ledger #2191): ROUTE MEMORY on the card (build wfmem = gen_grid_v51 --loopclk --rmem 0x10 + wf_det_adapter_v4, top v8): the host writes NO routes: only the search template (RAM 0x37), the sink IDs (0x10 + class in the sink table words) and empty slots; the grid learns each class route on its first arrival. Per word the frame n+i has the FIRST bit (31), the clocks (23:8) and the sink cell (7:0); the script checks word and sink against the model, and prints the clocks of first arrivals and repeats. --fail: the slot of class 0 starts with a BAD route (to cell 50), the first class-0 word must still arrive (cleared, searched). Was wffused_card_v17.py (ledger #2184: v15 with the record poll fixed: a silent card is "not yet" (wait 50 ms, then poll with a 0.3 s timeout, up to 60 s) instead of an abort; the diagnostic #2183 showed the loop itself works on the card for 1, 2, 4 and 8 words when A is asked 0.5 s after h. Was wffused_card_v15.py (ledger #2182, left as is) : STEP 2, second form: the GRID-SIDE STREAM LOOP on the card (build wfloop = gen_grid_v49 --loop 0 + wf_det_adapter_v3, top v7). N words per noise level are uploaded (U), ONE command h N makes the grid itself take each word from the shared buffer, run it through the detector, route it to the sink of its class and record word + sink cell; the host then reads the record (A) and the frames (Y 2N) and checks every word against the Python model. Was wffused_card_v17.py (ledger #2177, left as is; its text follows).\n: STEP 2 of the detector-in-front plan, first form: a STREAM of data words SORTED by the detector on the card. Same build as #2174 (wfdetrt, wf_det_adapter_v2 loaded with bank A: nothing new to build). Was wffused_card_v17.py (ledger #2175/#2176, left as is). v14 FIXES THE TIMING of v13: v13 waited a fixed 0.3 s before reading each record (about 300 of its 320 ms per word); v14 polls the record at once (a short sleep of 2 ms between polls), so the time per word is the real host cost of one word (still the serial link plus the host, not the fabric alone). The checks are unchanged: a stale record from the previous word would show up as a wrong word or sink (bad > 0), so a wrong fast read cannot pass. Was wffused_card_v12.py (left as is).
Here the data word IS the payload: each word is (16 random bits << 12) | the 12 coded wires (bits 31:28 = 0, the window type), it goes into the detector input AND is the word that is delivered, so every word of the stream ends up at the sink of its class: class 0, 1, 2 to sinks 100, 101, 102 and NONE to the reject sink 103. The host still runs one window at a time (one decision per window, the same commands as v11 and v12); the words come at four noise levels (0.00, 0.10, 0.20, 0.30 = the probability that a wire of the true pattern is flipped), N words per level (--n N, default 50, true classes in turn 0, 1, 2).
It checks, per word: the word arrived intact at the sink of the class the Python MODEL of the same counted bank gives (must always be so: bad = 0), and it tallies where the word LANDED against its TRUE class, per noise level: right sink, wrong sink, reject sink. That is the question "does noisy data land in the right stream": the fraction right should follow the model table of wfdet_teach_v1.py (about 100 % clean, 99 % at 0.10, 90 % at 0.20, 69 % at 0.30, and the rest rejected or in a wrong stream). Also the wall-clock time per word and words per second (dominated by the host link, one window = several serial exchanges; not a measure of the fabric).
Stops at the first model mismatch. Nothing is written to any flash. Run from s-core/wirefab/tang inside `nix shell nixpkgs#openocd`, bitstream wfloop already loaded (ephemeral, SRAM only) (SRAM only). usage: python3 wffused_card_v17.py [--n N]   (--selftest: Python check against a model card, no hardware)"""
import os, sys, time, random, datetime
HERE = os.path.dirname(os.path.abspath(__file__)); S = os.path.join(HERE, '..', '..')
sys.path.insert(0, HERE); sys.path.insert(0, S)
IR_USER2 = 0x03
SRC, SRC2, DIN, DOUT, ANS = 0, 2, 10, 9, 127
RSNK = {0: 100, 1: 101, 2: 102, 3: 103}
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
    import wfdet_teach_v1 as DT, wfdet_teach_v2 as D2
    rnd = random.Random(2182); wp, wn, thr = D2.bank(D2.PAT_A, 2170)
    card.w(0xC0, 0x1f); card.w(0xC1, 0)
    card.w(0x34, ent(SRC, 2, DIN, 1, 0)); card.w(0x35, ent(DOUT, 2, ANS, 1, 0))
    card.w(0x37, ent(DOUT, 6, 0, 1, 0))                       # template of the search by ID (the loop puts BASE + class into its dst field)
    for sel, sk in RSNK.items():
        card.w(0x40 + sk, (0x100 | (0x10 + sel)) << 16)       # the sink of class sel holds the ID 0x10 + sel (bit 8 = valid)
        for i in range(3): card.w(0x20 + 4 * sel + i, 0)     # the stored-route slots start EMPTY: the grid learns them
    if FAIL: card.w(0x20, ent(DOUT, 2, 50, 1, 0))             # --fail: slot of class 0 holds a BAD route (cell 50 is not a sink)
    # setup frames of the run-time bank are NOT needed: the adapter v3 build keeps bank A as its reset default (same as #2176/#2178)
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
    bad = 0; tot = 0; t0 = time.time(); tl = 0.0; firsts = []; repeats = []; nfirst = 0
    for p in NOISE:
        wins = [D2.sample(D2.PAT_A, i % 3, p, rnd) for i in range(n)]; words = [D2.window_word(w, rnd) for w in wins]
        want = [RSNK[DT.classify(w, wp, wn, thr)[0]] for w in wins]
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
            tc = i % 3; sk = ys[n + i] & 255; ok = ys[i] == words[i] and sk == want[i]; tot += 1; fst = ys[n + i] >> 31; clk = (ys[n + i] >> 8) & 0xFFFF; (firsts if fst else repeats).append(clk); nfirst += fst
            if not ok: say('noise %.2f word %d (%08x, wires %03x): model sink %d; got word %08x sink %d  NOT OK' % (p, i, words[i], wins[i], want[i], ys[i], ys[n + i])); bad += 1; break
            snk = sk
            if snk == RSNK[tc]: right += 1
            elif snk == RSNK[3]: rej += 1
            else: wrong += 1
        say('noise %.2f: %d words: right stream %d, wrong stream %d, reject stream %d; loop %.1f ms (%.2f ms per word, record polled over the link)' % (p, right + wrong + rej, right, wrong, rej, 1000 * dt, 1000 * dt / n))
        if bad: break
    say('first arrivals (searched): %d, clocks %s; repeats (replayed): %d, clocks min %s max %s' % (len(firsts), firsts[:8], len(repeats), min(repeats) if repeats else None, max(repeats) if repeats else None))
    say('%d words, grid-side loop time %.3f s = %.2f ms per word (includes the link polling of the record; the host does NOT handle each word)' % (tot, tl, 1000 * tl / max(tot, 1)))
    say('ROUTE MEMORY CARD RESULT %s words=%d bad=%d' % ('PASS' if not bad else 'FAIL', tot, bad))
    return 1 if bad else 0

class ModelCard:
    """selftest card: answers like the real one for U, h, A, Y (model of bank A; route memory: the first word of a class is searched, later ones replayed)"""
    def __init__(self):
        import wfdet_teach_v1 as DT, wfdet_teach_v2 as D2
        self.DT = DT; self.bank = D2.bank(D2.PAT_A, 2170); self.ram = {}; self.buf = []; self.n = 0; self.seen = set()
    def w(self, a, v):
        self.ram[a] = v
        if 0x20 <= a < 0x30 and a % 4 == 0: (self.seen.add(a // 4 - 8) if v else self.seen.discard(a // 4 - 8))
    def ask(self, cmd, n, t):
        if cmd[:1] == b"U":
            m = int.from_bytes(cmd[1:3], 'big'); self.buf = [int.from_bytes(cmd[3 + 4 * i:7 + 4 * i], 'big') for i in range(m)]; return b"U" + cmd[1:3]
        if cmd[:1] == b"h":
            self.n = int.from_bytes(cmd[1:3], 'big'); self.in_ = list(self.buf); self.sk = []
            for x in self.in_:
                c = self.DT.classify(x & 0xfff, *self.bank)[0]; f = c not in self.seen; self.seen.add(c)
                self.sk.append((f << 31) | ((1870 if not f else 1873) << 8) | (100 + c))
            return b"h\x00"
        if cmd == b"A": return b"A" + bytes([0x40, 3]) + b"\0\0\0\0" + self.n.to_bytes(2, 'big') + b"\x00"
        if cmd[:1] == b"Y":
            m = int.from_bytes(cmd[1:3], 'big'); fr = self.in_ + self.sk; return b"Y" + b"".join(x.to_bytes(4, 'big') for x in fr[:m])
def main(argv, card=None):
    import jtagport_v3 as jp, wfgrid_host_v3 as v3, wfgrid_host_v1 as v1
    n = int(argv[argv.index('--n') + 1]) if '--n' in argv else 50
    log = []
    def say(s): print(s, flush=True); log.append(s)
    say('== DETECTOR STREAM LOOP card test, %d words per noise level, %s ==' % (n, datetime.datetime.now().strftime('%Y-%m-%d %H:%M')))
    if '--selftest' in argv: rc = run(ModelCard(), n, say, True, '--fail' in argv); return rc
    sc = jp.FastOpenOcdScanner('jtag'); js2 = jp.JtagSerial('jtag', timeout=2, scanner=View(sc, IR_USER2))
    for _ in range(3):
        time.sleep(0.3); js2.reset_input_buffer(); js2.write(b'V'); js2.flush(); r = js2.read(5)
        if len(r) == 5 and r[0:1] == b'V': break
    else: say('wirefab link: no V answer after 3 flushes (got %r)' % r); return 1
    card = v3.Card(PortLike(js2)); v1.show_id(card)
    rc = run(card, n, say, False, '--fail' in argv)
    for _ in range(2): js2.reset_input_buffer()
    with open(os.path.join(HERE, 'wffused_card_results.txt'), 'a') as f: f.write('\n'.join(log) + '\n')
    return rc
if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
