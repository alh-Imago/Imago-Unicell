#!/usr/bin/env python3
"""wffused_card_v7.py (ledger #2159): wffused_card_v6.py (left as is) for the COMPUTE CORES build (wfk7_fused_v5: grid gen_grid_v44 with cores at cells 18 (add, sub) and 19 (xor, and), extra source cell 2): per round (1) core-only runs: source 0 + source 2 -> core -> answer sink 127 for add, xor, sub, and (plain run, the table of the core written into RAM 0x40+cell); (2) core -> S-Core: the same two sources through a core into the DATA IN sink 113 (HOLD run), the S-Core job vscale (1 word) and the autonomous return (b 1 1) to the answer sink: answer = 2*(a op b)+1. Options: --rounds N.\nWas wffused_card_v6.py (ledger #2157): wffused_card_v5.py (left as it ran on the card, #2155) for the JOB SEQUENCING build (wfk7_fused_v4: gen_grid_v44 --auto + adapter v3): `--jobs K` (1..8, default 2): the host writes ALL K return headers once (return j >= 1 at wirefab RAM word 0x38 + j; returns 0..K-2 loop back into the DATA IN sink 113 as the input of the next job, the last one goes to the answer sink 127), arms ONCE with `b N K` and then only reads: the grid does K jobs in a row (word i becomes (2x+1) applied K times). Was wffused_card_v5.py (ledger #2154): wffused_card_v4.py (left as it ran on the card, #2152) plus `--id`: the answer sink 127 gets sink ID 9 (RAM 0x40+127) and the return header names the ID (port 6, the scout wave finds the sink) instead of the cell number (port 2). Same bitstream (wfautof). Was wffused_card_v4.py (ledger #2151): wffused_card_v3.py (left as it ran on the card, #2150) with the AUTONOMOUS RETURN (build wfk7_fused_v3: gen_grid_v42 --auto): after the input words the host writes the return header, ARMS the grid (a N) and does nothing else; the grid starts run 2 itself when the adapter has the result and plays the other N-1 frames; the host reads the record (A) and the words (Y N-1). Was wffused_card_v2.py (left as it ran on the card, #2148) for a STREAM of N words (build wfk7_fused_v2: gen_grid_v41 --stream + wf_sc_adapter_v2). Was: wffused_card_v1.py (left as it ran on the card, #2147) plus a link flush: the wirefab link is flushed and proved with a V command before the first use, and both links are acknowledged at the end, because the link repeats the last unacknowledged reply to the NEXT session (a second run of v1 got the old reply and failed at the I command). Was wffused_card_v1.py (ledger #2146): the FIRST FUSED TEST ON THE CARD (build wfk7_fused_top_v1: wirefab 16 x 8 + S-Core ht2s8u32n2i1024 + adapter on one Kintex chip).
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
SRC, SRC2, OUT, IN, ANS, C1, C2 = 0, 2, 16, 113, 127, 18, 19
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
    CELL = {'add': C1, 'xor': C2, 'sub': C1, 'and': C2}
    import wfprog_v4 as P
    M = 0xFFFFFFFF
    def fn(op, a, b): return {'add': (a + b) & M, 'xor': a ^ b, 'sub': (a - b) & M, 'and': a & b}[op]
    import random
    rnd = random.Random(2159)
    for rd in range(rounds):
        for op in ('add', 'xor', 'sub', 'and'):
            cell = CELL[op]; (to, tn), _n = P.OPS[op]
            a_, b_ = (x + rd) & M, rnd.getrandbits(32)
            card.w(0x40 + cell, to | (tn << 8)); card.w(0xC0, 0x1f); card.w(0xC1, 0)
            card.w(0x80 + SRC, a_); card.w(0x80 + SRC2, b_)
            card.w(0x00, ent(SRC, 3, cell, 0, 0)); card.w(0x01, ent(SRC2, 4, cell, 0, 0)); card.w(0x02, ent(cell, 2, ANS, 1, 2))
            q = card.go(0x00); want = fn(op, a_, b_); ok = q['status'] == 3 and q['word'] == want
            say('round %d: core only: %s on cell %d: %08x , %08x -> %08x (want %08x) status %d  %s' % (rd, op, cell, a_, b_, q['word'], want, q['status'], 'ok' if ok else 'NOT OK')); bad += not ok
            if not ok: break
        if bad: break
        for op in ('add', 'xor'):
            cell = CELL[op]; (to, tn), _n = P.OPS[op]
            a_, b_ = (x + 7 * rd) & M, rnd.getrandbits(32); want = (2 * fn(op, a_, b_) + 1) & M
            b.s.write(H.c_w(d['out_base'], 0)); b.s.flush()
            card.w(0x40 + cell, to | (tn << 8)); card.w(0xC0, 0x1f); card.w(0xC1, 0)
            card.w(0x80 + SRC, a_); card.w(0x80 + SRC2, b_)
            card.w(0x00, ent(SRC, 3, cell, 0, 0)); card.w(0x01, ent(SRC2, 4, cell, 0, 0)); card.w(0x02, ent(cell, 2, IN, 1, 2))
            q1 = card.go(0x10); ok1 = q1['status'] == 3 and q1['word'] == fn(op, a_, b_)
            say('round %d: core -> S-Core: %s on cell %d, core result into DATA IN sink: status %d, word %08x (want %08x)  %s' % (rd, op, cell, q1['status'], q1['word'], fn(op, a_, b_), 'ok' if ok1 else 'NOT OK'))
            if not ok1: bad += 1; break
            card.w(0xC0, 0x1f | (1 << 16)); card.w(0x00, ent(OUT, 2, ANS, 1))
            ra = card.ask(b"b" + bytes([1, 1]), 3, 5.0); oka = ra[0:1] == b"b" and ra[1] == 1 and ra[2] == 1
            if not oka: say('round %d: arm failed %r' % (rd, ra)); bad += 1; break
            time.sleep(0.3); t1 = time.time(); rec = None
            while time.time() - t1 < 5.0:
                r = card.ask(b"A", 10, 1.0)
                if r[0:1] == b"A" and (r[1] & 0x40): rec = r; break
                time.sleep(0.02)
            ok3 = rec is not None
            if ok3:
                flags, st, w0 = rec[1], rec[2] & 15, int.from_bytes(rec[3:7], 'big')
                ok3 = (flags & 0x20) == 0 and (flags & 7) == 0 and st == 3 and w0 == want
                say('round %d: S-Core answer after %.2f s: flags %02x, run status %d, word %08x = 2*(a %s b)+1 (want %08x)  %s' % (rd, time.time() - t1, flags, st, w0, op, want, 'ok' if ok3 else 'NOT OK'))
            else: say('round %d: no done report (5 s)' % rd)
            if not ok3: bad += 1; break
        if bad: break
    for _ in range(2): js2.reset_input_buffer(); b.s.reset_input_buffer()
    say('FUSED CORES CARD RESULT%s %s words=%d rounds=%d bad=%d' % (' (return by ID)' if '--id' in argv else '', 'PASS' if not bad else 'FAIL', n, rounds, bad))
    with open(os.path.join(HERE, 'wffused_card_results.txt'), 'a') as f: f.write('\n'.join(log) + '\n')
    return 1 if bad else 0

if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
