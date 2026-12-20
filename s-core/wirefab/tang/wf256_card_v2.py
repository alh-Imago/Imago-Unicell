# wf256_card_v2.py (ledger #2138): wf256_card_v1.py (left as is) with the disjoint check of M1 made per lock bank (as in the fail-over suites) and the overlap counts printed.
#!/usr/bin/env python3
"""wf256_card_v1.py (ledger #2136): the 32 x 8 plugboard card (256 cells, 4 banks, gen_grid_v39 --ram10; build with --hold --routes --stream --sharedbuf --cells --killable --failmap --cellstate [--tol]), host side wfp256_v1.py.
  P1  the page command answers for pages 0, 1, 2
  R1  source 0 -> ID 32 (cell 255, the far corner)           status 3, sink 255, word
  R2  source 31 -> ID 1 (cell 224)                           status 3, sink 224
  R3  left source 96 -> right sink 127 (ID 35)               status 3, sink 127
  R4  top source 5 -> ID 38 (right column cell 223)          status 3, sink 223
  M1  HOLD: three headers in ONE run: 0 -> ID 32, 1 -> ID 31, 2 -> ID 30; the table holds three routes, cell lists are disjoint
  K1  a path cell of route 0 (the last bank) killed: the route goes round, status 3
  K2  the sink 255 killed: the run fails, failure map valid, dead [255]; revive (L): the run works again
  python3 wf256_card_v1.py PORT
Results are appended to wf256_card_v2_results.txt."""
import os, sys, datetime
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import wfroutes_v1 as rt, wfroutes_card_16x8_v1 as rc, wfp256_v1 as p, wfbank_host_v2 as bk
p.SLEN = rt.h.SLEN
def main():
    a = sys.argv[1:]
    import wfgrid_host_v1 as v1, wfgrid_host_v3 as v3
    port = next((x for x in a if not x.startswith('--')), '/dev/ttyUSB1'); raw = v3.Card(v1.Port(port)); v1.show_id(raw); card = p.PageCard(raw)
    out = []; bad = 0
    def say(s): print(s, flush=True); out.append(s)
    say('== 256-cell test, plugboard 32 x 8, card %s, %s ==' % (port, datetime.datetime.now().strftime('%Y-%m-%d %H:%M')))
    def zed(): assert raw.ask(b'Z', 1, 5.0) == b'Z'
    def check(name, ok, info=''):
        nonlocal bad; bad += not ok; say('%-62s %s  %s' % (name, 'OK' if ok else 'FAILED', info))
    def run(words, heads, rd, mode=rt.h.HOLD, sinks=True):
        for ad, dt in p.writes(words, heads, rd, 0, sinks): card.w(ad, dt)
        q = raw.ask(b'G' + bytes([mode]), 15, 10.0); assert q[0:1] == b'Q', q
        return dict(status=q[1] & 15, word=int.from_bytes(q[2:6], 'big'), sink=q[12], headers=q[10], fail=q[11])
    # P1
    pg = []
    for pgn in (0, 1, 2, 0): card.page = None; card.set_page(pgn); pg.append(pgn)
    check('P1 the page command answers (0, 1, 2, 0)', pg == [0, 1, 2, 0], str(pg))
    def one(name, src, snk):
        zed(); wd = rt.h.A(1); q = run({src: (wd, 1)}, [rt.h.ent(src, 6, p.id_of(snk), 1)], snk)
        check(name, q['status'] == 3 and q['sink'] == snk and q['word'] == wd, 'status %d sink %d word %08x headers %d fail %d' % (q['status'], q['sink'], q['word'], q['headers'], q['fail']))
    one('R1 source 0 -> ID 32 (sink 255)', 0, 255)
    one('R2 source 31 -> ID 1 (sink 224)', 31, 224)
    one('R3 left source 96 -> right sink 127', 96, 127)
    one('R4 top source 5 -> right sink 223', 5, 223)
    # M1
    zed(); words = {0: (rt.h.A(1), 1), 1: (rt.h.B(2), 1), 2: (rt.h.C(3), 1)}
    heads = [rt.h.ent(0, 6, p.id_of(255), 0), rt.h.ent(1, 6, p.id_of(254), 0), rt.h.ent(2, 6, p.id_of(253), 1)]
    q = run(words, heads, 255); t = rc.table(raw.ask(b'T', 25, 5.0))
    lists = [bk.cell_list2(raw, n, p.NB) for n in range(3)]
    heldo = heldc = 0; disj = True; ov_or = ov_cat = 0
    for fl, orw, cat in lists:
        ov_or += bin(heldo & orw).count('1'); ov_cat += bin(heldc & cat).count('1'); heldo |= orw; heldc |= cat
    disj = ov_cat == 0   # two routes may cross in one cell (one in each lock bank, A and B); the same cell AND the same bank twice would be a fault (as in the 16 x 4 / 16 x 8 fail-over suites)
    check('M1 three headers in one run: three routes held, no lock slot used twice', q['status'] == 3 and len(t) == 3 and disj and all(orw for fl, orw, cat in lists), 'status %d headers %d table %s; cells per route %s; cells shared by routes (any bank) %d, same bank twice %d' % (q['status'], q['headers'], t, [bin(orw).count('1') for fl, orw, cat in lists], ov_or, ov_cat))
    # K1
    zed(); q = run({0: (rt.h.A(1), 1)}, [rt.h.ent(0, 6, p.id_of(255), 1)], 255); fl, wide, cat = bk.cell_list2(raw, 0, p.NB)
    cells = sorted(c for c in range(p.NC) if (wide >> c) & 1); late = [c for c in cells if c >= 192]
    if not cells: check('K1 the cell list of route 0 is empty', False, 'cannot choose a path cell'); cells = [100]
    victim = late[len(late) // 2] if late else cells[len(cells) // 2]
    zed(); bk.kill(raw, {victim}, p.NB); q = run({0: (rt.h.A(1), 1)}, [rt.h.ent(0, 6, p.id_of(255), 1)], 255, sinks=False)
    fl, wide2, cat2 = bk.cell_list2(raw, 0, p.NB); dm, ep = bk.dead(raw, p.NB)
    check('K1 path cell %d (bank %d) killed: the route goes round' % (victim, victim // 64), q['status'] == 3 and q['sink'] == 255 and not (wide2 >> victim) & 1 and bk.cells_of(dm, p.NC) == {victim}, 'status %d sink %d dead %s epoch %d' % (q['status'], q['sink'], sorted(bk.cells_of(dm, p.NC)), ep))
    # K2
    zed(); bk.kill(raw, {255}, p.NB); q = run({0: (rt.h.A(1), 1)}, [rt.h.ent(0, 6, p.id_of(255), 1)], 255, sinks=False); x = bk.failmap(raw, p.NB); dm, ep = bk.dead(raw, p.NB)
    check('K2 sink 255 killed: the run fails, failure map valid', q['status'] != 3 and x['valid'] == 1 and x['source'] == 0 and bk.cells_of(dm, p.NC) == {255}, 'status %d valid %d answered %d marked %d dead %s' % (q['status'], x['valid'], x['answered'], len(bk.cells_of(x['marked'], p.NC)), sorted(bk.cells_of(dm, p.NC))))
    bk.revive(raw, {255}, p.NB); zed(); q = run({0: (rt.h.A(1), 1)}, [rt.h.ent(0, 6, p.id_of(255), 1)], 255, sinks=False)
    check('K3 revive 255 (L), Z, run again', q['status'] == 3 and q['sink'] == 255, 'status %d sink %d' % (q['status'], q['sink']))
    zed()
    say('WF256 CARD RESULT %s checks=9 bad=%d' % ('PASS' if not bad else 'FAIL', bad))
    open(os.path.join(HERE, 'wf256_card_v2_results.txt'), 'a').write('\n'.join(out) + '\n'); sys.exit(1 if bad else 0)
if __name__ == '__main__': main()
