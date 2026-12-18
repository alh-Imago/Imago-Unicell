#!/usr/bin/env python3
"""wfsrcid_card_v3.py (ledger #2080): wfsrcid_card_v2.py (left as is) with the group C verdict taken from the twin: the card run of #2080 showed that the same runs refuse by port 6 (the ID in the entry) as by port 7, same failing header, so a run that port 7 and its port 6 twin both refuse at the same header is a ROUTING refusal of the fabric (reported, not a failure of the in-band ID); a run counts as a failure only when port 7 and the twin differ, or both lock and the word or sink is wrong. Was wfsrcid_card_v2.py (ledger #2079): wfsrcid_card_v1.py (left as is) plus a TWIN of every group C run: the same sources and IDs by header port 6 (the ID in the entry, config bit 14 clear, plain words), run right after it, and a list of the runs that did not lock (sources, IDs, failing header, whether the twin locked). Reason: on the first card run (#2079) group C passed up to 6 sources and failed in 1 of 10 runs at 7 and 4 of 10 at 8, while groups A, B, D, E were all right; the twin tells a routing refusal (the same runs fail by port 6) from a fault of the in-band ID (only port 7 fails). Was wfsrcid_card_v1.py (ledger #2078): the card suite for the DESTINATION ID IN THE SOURCE'S OWN STREAM (gen_grid_v26 --anysink --idcell --srcid, 16 x 4 plugboard). Was wfid_card_v2.py (ledger #2035, left as is), whose groups it repeats with header port 7: the header entry names only the source; the ID is the low byte of the source's word, and config bit 14 makes the sources strip it (the stream starts at bit 8). The sinks hold their IDs in their table word (bits 24:16), as before.
  python3 wfsrcid_card_v1.py PORT [--seeds 10]     on the card (design loaded)
  python3 wfsrcid_card_v1.py --sim [--seeds 2]     the same suite on the RTL simulation of the same grid
Each source k streams word(k) = ((0xA0 + k) << 8) | ((k * 37 + 11) & 255) (16 bits) after its ID byte. Tests:
 A  by in-band ID: every source to every ID alone (64 runs): all locked, the word right (the ID byte not in it), and the sink cell the card reports is the one the RAM table says.
 B  re-pointing: the host rewrites the sinks' table words (rotated by one, reversed, one pair swapped); the IDs in the streams do not change and the same grid follows (8 routes each).
 C  several at once: m sources (m = 2 .. 8, seeds), each carrying a different ID: all locked, the last word right, the last sink the one its ID names.
 D  refusals: an ID in no table word, an ID taken by an earlier header, an ID word written on a wire cell: all refused (status bit 0 clear, the failing header number right).
 E  mixed and old: port 6 (ID in the entry) and port 7 in one run (config bit 14 set), and a plain port 6 run with bit 14 clear and a plain word (the stream starts at bit 0): 8 runs.
Results are appended to wfsrcid_card_results.txt (card) or wfsrcid_card_results_sim.txt (--sim)."""
import os, sys, random, datetime
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
W, H, N = 16, 4, 16
B14 = 1 << 14
INS = [2 * i for i in range(8)]; OUTS = [(H - 1) * W + 2 * j + 1 for j in range(8)]; BASEMAP = {i: OUTS[i] for i in range(8)}
def word(c): return ((0xA0 + c) << 8) | ((c * 37 + 11) & 255)
def table_words(m): 
    cid = {c: i for i, c in m.items()}
    return [(0x40 + c, ((0x100 | cid[c]) << 16) if c in cid else 0) for c in range(W * H)]      # the sink's own ID sits in its table word
