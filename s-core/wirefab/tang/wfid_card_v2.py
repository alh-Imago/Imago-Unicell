#!/usr/bin/env python3
"""wfid_card_v2.py (ledger #2035): wfid_card_v1.py (left as is) for a plugboard built with gen_grid_v12 --anysink --idcell: the sinks hold their IDs themselves (bits 24:16 of their table word 0x40 + cell) and the scout carries the ID (header port 6). Was wfid_card_v1.py (ledger #2033): the ID test for a plugboard built with gen_grid_v11 --anysink --idtab 16 (wfid16x4: 16 x 4, 8 sources S at cells 0 2 .. 14 on the top row, 8 sinks K at cells 49 51 .. 63 on the bottom row, sink IDs 0..7 held by the sink cells themselves).
  python3 wfid_card_v1.py PORT [--seeds 10]     on the card (design loaded)
  python3 wfid_card_v1.py --sim [--seeds 10]    the same suite on the RTL simulation of the same grid (the numbers to compare the card with)
Each source k streams the 16-bit word ((0xA0 + k) << 8) | ((k * 37 + 11) & 255): the high byte is a tag that travels with the data. Tests:
 A  by ID: every source to every ID alone (64 runs): all locked, the word right, and the sink cell the card reports is the one the RAM table says.
 B  re-pointing: the host rewrites the table words (rotated by one, reversed, one pair swapped) and the same grid follows (8 routes each, the sink cell checked).
 C  any sink: m sources at once (m = 2 .. 8, seeds), headers with bit 21: all locked, last word right.
 D  refusals: an ID not in the table, an ID taken by an earlier header, an ID word written on a wire cell (no sink there, nobody answers): all refused (status bit 0 clear, the failing header number right).
Results are appended to wfid_card_results.txt (card) or wfid_card_results_sim.txt (--sim)."""
import os, sys, random, datetime
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
W, H, N = 16, 4, 16
INS = [2 * i for i in range(8)]; OUTS = [(H - 1) * W + 2 * j + 1 for j in range(8)]; BASEMAP = {i: OUTS[i] for i in range(8)}
def word(c): return ((0xA0 + c) << 8) | ((c * 37 + 11) & 255)
def table_words(m): 
    cid = {c: i for i, c in m.items()}
    return [(0x40 + c, ((0x100 | cid[c]) << 16) if c in cid else 0) for c in range(W * H)]      # the sink's own ID sits in its table word
class Prog:
    """each case = (table dict, [(src, id or None)], kind): kind 'id' = port 6, the scout carries the ID, 'any' = port 2 with bit 21"""
    def __init__(self, cases): self.cases = cases
    def fixed(self): return [(0x80 + k, word(k) if k in INS else 0) for k in range(W * H)] + [(0xC0, 15)]
    def per_run(self, sid, _):
        tab, L, kind = self.cases[sid][:3]; last = len(L) - 1
        ents = [(h, (s << 8) | ((6 << 18) | i if kind == 'id' else (2 << 18) | (1 << 21)) | ((1 << 31) if h == last else 0)) for h, (s, i) in enumerate(L)]
        return table_words(tab) + ents
    def expect(self, sid, _): return word(self.cases[sid][1][-1][0])
def build_cases(seeds):
    C = []; meta = []
    for s in INS:
        for i in range(8): C.append((BASEMAP, [(s, i)], 'id')); meta.append(('A', BASEMAP[i], None))
    rot = {i: OUTS[(i + 1) % 8] for i in range(8)}; rev = {i: OUTS[7 - i] for i in range(8)}; sw = dict(BASEMAP); sw[2], sw[5] = OUTS[5], OUTS[2]
    for tab in (rot, rev, sw):
        for k in range(8): C.append((tab, [(INS[k], (k * 3) % 8)], 'id')); meta.append(('B', tab[(k * 3) % 8], None))
    for m in range(2, 9):
        for sd in range(seeds):
            rnd = random.Random(500 + sd); I = rnd.sample(range(8), m); C.append((BASEMAP, [(INS[i], None) for i in I], 'any')); meta.append(('C', None, m))
    C.append(({i: BASEMAP[i] for i in range(7)}, [(0, 7)], 'id')); meta.append(('D', None, 0))
    C.append((BASEMAP, [(0, 2), (2, 2)], 'id')); meta.append(('D', None, 1))
    bad = dict(BASEMAP); bad[4] = 1; C.append((bad, [(0, 4)], 'id')); meta.append(('D', None, 0))
    return C, meta
