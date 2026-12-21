#!/usr/bin/env python3
"""RUN-TIME BANK build (wfk7_fused_top_v6, wf_det_adapter_v2). Was wffused_card_v11.py (ledger #2171, left as is) for the fixed bank. Per round: (1) bank A, the bank built into the RTL (3 windows); (2) the host LOADS bank B through the grid: nine setup frames (type 1: weights WP, WN and threshold of each detector), each sent by a plain run into the detector input; then 9 + 5 windows that the Python model of bank B classifies (clean, noisy, a window of bank A's class 1 pattern, random ones); (3) the host loads bank A again (nine frames) and tests 3 windows. Window frames now have bits 31:28 = 0 (type 0). Everything else as in v11: the payload word must reach sink 100 + the model's class (NONE = 103), run status 3, bad 0. Options --rounds N. The card keeps whatever bank was loaded last until a new bitstream is loaded (the round ends with bank A).
Original text of v11 follows.
wffused_card_v12.py (ledger #2173): card test of the DETECTOR IN FRONT build (wfk7_fused_top_v5: grid gen_grid_v48 --ports2 10,9, toy detector adapter wf_det_adapter_v1: 12 coded wires, 3 classes, weights from wfdet_teach_v1.py seed 2170). Was wffused_card_v10.py (ledger #2166, left as is) for the four stored routes chosen by the key's low 2 bits.
Per window (it uses the wirefab link, USER2, only; the S-Core is in the build but idle):
  1. the host writes the WINDOW word (low 12 bits = the coded wires, the upper 20 random) to source cell 0 and a PAYLOAD word to source cell 2;
  2. a plain run sends the window word into the detector input sink (cell 10): the detector classifies it;
  3. the host writes the key header (detector output source cell 9 -> answer sink 127) and sends `g`: the grid waits until the detector result is ready, runs the key, takes the class (low 2 bits of the key: 0, 1, 2 or 3 = NONE) and runs the stored route of that class: the payload goes to sink 100 + class;
  4. the host reads the record (A): done, not bad, run status 3, word = the payload, sink cell = 100 + the class that the MODEL (the same counted arithmetic in Python) gives for that window.
Windows per round: classes 0, 1, 2 clean, at noise 0.10 and at noise 0.20 (9 windows) plus 5 random windows (many give NONE = route 3). Options --rounds N. Stops at the first odd answer. Nothing is written to any flash.
Run it from s-core/wirefab/tang inside `nix shell nixpkgs#openocd` with the bitstream already loaded (SRAM only)."""
import os, sys, time, random, datetime
HERE = os.path.dirname(os.path.abspath(__file__)); S = os.path.join(HERE, '..', '..')
sys.path.insert(0, HERE); sys.path.insert(0, S)
IR_USER2 = 0x03
SRC, SRC2, DIN, DOUT, ANS = 0, 2, 10, 9, 127
RSNK = {0: 100, 1: 101, 2: 102, 3: 103}
def ent(s, port, dst, last=0, role=0): return (s << 8) | (role << 16) | (port << 18) | dst | (last << 31)

class PortLike:
    def __init__(self, js): self.s = js
    def write(self, b): self.s.write(b); self.s.flush()
    def read(self, n, timeout=1.0): self.s.timeout = timeout; return self.s.read(n)
class View:
    def __init__(self, sc, ir): self.sc, self.ir, self.on = sc, ir, False
    def scan(self, width, value):
        if not self.on: self.sc.cmd('irscan %s 0x%02x' % (self.sc.tap, self.ir)); self.on = True
        return self.sc.scan(width, value)
    def close(self): pass

