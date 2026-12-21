#!/usr/bin/env python3
"""wffused_card_v14.py (ledger #2177): STEP 2 of the detector-in-front plan, first form: a STREAM of data words SORTED by the detector on the card. Same build as #2174 (wfdetrt, wf_det_adapter_v2 loaded with bank A: nothing new to build). Was wffused_card_v13.py (ledger #2175/#2176, left as is). v14 FIXES THE TIMING of v13: v13 waited a fixed 0.3 s before reading each record (about 300 of its 320 ms per word); v14 polls the record at once (a short sleep of 2 ms between polls), so the time per word is the real host cost of one word (still the serial link plus the host, not the fabric alone). The checks are unchanged: a stale record from the previous word would show up as a wrong word or sink (bad > 0), so a wrong fast read cannot pass. Was wffused_card_v12.py (left as is).
Here the data word IS the payload: each word is (16 random bits << 12) | the 12 coded wires (bits 31:28 = 0, the window type), it goes into the detector input AND is the word that is delivered, so every word of the stream ends up at the sink of its class: class 0, 1, 2 to sinks 100, 101, 102 and NONE to the reject sink 103. The host still runs one window at a time (one decision per window, the same commands as v11 and v12); the words come at four noise levels (0.00, 0.10, 0.20, 0.30 = the probability that a wire of the true pattern is flipped), N words per level (--n N, default 50, true classes in turn 0, 1, 2).
It checks, per word: the word arrived intact at the sink of the class the Python MODEL of the same counted bank gives (must always be so: bad = 0), and it tallies where the word LANDED against its TRUE class, per noise level: right sink, wrong sink, reject sink. That is the question "does noisy data land in the right stream": the fraction right should follow the model table of wfdet_teach_v1.py (about 100 % clean, 99 % at 0.10, 90 % at 0.20, 69 % at 0.30, and the rest rejected or in a wrong stream). Also the wall-clock time per word and words per second (dominated by the host link, one window = several serial exchanges; not a measure of the fabric).
Stops at the first model mismatch. Nothing is written to any flash. Run from s-core/wirefab/tang inside `nix shell nixpkgs#openocd`, bitstream wfdetrt already loaded (SRAM only). usage: python3 wffused_card_v13.py [--n N]   (--selftest: Python check against a model card, no hardware)"""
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

def run(card, n, say, selftest=False):
    import wfdet_teach_v1 as DT, wfdet_teach_v2 as D2
    rnd = random.Random(2175); wp, wn, thr = D2.bank(D2.PAT_A, 2170)
    card.w(0xC0, 0x1f); card.w(0xC1, 0)
    for sel, sk in RSNK.items():
        for i, w in enumerate((ent(SRC2, 2, sk, 1, 0), 0, 0)): card.w(0x20 + 4 * sel + i, w)
    def wait_rec():
        t1 = time.time()
        while time.time() - t1 < 5.0:
            r = card.ask(b"A", 10, 1.0)
            if r[0:1] == b"A" and (r[1] & 0x40): return r
            time.sleep(0.002)
        return None
    bad = 0; tot = 0; t0 = time.time(); table = []
    for p in NOISE:
        right = wrong = rej = 0
        for i in range(n):
            tc = i % 3; w = D2.sample(D2.PAT_A, tc, p, rnd); word = D2.window_word(w, rnd)
            cl, cf = DT.classify(w, wp, wn, thr); want = RSNK[cl]
            card.w(0x80 + SRC, word); card.w(0x80 + SRC2, word); card.w(0x00, ent(SRC, 2, DIN, 1, 0)); card.w(0xC0, 0x1f)
            card.go(0)
            card.w(0x00, ent(DOUT, 2, ANS, 1, 0))
            ra = card.ask(b"g", 2, 5.0)
            if ra[0:1] != b"g": say('noise %.2f word %d: arm failed %r' % (p, i, ra)); return 1
            rec = wait_rec()
            if rec is None: say('noise %.2f word %d: no done report (5 s)' % (p, i)); return 1
            st = rec[2] & 15; w0 = int.from_bytes(rec[3:7], 'big'); snk = int.from_bytes(rec[7:9], 'big') & 255
            ok = (rec[1] & 0x20) == 0 and st == 3 and w0 == word and snk == want; tot += 1
            if not ok: say('noise %.2f word %d (%08x, wires %03x): model class %s -> sink %d; got sink %d status %d word %08x  NOT OK' % (p, i, word, w, cl, want, snk, st, w0)); bad += 1; break
            if snk == RSNK[tc]: right += 1
            elif snk == RSNK[3]: rej += 1
            else: wrong += 1
        say('noise %.2f: %d words: landed in the right stream %d, a wrong stream %d, the reject stream %d' % (p, right + wrong + rej, right, wrong, rej)); table.append((p, right, wrong, rej))
        if bad: break
    dt = time.time() - t0
    say('%d words in %.1f s = %.1f ms per word, %.1f words per second (host and link, record polled at once)' % (tot, dt, 1000 * dt / max(tot, 1), tot / max(dt, 1e-9)))
    say('DETECTOR STREAM SORT FAST CARD RESULT %s words=%d bad=%d' % ('PASS' if not bad else 'FAIL', tot, bad))
    return 1 if bad else 0

class ModelCard:
    """selftest card: answers like the real one for the commands used (a dictionary RAM and the model of bank A)"""
    def __init__(self):
        import wfdet_teach_v1 as DT, wfdet_teach_v2 as D2
        self.DT = DT; self.bank = D2.bank(D2.PAT_A, 2170); self.ram = {}
    def w(self, a, v): self.ram[a] = v
    def go(self, mode=0): return {}
    def ask(self, cmd, n, t):
        if cmd == b"g":
            word = self.ram[0x80]; cl, _ = self.DT.classify(word & 0xfff, *self.bank); self.sink = 100 + cl; self.pay = self.ram[0x82]; return b"g\x00"
        if cmd == b"A":
            return b"A" + bytes([0x40, 3]) + self.pay.to_bytes(4, 'big') + (self.sink).to_bytes(2, 'big') + b"\x00"
def main(argv, card=None):
    import jtagport_v3 as jp, wfgrid_host_v3 as v3, wfgrid_host_v1 as v1
    n = int(argv[argv.index('--n') + 1]) if '--n' in argv else 50
    log = []
    def say(s): print(s, flush=True); log.append(s)
    say('== DETECTOR STREAM SORT FAST card test, %d words per noise level, %s ==' % (n, datetime.datetime.now().strftime('%Y-%m-%d %H:%M')))
    if '--selftest' in argv: rc = run(ModelCard(), n, say, True); return rc
    sc = jp.FastOpenOcdScanner('jtag'); js2 = jp.JtagSerial('jtag', timeout=2, scanner=View(sc, IR_USER2))
    for _ in range(3):
        time.sleep(0.3); js2.reset_input_buffer(); js2.write(b'V'); js2.flush(); r = js2.read(5)
        if len(r) == 5 and r[0:1] == b'V': break
    else: say('wirefab link: no V answer after 3 flushes (got %r)' % r); return 1
    card = v3.Card(PortLike(js2)); v1.show_id(card)
    rc = run(card, n, say)
    for _ in range(2): js2.reset_input_buffer()
    with open(os.path.join(HERE, 'wffused_card_results.txt'), 'a') as f: f.write('\n'.join(log) + '\n')
    return rc
if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