class Prog:
    """each case = (table dict, [(src, id, port)], bits, flags): port 7 = the ID is the low byte of the source word, port 6 = the ID in the entry; bits = config bits (bit 14 = the sources strip the ID byte)"""
    def __init__(self, cases): self.cases = cases
    def fixed(self): return []
    def per_run(self, sid, _):
        tab, L, bits = self.cases[sid][:3]; last = len(L) - 1
        words = {}
        for s_, i_, p_ in L: words[s_] = ((word(s_) << 8) | (i_ & 255)) if bits & B14 else word(s_)
        sw = [(0x80 + k, words.get(k, 0)) for k in range(W * H) if k in INS]
        ents = [(h, (s << 8) | (p << 18) | (0 if p == 7 else i) | ((1 << 31) if h == last else 0)) for h, (s, i, p) in enumerate(L)]
        return table_words(tab) + sw + [(0xC0, 15 | bits)] + ents
    def expect(self, sid, _): return word(self.cases[sid][1][-1][0])
def build_cases(seeds):
    C = []; meta = []
    twin = []
    for s in INS:
        for i in range(8): C.append((BASEMAP, [(s, i, 7)], B14)); meta.append(('A', BASEMAP[i], None))
    rot = {i: OUTS[(i + 1) % 8] for i in range(8)}; rev = {i: OUTS[7 - i] for i in range(8)}; sw = dict(BASEMAP); sw[2], sw[5] = OUTS[5], OUTS[2]
    for tab in (rot, rev, sw):
        for k in range(8): C.append((tab, [(INS[k], (k * 3) % 8, 7)], B14)); meta.append(('B', tab[(k * 3) % 8], None))
    for m in range(2, 9):
        for sd in range(seeds):
            rnd = random.Random(500 + sd); I = rnd.sample(range(8), m); J = rnd.sample(range(8), m)
            C.append((BASEMAP, [(INS[i], j, 7) for i, j in zip(I, J)], B14)); meta.append(('C', BASEMAP[J[-1]], m)); C.append((BASEMAP, [(INS[i], j, 6) for i, j in zip(I, J)], 0)); meta.append(('T', BASEMAP[J[-1]], m))
    C.append(({i: BASEMAP[i] for i in range(7)}, [(0, 7, 7)], B14)); meta.append(('D', None, 0))
    C.append((BASEMAP, [(0, 2, 7), (2, 2, 7)], B14)); meta.append(('D', None, 1))
    bad = dict(BASEMAP); bad[4] = 1; C.append((bad, [(0, 4, 7)], B14)); meta.append(('D', None, 0))
    for a, b in ((0, 3), (2, 5), (4, 1), (6, 7)):      # E: port 7 then port 6 in one run
        C.append((BASEMAP, [(INS[a], b, 7), (INS[b], (b + 3) % 8, 6)], B14)); meta.append(('E', BASEMAP[(b + 3) % 8], None))
    for a, b in ((1, 2), (3, 6), (5, 0), (7, 4)):      # E: plain port 6, bit 14 clear, plain word
        C.append((BASEMAP, [(INS[a], b, 6)], 0)); meta.append(('E', BASEMAP[b], None))
    return C, meta
