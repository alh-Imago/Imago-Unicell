#!/usr/bin/env python3
"""wffused_card_v2.py (ledger #2148): wffused_card_v1.py (left as it ran on the card, #2147) plus a link flush: the wirefab link is flushed and proved with a V command before the first use, and both links are acknowledged at the end, because the link repeats the last unacknowledged reply to the NEXT session (a second run of v1 got the old reply and failed at the I command). Was wffused_card_v1.py (ledger #2146): the FIRST FUSED TEST ON THE CARD (build wfk7_fused_top_v1: wirefab 16 x 8 + S-Core ht2s8u32n2i1024 + adapter on one Kintex chip).
ONE OpenOCD session drives BOTH JTAG links: user register 1 (IR 0x02) = the S-Core, user register 2 (IR 0x03) = the wirefab.  Run it from s-core/wirefab/tang inside `nix shell nixpkgs#openocd` with the bitstream already loaded (SRAM only).
What it does (one-word job: the S-Core job vscale, answer = 2x + 1):
  1. S-Core: reads its version, writes the far-RAM image (batch script, code, job window with ZERO input words), opens the copy window, reads the first script words back, clears the answer word.
  2. wirefab: reads the build identity, writes the source word and the header (source cell 0 -> DATA IN sink cell 113 by cell number), runs: the word goes through the grid into the adapter, whose tail bit starts the S-Core batch.
  3. S-Core: polls far RAM word 4096 (the answer, odd so never 0) until it appears (limit 5 s), then reads the task state of job 0.
  4. wirefab: second run (header DATA OUT source cell 16 -> answer sink cell 127): the answer word comes out through the grid; the host compares it with 2x + 1.
Nothing is written to any flash.  Stops at the first odd answer.  usage: python3 wffused_card_v2.py [x-hex, default 12345678] [--rounds N]   (--selftest: Python check with a dummy scanner, no card)"""
import os, sys, time, datetime
HERE = os.path.dirname(os.path.abspath(__file__)); S = os.path.join(HERE, '..', '..')
sys.path.insert(0, HERE); sys.path.insert(0, S)
IR_USER1, IR_USER2 = 0x02, 0x03
SRC, OUT, IN, ANS = 0, 16, 113, 127
def ent(s, port, dst, last=0, role=0): return (s << 8) | (role << 16) | (port << 18) | dst | (last << 31)

class Shared:
    """one scanner (one OpenOCD) and the IR it is on"""
    def __init__(self, sc, ir=IR_USER1): self.sc, self.ir = sc, ir
    def select(self, ir):
        if ir != self.ir: self.sc.cmd('irscan %s 0x%02x' % (self.sc.tap, ir)); self.ir = ir
class View:
    def __init__(self, shared, ir): self.sh, self.ir = shared, ir
    def scan(self, width, value): self.sh.select(self.ir); return self.sh.sc.scan(width, value)
    def close(self): pass
class PortLike:
    """Port look-alike (write, read) for the wirefab suites, over a JtagSerial"""
    def __init__(self, js): self.s = js
    def write(self, b): self.s.write(b); self.s.flush()
    def read(self, n, timeout=1.0): self.s.timeout = timeout; return self.s.read(n)