def main(argv, scanner=None):
    import jtagport_v3 as jp, wfgrid_host_v3 as v3, wfgrid_host_v1 as v1, wfdet_teach_v1 as DT, wfdet_teach_v2 as D2
    rounds = int(argv[argv.index('--rounds') + 1]) if '--rounds' in argv else 1
    sc = scanner if scanner is not None else jp.FastOpenOcdScanner('jtag')
    bad = 0; log = []
    def say(s): print(s, flush=True); log.append(s)
    say('== DETECTOR RUN-TIME BANK card test, %d round(s), %s ==' % (rounds, datetime.datetime.now().strftime('%Y-%m-%d %H:%M')))
    js2 = jp.JtagSerial('jtag', timeout=2, scanner=View(sc, IR_USER2))
    for _ in range(3):
        time.sleep(0.3); js2.reset_input_buffer()
        js2.write(b'V'); js2.flush(); r = js2.read(5)
        if len(r) == 5 and r[0:1] == b'V': break
    else: say('wirefab link: no V answer after 3 flushes (got %r)' % r); return 1
    card = v3.Card(PortLike(js2)); v1.show_id(card)
    M = 0xFFFFFFFF; rnd = random.Random(2173)
    A = D2.bank(D2.PAT_A, 2170); B = D2.bank(D2.PAT_B, 2173)
    card.w(0xC0, 0x1f); card.w(0xC1, 0)
    for sel, sk in RSNK.items():
        for i, w in enumerate((ent(SRC2, 2, sk, 1, 0), 0, 0)): card.w(0x20 + 4 * sel + i, w)
    def wait_rec():
        time.sleep(0.3); t1 = time.time()
        while time.time() - t1 < 5.0:
            r = card.ask(b"A", 10, 1.0)
            if r[0:1] == b"A" and (r[1] & 0x40): return r
            time.sleep(0.02)
        return None
    hist = {0: 0, 1: 0, 2: 0, 3: 0}; nwin = 0
    def load(bank, name):
        for fr in D2.frames(*bank):
            card.w(0x80 + SRC, fr); card.w(0x00, ent(SRC, 2, DIN, 1, 0)); card.w(0xC0, 0x1f); card.go(0)
        say('loaded bank %s: 9 setup frames' % name)
    def windows(label, bank, wins, rd):
        nonlocal bad, nwin
        for w in wins:
            cl, cf = DT.classify(w, *bank); pay = rnd.getrandbits(32); word = D2.window_word(w, rnd)
            card.w(0x80 + SRC, word); card.w(0x80 + SRC2, pay); card.w(0x00, ent(SRC, 2, DIN, 1, 0)); card.w(0xC0, 0x1f)
            q = card.go(0)
            card.w(0x00, ent(DOUT, 2, ANS, 1, 0))
            ra = card.ask(b"g", 2, 5.0)
            if ra[0:1] != b"g": say('round %d: arm failed %r' % (rd, ra)); bad += 1; return False
            rec = wait_rec()
            if rec is None: say('round %d: window %03x: no done report (5 s)' % (rd, w)); bad += 1; return False
            st = rec[2] & 15; w0 = int.from_bytes(rec[3:7], 'big'); snk = int.from_bytes(rec[7:9], 'big') & 255
            want = RSNK[cl]; ok = (rec[1] & 0x20) == 0 and st == 3 and w0 == pay and snk == want
            bad += not ok; nwin += 1; hist[cl] += 1
            say('round %d bank %s: window %03x: model class %s (conf %d) -> sink %d; got sink %d status %d word %s  %s' % (rd, label, w, cl if cl < 3 else 'NONE', cf, want, snk, st, 'ok' if w0 == pay else 'BAD %08x' % w0, 'ok' if ok else 'NOT OK'))
            if not ok: return False
        return True
    PA, PB = D2.PAT_A, D2.PAT_B
    for rd in range(rounds):
        sA = lambda c, p: D2.sample(PA, c, p, rnd); sB = lambda c, p: D2.sample(PB, c, p, rnd)
        if not windows('A', A, [sA(0, 0.0), sA(1, 0.0), sA(2, 0.1)], rd): break
        load(B, 'B')
        if not windows('B', B, [sB(0, 0.0), sB(1, 0.0), sB(2, 0.0), sB(0, 0.1), sB(1, 0.1), sB(2, 0.1), sA(1, 0.0), rnd.getrandbits(12), rnd.getrandbits(12)], rd): break
        load(A, 'A')
        if not windows('A', A, [sA(0, 0.0), sA(1, 0.1), sB(0, 0.0)], rd): break
    for _ in range(2): js2.reset_input_buffer()
    say('DETECTOR RUN-TIME BANK CARD RESULT %s windows=%d rounds=%d classes0,1,2,NONE=%s bad=%d' % ('PASS' if not bad else 'FAIL', nwin, rounds, hist, bad))
    with open(os.path.join(HERE, 'wffused_card_results.txt'), 'a') as f: f.write('\n'.join(log) + '\n')
    return 1 if bad else 0

if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