def main():
    a = sys.argv[1:]; sim = '--sim' in a; seeds = int(a[a.index('--seeds') + 1]) if '--seeds' in a else (2 if sim else 10)
    C, meta = build_cases(seeds); prog = Prog(C); out = []
    def say(s): print(s, flush=True); out.append(s)
    if sim:
        import wfgrid_sim_v24 as simm
        kinds = ''.join('S' if c in INS else 'K' if c in OUTS else 'W' for c in range(W * H)); d = simm.Design(W, H, kinds=kinds, watch=40, anysink=True, idcell=True, srcid=True)
        import functools; d._exec = functools.partial(d._exec, timeout=7200)   # about 170 runs: well over the default 900 s
        R = d.run(prog, [(i, 0) for i in range(len(C))]); src = 'RTL simulation of the grid'
    else:
        import wfgrid_host_v1 as v1, wfgrid_host_v3 as v3
        port = next((x for x in a if not x.startswith('--') and not x.isdigit()), '/dev/ttyUSB1'); card = v3.Card(v1.Port(port)); v1.show_id(card)
        R = []
        for sid in range(len(C)):
            for ad, dt in prog.per_run(sid, 0): card.w(ad, dt)
            R.append(card.go(0))
        src = 'card %s' % port
    say('== in-band ID test, plugboard %d x %d, sink IDs 0..7 held by the sink cells themselves, the ID in the first byte of the source word (header port 7), %s, %s ==' % (W, H, src, datetime.datetime.now().strftime('%Y-%m-%d %H:%M')))
    def good(i, r): return bool(r['status'] == 3 and not r['stalled'] and r['word'] == prog.expect(i, 0))
    fails = 0
    for grp, title in (('A', 'A  by in-band ID, every source to every ID alone'), ('B', 'B  table re-pointed by the host, same grid'), ('E', 'E  port 6 and port 7 mixed, and the old format')):
        idx = [i for i, m in enumerate(meta) if m[0] == grp]; ok = [i for i in idx if good(i, R[i]) and R[i]['sink'] == meta[i][1]]
        say('%s: %d of %d lock, deliver the right word and end at the sink the table names; header phase %d to %d clocks' % (title, len(ok), len(idx), min(R[i]['setup'] for i in idx), max(R[i]['setup'] for i in idx)))
        for i in idx:
            if i not in ok: say('   FAILED case %d: source %d: status %d sink %d (table says %s) word %04x' % (i, C[i][1][0][0], R[i]['status'], R[i]['sink'], meta[i][1], R[i]['word'])); fails += 1
    for m in range(2, 9):
        idx = [i for i, mm in enumerate(meta) if mm[0] == 'C' and mm[2] == m]; locked = sum(1 for i in idx if R[i]['status'] & 1); okc = sum(1 for i in idx if good(i, R[i]) and R[i]['sink'] == meta[i][1])
        same = [i for i in idx if not (R[i]['status'] & 1) and not (R[i + 1]['status'] & 1) and R[i]['fail'] == R[i + 1]['fail']]
        say('C  several at once, %d sources with different IDs, %d seeds: all %d locked in %d runs; the last word right and the last sink right in %d runs; refused by the fabric (the port 6 twin refuses at the same header): %d runs' % (m, len(idx), m, locked, okc, len(same))); fails += len(idx) - okc - len(same)
    for m in range(2, 9):
        idx = [i for i, mm in enumerate(meta) if mm[0] == 'T' and mm[2] == m]; locked = sum(1 for i in idx if R[i]['status'] & 1); okc = sum(1 for i in idx if good(i, R[i]) and R[i]['sink'] == meta[i][1])
        say('T  twin of C by port 6 (ID in the entry), %d sources, %d seeds: all %d locked in %d runs; the last word right and the last sink right in %d runs' % (m, len(idx), m, locked, okc))
    for i in [i for i, mm in enumerate(meta) if mm[0] == 'C' and not (R[i]['status'] & 1)]:
        r, t = R[i], R[i + 1]; say('   not locked: %d sources %s: port 7 status %d failing header %d; the twin by port 6: status %d failing header %d' % (len(C[i][1]), [(s_, i_) for s_, i_, p_ in C[i][1]], r['status'], r['fail'], t['status'], t['fail']))
    for i in [i for i, mm in enumerate(meta) if mm[0] == 'D']:
        r = R[i]; ok = bool(not r['status'] & 1 and r['fail'] == meta[i][2]); fails += not ok
        say('D  refusal case %d: status %d, failing header %d (expected %d): %s' % (i - len(C) + 3, r['status'], r['fail'], meta[i][2], 'OK' if ok else 'FAILED'))
    say('SRCID TEST RESULT %s failures=%d' % ('PASS' if not fails else 'FAIL', fails))
    open(os.path.join(HERE, 'wfsrcid_card3_results_sim.txt' if sim else 'wfsrcid_card3_results.txt'), 'a').write('\n'.join(out) + '\n')
    sys.exit(1 if fails else 0)
if __name__ == '__main__': main()