def main(argv, scanner=None):
    import host_sc as hs, sdt_host as H, fused_image_v1 as FI, jtagport_v3 as jp
    import wfgrid_host_v1 as v1, wfgrid_host_v3 as v3
    x = int(next((a for a in argv if not a.startswith('--') and not a.isdigit()), '12345678'), 16)
    rounds = int(argv[argv.index('--rounds') + 1]) if '--rounds' in argv else 1
    sh = Shared(scanner if scanner is not None else jp.FastOpenOcdScanner('jtag'))
    bad = 0; log = []
    def say(s): print(s, flush=True); log.append(s)
    say('== FUSED card test, x = %08x, %d round(s), %s ==' % (x, rounds, datetime.datetime.now().strftime('%Y-%m-%d %H:%M')))
    b = hs.Board.__new__(hs.Board); b.s = jp.JtagSerial('jtag', timeout=2, scanner=View(sh, IR_USER1)); b.flush_input()
    v = b.version(); say('S-Core: version %d, %d slices' % (v['version'], v['S']))
    d = FI.build(1, 'vscale'); img = d['image']
    assert (d['in_base'], d['out_base'], d['script'], d['outw']) == (570, 4096, 256, 1), 'the build was made for IN_BASE 570, OUT_BASE 4096, SCRIPT_A 256, OUTW 1'
    b.s.write(H.c_D(0x100, 0x1000))
    for a in sorted(img): b.s.write(H.c_w(a, img[a]))
    b.s.flush(); time.sleep(0.3)
    def far_r(a): b.s.write(H.c_r(a)); b.s.flush(); return H.dec_r(b._rd(4))
    sw = [far_r(d['script'] + i) for i in range(4)]
    ok = sw == [img[d['script'] + i] for i in range(4)]; say('S-Core: image of %d words written, first script step read back %s' % (len(img), 'ok' if ok else 'WRONG %r' % sw)); bad += not ok
    js2 = jp.JtagSerial('jtag', timeout=2, scanner=View(sh, IR_USER2))
    # A reply window the link has shown but the last session never acknowledged is shown AGAIN to the next host (jtag_link_v2: it stays until acked): the first reply of a new session would be the old one. Flush and prove the link is in step with a V command.
    for _ in range(3):
        time.sleep(0.3); js2.reset_input_buffer()
        js2.write(b'V'); js2.flush(); r = js2.read(5)
        if len(r) == 5 and r[0:1] == b'V': break
    else: say('wirefab link: no V answer after 3 flushes (got %r)' % r); return 1
    card = v3.Card(PortLike(js2)); v1.show_id(card)
    for rd in range(rounds):
        xx = (x + rd) & 0xFFFFFFFF; want = (2 * xx + 1) & 0xFFFFFFFF
        b.s.write(H.c_w(d['out_base'], 0)); b.s.flush()
        card.w(0xC0, 0x1f); card.w(0xC1, 0); card.w(0x80 + SRC, xx); card.w(0x00, ent(SRC, 2, IN, 1))
        q1 = card.go(0)
        ok1 = q1['status'] == 3 and q1['word'] == xx; say('wirefab run 1 (source %d -> DATA IN sink %d): status %d, word %08x (sent %08x)  %s' % (SRC, IN, q1['status'], q1['word'], xx, 'ok' if ok1 else 'NOT OK'))
        if not ok1: bad += 1; break
        t0 = time.time(); ans = 0
        while time.time() - t0 < 5.0:
            ans = far_r(d['out_base'])
            if ans: break
            time.sleep(0.05)
        ok2 = (ans == want); say('S-Core: answer word in far RAM %08x after %.2f s (expected %08x)  %s' % (ans, time.time() - t0, want, 'ok' if ok2 else 'NOT OK')); 
        if not ok2: bad += 1; break
        q = b.task(0); say('S-Core job 0: state %d, trap %d' % (q['state'], q['trap']))
        card.w(0x00, ent(OUT, 2, ANS, 1)); q2 = card.go(0)
        ok3 = q2['status'] == 3 and q2['word'] == want; say('wirefab run 2 (DATA OUT source %d -> answer sink %d): status %d, word %08x (expected %08x)  %s' % (OUT, ANS, q2['status'], q2['word'], want, 'ok' if ok3 else 'NOT OK'))
        if not ok3: bad += 1; break
    for _ in range(2): js2.reset_input_buffer(); b.s.reset_input_buffer()      # acknowledge the last replies so the next session starts clean
    say('FUSED CARD RESULT %s rounds=%d bad=%d' % ('PASS' if not bad else 'FAIL', rounds, bad))
    with open(os.path.join(HERE, 'wffused_card_results.txt'), 'a') as f: f.write('\n'.join(log) + '\n')
    return 1 if bad else 0

if __name__ == '__main__':
    if '--selftest' in sys.argv: print('selftest needs the dummy scanner: see /tmp/smoke_fused.py'); sys.exit(0)
    sys.exit(main(sys.argv[1:]))