def main():
    a = sys.argv[1:]; sim = '--sim' in a; seeds = int(a[a.index('--seeds') + 1]) if '--seeds' in a else 10
    C, meta = build_cases(seeds); prog = Prog(C); out = []
    def say(s): print(s, flush=True); out.append(s)
    if sim:
        import wfgrid_sim_v10 as simm
        kinds = ''.join('S' if c in INS else 'K' if c in OUTS else 'W' for c in range(W * H)); d = simm.Design(W, H, kinds=kinds, watch=40, anysink=True, idcell=True)
        import functools; d._exec = functools.partial(d._exec, timeout=7200)   # about 170 runs: well over the default 900 s
        R = d.run(prog, [(i, 0) for i in range(len(C))]); src = 'RTL simulation of the grid'
    else:
        import wfgrid_host_v1 as v1, wfgrid_host_v3 as v3
        port = next((x for x in a if not x.startswith('--') and not x.isdigit()), '/dev/ttyUSB1'); card = v3.Card(v1.Port(port)); v1.show_id(card)
        for ad, dt in prog.fixed(): card.w(ad, dt)
        R = []
        for sid in range(len(C)):
            for ad, dt in prog.per_run(sid, 0): card.w(ad, dt)
            R.append(card.go(0))
        src = 'card %s' % port
    say('== ID test, plugboard %d x %d, sink IDs 0..7 held by the sink cells themselves, %s, %s ==' % (W, H, src, datetime.datetime.now().strftime('%Y-%m-%d %H:%M')))
    def good(i, r): return bool(r['status'] == 3 and not r['stalled'] and r['word'] == prog.expect(i, 0))
    fails = 0
    for grp, title in (('A', 'A  by ID, every source to every ID alone'), ('B', 'B  table re-pointed by the host, same grid')):
        idx = [i for i, m in enumerate(meta) if m[0] == grp]; ok = [i for i in idx if good(i, R[i]) and R[i]['sink'] == meta[i][1]]
        say('%s: %d of %d lock, deliver the right word and end at the sink the table names; header phase %d to %d clocks' % (title, len(ok), len(idx), min(R[i]['setup'] for i in idx), max(R[i]['setup'] for i in idx)))
        for i in idx:
            if i not in ok: say('   FAILED case %d: source %d: status %d sink %d (table says %s) word %04x' % (i, C[i][1][0][0], R[i]['status'], R[i]['sink'], meta[i][1], R[i]['word'])); fails += 1
    k = 0
    for m in range(2, 9):
        idx = [i for i, mm in enumerate(meta) if mm[0] == 'C' and mm[2] == m]; locked = sum(1 for i in idx if R[i]['status'] & 1); okc = sum(1 for i in idx if good(i, R[i]))
        say('C  any sink, %d at once, %d seeds: all %d locked in %d runs; the last word right in %d runs' % (m, len(idx), m, locked, okc)); fails += len(idx) - okc
    for i in [i for i, mm in enumerate(meta) if mm[0] == 'D']:
        r = R[i]; ok = bool(not r['status'] & 1 and r['fail'] == meta[i][2]); fails += not ok
        say('D  refusal case %d: status %d, failing header %d (expected %d): %s' % (i - len(C) + 3, r['status'], r['fail'], meta[i][2], 'OK' if ok else 'FAILED'))
    say('ID TEST RESULT %s failures=%d' % ('PASS' if not fails else 'FAIL', fails))
    open(os.path.join(HERE, 'wfid_card2_results_sim.txt' if sim else 'wfid_card2_results.txt'), 'a').write('\n'.join(out) + '\n')
    sys.exit(1 if fails else 0)
if __name__ == '__main__': main()
