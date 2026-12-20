# wfstream_card_16x8_v1.py (ledger #2128): wfstream_card_v1.py (left as is) for the 16 x 8 plugboard (cell map and sink IDs from wfhold_card_16x8_v1.py).
#!/usr/bin/env python3
"""wfstream_card_v1.py (ledger #2091): the SERIAL BUFFER on the 16 x 4 plugboard card build (gen_grid_v30 --stream), the checks of wfstream_v1.py with a full buffer. Cells mapped like wfhold_card_v1.py: sources 0, 3 -> 0, 2; sinks 19, 22 (IDs 3, 9) -> 55, 59. Frames of 32 bits.
 S1 HOLD route 0 (source 0 -> ID 3), S2 KEEP+HOLD route 1 (source 2 -> ID 9) at route base 1
 A  U 512 frames (the buffer's size; the first ones all ones, all zeros, 0x80000001, then random), P route 0 512, Y 512: equal
 B  U 300 other frames, P route 1 300, Y 300: equal
 C  refusals: P route 5, P with n = 0, n = 600; a plain run, then P route 0: refused
 D  a fresh HOLD run, P route 0 again with the frames still in the transmit RAM: 5 frames equal
 clocks a frame are printed from the P reply; the whole sequence is run --rounds times (default 3) with other random frames.
  python3 wfstream_card_v1.py PORT [--rounds 3]     on the card;     python3 wfstream_card_v1.py --sim
Results are appended to wfstream_card_results.txt."""
import os, sys, random, datetime
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import wfhold_card_16x8_v1 as hc, wfroutes_v1 as rt
W, H = 16, 8
CM = hc.CM; SINKS = hc.SINKS; SRCS = hc.SRCS
def writes(words, script, base, rd=0, slen=31):
    ws = [(0x40 + c, ((0x100 | SINKS[c]) << 16) if c in SINKS else 0) for c in range(W * H)]
    ws += [(0x80 + k, words.get(k, 0)) for k in SRCS]
    ws += [(0xC0, slen | (base << 16) | (rd << 24))] + [(i, hc.remap_entry(e)) for i, e in enumerate(script)]
    return ws
def main():
    a = sys.argv[1:]
    if '--sim' in a:
        import wfstream_v1; wfstream_v1.main()
    rounds = int(a[a.index('--rounds') + 1]) if '--rounds' in a else 3
    import wfgrid_host_v1 as v1, wfgrid_host_v3 as v3
    port = next((x for x in a if not x.startswith('--') and not x.isdigit()), '/dev/ttyUSB1'); card = v3.Card(v1.Port(port)); v1.show_id(card)
    out = []
    def say(s): print(s, flush=True); out.append(s)
    say('== serial buffer test, plugboard %d x %d, card %s, %d rounds, %s ==' % (W, H, port, rounds, datetime.datetime.now().strftime('%Y-%m-%d %H:%M')))
    bad = 0
    def setup(words, script, mode, base):
        for ad, dt in writes(words, script, base): card.w(ad, dt)
        q = card.ask(b"G" + bytes([mode]), 15, 10.0); assert q[0:1] == b"Q", q; return q
    def upload(fr):
        n = len(fr); data = b''.join(x.to_bytes(4, 'big') for x in fr)
        r = card.ask(b"U" + n.to_bytes(2, 'big') + data, 3, 30.0); return r[0:1] == b"U" and int.from_bytes(r[1:3], 'big') == n
    def play(route, n):
        r = card.ask(b"P" + bytes([route]) + n.to_bytes(2, 'big'), 6, 30.0); assert r[0:1] == b"P", r
        return r[1], int.from_bytes(r[2:4], 'big'), int.from_bytes(r[4:6], 'big')
    def readback(n):
        r = card.ask(b"Y" + n.to_bytes(2, 'big'), 1 + 4 * n, 30.0); assert r[0:1] == b"Y", r
        return [int.from_bytes(r[1 + 4 * i:5 + 4 * i], 'big') for i in range(n)]
    def chk(name, ok, info='', first=True):
        nonlocal bad; bad += not ok
        if first or not ok: say('%-72s %s %s' % (name, 'OK' if ok else 'FAILED', info))
    for rd_ in range(rounds):
        rnd = random.Random(2091 + rd_); first = rd_ == 0
        FA = [0xFFFFFFFF, 0x00000000, 0x80000001] + [rnd.getrandbits(32) for _ in range(509)]
        FB = [rnd.getrandbits(32) for _ in range(300)]; FC = [rnd.getrandbits(32) for _ in range(5)]
        setup({0: 0x12345678}, [rt.ent(0, 6, 3, 1)], 0x10, 0)
        setup({2: 0x0BADF00D}, [rt.ent(3, 6, 9, 1)], 0x18, 1)
        chk('U 512 frames', upload(FA), '', first)
        st, cnt, clk = play(0, 512); chk('P route 0, 512 frames: status 0, 512 played', (st, cnt) == (0, 512), 'clocks %d (%.1f a frame, %.0f frames a second at 27 MHz)' % (clk, clk / 512.0, 512 * 27e6 / max(clk, 1)), first)
        chk('Y 512: the receive RAM equals the frames sent', readback(512) == FA, '', first)
        chk('U 300 frames', upload(FB), '', first)
        st, cnt, clk = play(1, 300); chk('P route 1, 300 frames: status 0, 300 played', (st, cnt) == (0, 300), 'clocks %d' % clk, first)
        chk('Y 300: equal', readback(300) == FB, '', first)
        chk('P route 5 (no record): refused', play(5, 3)[0] == 1, '', first)
        chk('P route 0 with n = 0: refused', play(0, 0)[0] == 1, '', first)
        chk('P route 0 with n = 600: refused', play(0, 600)[0] == 1, '', first)
        setup({0: 0x11111111}, [rt.ent(0, 6, 3, 1)], 0x00, 0)
        chk('U 5 frames, P after a plain run (route not held): refused', upload(FC) and play(0, 5)[0] == 1, '', first)
        setup({0: 0x22222222}, [rt.ent(0, 6, 3, 1)], 0x10, 0)
        st, cnt, clk = play(0, 5); chk('P after a fresh HOLD run: 5 frames, status 0', (st, cnt) == (0, 5), '', first)
        chk('Y 5: the frames uploaded before are played now', readback(5) == FC, '', first)
    say('STREAM CARD RESULT %s checks=%d bad=%d' % ('PASS' if not bad else 'FAIL', rounds * 12, bad))
    open(os.path.join(HERE, 'wfstream_card_results.txt'), 'a').write('\n'.join(out) + '\n'); sys.exit(1 if bad else 0)
if __name__ == '__main__': main()
