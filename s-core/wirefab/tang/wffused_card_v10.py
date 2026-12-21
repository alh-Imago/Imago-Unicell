#!/usr/bin/env python3
"""wffused_card_v10.py (ledger #2166): wffused_card_v9.py (left as is) for the DATA-CHOSEN CHOICE build (gen_grid_v47, command f): the low 2 bits of a key word pick one of four stored routes (RAM 0x20 + 4*sel): 0 = add core 18, 1 = xor core 19, 2 = plain sink 100, 3 = S-Core input (DATA IN 113), after which the host arms the return and reads the S-Core answer 2*a+1. Per round the selects 0, 1, 2, 3, 1, 0. Options --rounds N.\nWas wffused_card_v9.py (ledger #2164): wffused_card_v8.py (left as is) for the edge-case build (gen_grid_v46: command e, held payload route): per round (1) unknown ID 7 (no sink): must be rejected (done, status not 3); (2) normal select ID 3 right after it; (3) held multi-word payloads: ID 5 with 4 words, ID 9 with 3, ID 3 with 8, ID 5 with 32 (word 0 comes with the run, the rest by U and P 0, read back with Y at the shared buffer). Options --rounds N.\nWas wffused_card_v8.py (ledger #2161): wffused_card_v7.py (left as is) for the DATA-CHOSEN PATH build (gen_grid_v45 --sel, cores kept): sinks at cells 100, 110, 120 with IDs 3, 5, 9; per round six selects (keys 3,5,9,5,3,9): the host writes the key word (low byte = ID) to source 0, the payload to source 2, the key header (source 0 -> sink 127) at RAM 0 and the template (source 2, port 6) at RAM 0x37, sends `d`, and reads the record `A`: the payload must arrive at the sink with that ID (cell number in the record). Options --rounds N.\nWas wffused_card_v7.py (ledger #2159): wffused_card_v6.py (left as is) for the COMPUTE CORES build (wfk7_fused_v5: grid gen_grid_v44 with cores at cells 18 (add, sub) and 19 (xor, and), extra source cell 2): per round (1) core-only runs: source 0 + source 2 -> core -> answer sink 127 for add, xor, sub, and (plain run, the table of the core written into RAM 0x40+cell); (2) core -> S-Core: the same two sources through a core into the DATA IN sink 113 (HOLD run), the S-Core job vscale (1 word) and the autonomous return (b 1 1) to the answer sink: answer = 2*(a op b)+1. Options: --rounds N.\nWas wffused_card_v6.py (ledger #2157): wffused_card_v5.py (left as it ran on the card, #2155) for the JOB SEQUENCING build (wfk7_fused_v4: gen_grid_v44 --auto + adapter v3): `--jobs K` (1..8, default 2): the host writes ALL K return headers once (return j >= 1 at wirefab RAM word 0x38 + j; returns 0..K-2 loop back into the DATA IN sink 113 as the input of the next job, the last one goes to the answer sink 127), arms ONCE with `b N K` and then only reads: the grid does K jobs in a row (word i becomes (2x+1) applied K times). Was wffused_card_v5.py (ledger #2154): wffused_card_v4.py (left as it ran on the card, #2152) plus `--id`: the answer sink 127 gets sink ID 9 (RAM 0x40+127) and the return header names the ID (port 6, the scout wave finds the sink) instead of the cell number (port 2). Same bitstream (wfautof). Was wffused_card_v4.py (ledger #2151): wffused_card_v3.py (left as it ran on the card, #2150) with the AUTONOMOUS RETURN (build wfk7_fused_v3: gen_grid_v42 --auto): after the input words the host writes the return header, ARMS the grid (a N) and does nothing else; the grid starts run 2 itself when the adapter has the result and plays the other N-1 frames; the host reads the record (A) and the words (Y N-1). Was wffused_card_v2.py (left as it ran on the card, #2148) for a STREAM of N words (build wfk7_fused_v2: gen_grid_v41 --stream + wf_sc_adapter_v2). Was: wffused_card_v1.py (left as it ran on the card, #2147) plus a link flush: the wirefab link is flushed and proved with a V command before the first use, and both links are acknowledged at the end, because the link repeats the last unacknowledged reply to the NEXT session (a second run of v1 got the old reply and failed at the I command). Was wffused_card_v1.py (ledger #2146): the FIRST FUSED TEST ON THE CARD (build wfk7_fused_top_v1: wirefab 16 x 8 + S-Core ht2s8u32n2i1024 + adapter on one Kintex chip).
ONE OpenOCD session drives BOTH JTAG links: user register 1 (IR 0x02) = the S-Core, user register 2 (IR 0x03) = the wirefab.  Run it from s-core/wirefab/tang inside `nix shell nixpkgs#openocd` with the bitstream already loaded (SRAM only).
What it does (one-word job: the S-Core job vscale, answer = 2x + 1):
  1. S-Core: reads its version, writes the far-RAM image (batch script, code, job window with ZERO input words), opens the copy window, reads the first script words back, clears the answer word.
  2. wirefab: reads the build identity, writes the source word and the header (source cell 0 -> DATA IN sink cell 113 by cell number), runs: the word goes through the grid into the adapter, whose tail bit starts the S-Core batch.
  3. S-Core: polls far RAM word 4096 (the answer, odd so never 0) until it appears (limit 5 s), then reads the task state of job 0.
  4. wirefab: second run (header DATA OUT source cell 16 -> answer sink cell 127): the answer word comes out through the grid; the host compares it with 2x + 1.
Stream version: N input words (default 4, --n N, 1..32): word 0 goes with run 1 (HOLD, route 0 = source 0 -> DATA IN sink), words 1..N-1 are uploaded (U) and played (P 0 N-1) over the held route; the adapter starts the S-Core job when it has N words (it reads N from the job window header in far RAM).  Run 2 (KEEP+HOLD, route 1 = DATA OUT source 16 -> answer sink 127) delivers result word 0, then P 1 N-1 and Y N-1 bring the other result words; every result word is 2x+1 of its input word.
Nothing is written to any flash.  Stops at the first odd answer.  usage: python3 wffused_card_v3.py [x-hex, default 12345678] [--rounds N] [--n N]   (--selftest: Python check with a dummy scanner, no card)"""
import os, sys, time, datetime
HERE = os.path.dirname(os.path.abspath(__file__)); S = os.path.join(HERE, '..', '..')
sys.path.insert(0, HERE); sys.path.insert(0, S)
IR_USER1, IR_USER2 = 0x02, 0x03
SRC, SRC2, SRC3, OUT, IN, ANS, C1, C2, SK2 = 0, 2, 4, 16, 113, 127, 18, 19, 100
SNK = {100: 3, 110: 5, 120: 9}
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
    import host_sc as hs, sdt_host as H, fused_image_v2 as FI, jtagport_v3 as jp
    import wfgrid_host_v1 as v1, wfgrid_host_v3 as v3
    x = int(next((a for a in argv if not a.startswith('--') and not a.isdigit()), '12345678'), 16)
    rounds = int(argv[argv.index('--rounds') + 1]) if '--rounds' in argv else 1
    jobs = int(argv[argv.index('--jobs') + 1]) if '--jobs' in argv else 2
    assert 1 <= jobs <= 8
    n = 1
    assert 1 <= n <= 32
    sh = Shared(scanner if scanner is not None else jp.FastOpenOcdScanner('jtag'))
    bad = 0; log = []
    def say(s): print(s, flush=True); log.append(s)
    say('== FUSED STREAM card test, %d words, x = %08x, %d round(s), %s ==' % (n, x, rounds, datetime.datetime.now().strftime('%Y-%m-%d %H:%M')))
    b = hs.Board.__new__(hs.Board); b.s = jp.JtagSerial('jtag', timeout=2, scanner=View(sh, IR_USER1)); b.flush_input()
    v = b.version(); say('S-Core: version %d, %d slices' % (v['version'], v['S']))
    d = FI.build(n, 'vscale'); img = d['image']
    assert (d['in_base'], d['len_a'], d['out_base'], d['script'], d['outw']) == (570, 563, 4096, 256, n), 'the build was made for IN_BASE 570, LEN_A 563, OUT_BASE 4096, SCRIPT_A 256'
    b.s.write(H.c_D(0x100, 0x1000))
    for a in sorted(img): b.s.write(H.c_w(a, img[a]))
    b.s.flush(); time.sleep(0.3)
    def far_r(a): b.s.write(H.c_r(a)); b.s.flush(); return H.dec_r(b._rd(4))
    sw = [far_r(d['script'] + i) for i in range(4)]
    ok = sw == [img[d['script'] + i] for i in range(4)]; say('S-Core: image of %d words written, first script step read back %s' % (len(img), 'ok' if ok else 'WRONG %r' % sw)); bad += not ok
    hdr = [far_r(d['len_a'] + k) for k in (0, 2)]; ok = hdr == [n, n]; say('S-Core: job header in far RAM: %d words in, %d words out  %s' % (hdr[0], hdr[1], 'ok' if ok else 'WRONG')); bad += not ok
    js2 = jp.JtagSerial('jtag', timeout=2, scanner=View(sh, IR_USER2))
    for _ in range(3):
        time.sleep(0.3); js2.reset_input_buffer()
        js2.write(b'V'); js2.flush(); r = js2.read(5)
        if len(r) == 5 and r[0:1] == b'V': break
    else: say('wirefab link: no V answer after 3 flushes (got %r)' % r); return 1
    card = v3.Card(PortLike(js2)); v1.show_id(card)
    def upload(fr):
        m = len(fr); data = b''.join(w.to_bytes(4, 'big') for w in fr)
        r = card.ask(b"U" + m.to_bytes(2, 'big') + data, 3, 30.0); return r[0:1] == b"U" and int.from_bytes(r[1:3], 'big') == m
    def play(route, m):
        r = card.ask(b"P" + bytes([route]) + m.to_bytes(2, 'big'), 6, 30.0)
        if r[0:1] != b"P": return None
        return r[1], int.from_bytes(r[2:4], 'big'), int.from_bytes(r[4:6], 'big')
    def readback(m):
        r = card.ask(b"Y" + m.to_bytes(2, 'big'), 1 + 4 * m, 30.0)
        if r[0:1] != b"Y": return None
        return [int.from_bytes(r[1 + 4 * i:5 + 4 * i], 'big') for i in range(m)]
    import random, wfprog_v4 as P
    M = 0xFFFFFFFF; rnd = random.Random(2166 + x)
    card.w(0xC0, 0x1f); card.w(0xC1, 0)
    for op, cell in (('add', C1), ('xor', C2)):
        (to, tn), _n = P.OPS[op]; card.w(0x40 + cell, to | (tn << 8))
    T = {0: [ent(SRC2, 3, C1, 0, 0), ent(SRC3, 4, C1, 0, 0), ent(C1, 2, ANS, 1, 2)], 1: [ent(SRC2, 3, C2, 0, 0), ent(SRC3, 4, C2, 0, 0), ent(C2, 2, ANS, 1, 2)],
         2: [ent(SRC2, 2, SK2, 1, 0), 0, 0], 3: [ent(SRC2, 2, IN, 1, 0), 0, 0]}
    for sel, ws in T.items():
        for i, w in enumerate(ws): card.w(0x20 + 4 * sel + i, w)
    NAMES = {0: 'add core', 1: 'xor core', 2: 'sink 100', 3: 'S-Core'}
    def wait_rec():
        time.sleep(0.3); t1 = time.time()
        while time.time() - t1 < 5.0:
            r = card.ask(b"A", 10, 1.0)
            if r[0:1] == b"A" and (r[1] & 0x40): return r
            time.sleep(0.02)
        return None
    def fields(r): return r[2] & 15, int.from_bytes(r[3:7], 'big'), int.from_bytes(r[7:9], 'big') & 255
    for rd in range(rounds):
        for sel in (0, 1, 2, 3, 1, 0):
            a_, b_ = rnd.getrandbits(32), rnd.getrandbits(32); key = (rnd.getrandbits(30) << 2) | sel
            want, wcell = {0: ((a_ + b_) & M, ANS), 1: (a_ ^ b_, ANS), 2: (a_, SK2), 3: (a_, IN)}[sel]
            card.w(0x80 + SRC, key); card.w(0x80 + SRC2, a_); card.w(0x80 + SRC3, b_); card.w(0x00, ent(SRC, 2, ANS, 1, 0)); card.w(0xC0, 0x1f)
            ra = card.ask(b"f", 2, 5.0)
            if ra[0:1] != b"f": say('round %d: arm failed %r' % (rd, ra)); bad += 1; break
            rec = wait_rec()
            if rec is None: say('round %d: sel %d: no done report (5 s)' % (rd, sel)); bad += 1; break
            st, w0, snk = fields(rec)
            ok = (rec[1] & 0x20) == 0 and st == 3 and w0 == want and snk == wcell; msg = ''
            if ok and sel == 3:
                b.s.write(H.c_w(d['out_base'], 0)); b.s.flush()
                card.w(0xC0, 0x1f | (1 << 16)); card.w(0x00, ent(OUT, 2, ANS, 1))
                rb = card.ask(b"b" + bytes([1, 1]), 3, 5.0)
                rec2 = wait_rec() if rb[0:1] == b"b" else None
                if rec2 is None: ok = False; msg = ' (no S-Core return)'
                else:
                    st2, w2, _s2 = fields(rec2); want2 = (2 * a_ + 1) & M; ok = (rec2[1] & 0x20) == 0 and st2 == 3 and w2 == want2; msg = '; S-Core answer %08x (want %08x)' % (w2, want2)
            bad += not ok
            say('round %d: key low bits %d (%s): word %08x at sink %d (want %08x at %d)%s  %s' % (rd, sel, NAMES[sel], w0, snk, want, wcell, msg, 'ok' if ok else 'NOT OK'))
            if not ok: break
        if bad: break
    for _ in range(2): js2.reset_input_buffer(); b.s.reset_input_buffer()
    say('DATA-CHOSEN CHOICE CARD RESULT%s %s words=%d rounds=%d bad=%d' % (' (return by ID)' if '--id' in argv else '', 'PASS' if not bad else 'FAIL', n, rounds, bad))
    with open(os.path.join(HERE, 'wffused_card_results.txt'), 'a') as f: f.write('\n'.join(log) + '\n')
    return 1 if bad else 0

if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
