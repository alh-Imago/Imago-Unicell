#!/usr/bin/env python3
"""wfcardcmd_v1.py (ledger #2119): the CARD COMMANDS of wffeat_cli_v10.py: small host commands that talk to a loaded 16 x 4 build (cells=on kill=on failmap=on cellstate=on for all of them; each command says what it needs). Nothing here is new hardware; every command is the serial protocol of ledgers #2101-#2118.
  status                     retired cells (mask), the version number (epoch), the route table
  lists                      the table and the cells of each held route
  kill CELLS                 retire the cells (K): they die at the first clock of the NEXT run
  revive CELLS | all         bring the chosen cells back (L), or all (Z)
  failmap                    read the failure map (X) of the last failed header and say what it means (dead source, unknown ID, cut-off region and its ring, destination answered)
  rebuild                    rebuild every held route from the route table alone: writes the config word and one header per route (port 2, the sink cell) and runs a HOLD run. The source words stay in the RAM as they are.
CELLS: numbers and ranges separated by commas, e.g. 39,40,54-56. A port is found by itself, or give port=/dev/ttyUSBn. The plugboard is 16 x 4 = 64 cells."""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
W, H = 16, 4
def parse_cells(s):
    out = set()
    for p in s.split(','):
        p = p.strip()
        if not p: continue
        if '-' in p: a, b = p.split('-', 1); out |= set(range(int(a), int(b) + 1))
        else: out.add(int(p))
    bad = [c for c in out if not 0 <= c < W * H]
    if bad: raise ValueError('cells %s are outside 0..%d' % (sorted(bad), W * H - 1))
    return out
def open_card(port):
    import wfgrid_host_v1 as v1, wfgrid_host_v3 as v3
    card = v3.Card(v1.Port(port)); return card
def mask_of(cs): return sum(1 << c for c in cs)
def read_table(card, rc):
    return rc.table(card.ask(b'T', 25, 5.0))
def read_lists(card, t):
    import wfcells_card_v1 as cc
    L = {}
    for n in sorted(t):
        c = card.ask(bytes([0x80 + n]), 19, 5.0)
        if c[0:1] != b'C' or c[1] != n: raise ValueError('cell list of route %d: unexpected reply %r (does this build have cells=on?)' % (n, c))
        L[n] = cc.cells_of(int.from_bytes(c[3:11], 'big') | int.from_bytes(c[11:19], 'big'))
    return L
def run(cmd, args, port, say):
    import wfroutes_v1 as rt, wfroutes_card_v1 as rc, wfcells_card_v1 as cc, wfcellstate_v1 as cs
    card = open_card(port)
    def kl(m, c): 
        if card.ask(c + m.to_bytes(8, 'big') + (0).to_bytes(2, 'big'), 1, 5.0) != c: raise ValueError('the card did not answer %s (build needs kill=on%s)' % (c.decode(), ', cellstate=on' if c == b'L' else ''))
    def mread():
        m = card.ask(b'M', 11, 5.0)
        if m[0:1] != b'M': raise ValueError('the card did not answer M (build needs cellstate=on)')
        return int.from_bytes(m[1:9], 'big'), int.from_bytes(m[9:11], 'big')
    if cmd == 'status':
        mask, ep = mread(); t = read_table(card, rc)
        say('retired cells: %s   epoch %d' % (sorted(cc.cells_of(mask)) or 'none', ep))
        say('route table: %s' % ({n: 'source %d -> sink %d%s' % (s, k, ', held' if h else '') for n, (s, k, h) in t.items()} or 'empty'))
    elif cmd == 'lists':
        t = read_table(card, rc); L = read_lists(card, t)
        for n in sorted(t): say('route %d: source %d -> sink %d%s: cells %s' % (n, t[n][0], t[n][1], ', held' if t[n][2] else '', sorted(L[n])))
        if not t: say('no routes')
    elif cmd == 'kill':
        cells = parse_cells(args[0]) if args else None
        if not cells: raise ValueError('kill CELLS')
        kl(mask_of(cells), b'K'); say('cells %s retired; they die at the first clock of the next run (run `status` for the epoch)' % sorted(cells))
    elif cmd == 'revive':
        if not args: raise ValueError('revive CELLS or revive all')
        if args[0] == 'all':
            if card.ask(b'Z', 1, 5.0) != b'Z': raise ValueError('the card did not answer Z')
            say('all cells revived')
        else:
            cells = parse_cells(args[0]); kl(mask_of(cells), b'L'); say('cells %s revived' % sorted(cells))
        mask, ep = mread(); say('retired now: %s   epoch %d' % (sorted(cc.cells_of(mask)) or 'none', ep))
    elif cmd == 'failmap':
        x = card.ask(b'X', 21, 5.0)
        if x[0:1] != b'X': raise ValueError('the card did not answer X (build needs failmap=on)')
        xd = dict(valid=x[1] >> 7, ans=(x[1] >> 6) & 1, src=x[3], marked=cc.cells_of(int.from_bytes(x[5:13], 'big')), locked=cc.cells_of(int.from_bytes(x[13:21], 'big')))
        if not xd['valid']: say('no failed header recorded (the last run had none, or the card was reset); the other fields are stale and ignored'); return
        ev, bl = cs.CellStates(W, H, cc.nbrs).read_failure(xd)
        say('failed header: source %d, destination %d; %d cells marked by the wave' % (x[3], x[4], len(xd['marked'])))
        say('reading: %s' % ev); say('cells to blame: %s' % (sorted(bl) or 'none'))
        if xd['ans']: say('the destination answered: retry the same header once (a second failure = the sink is dead; see wfcellstate_v2.py)')
    elif cmd == 'rebuild':
        t = read_table(card, rc)
        if not t: raise ValueError('the route table is empty: nothing to rebuild')
        routes = sorted(t.items()); ents = [rt.h.ent(s, 2, k, 1 if i == len(routes) - 1 else 0) for i, (n, (s, k, hh)) in enumerate(routes)]
        for ad, dt in [(0xC0, rt.h.SLEN | (0 << 16))] + [(i, e) for i, e in enumerate(ents)]: card.w(ad, dt)
        q = card.ask(b'G' + bytes([rt.h.HOLD]), 15, 10.0)
        if q[0:1] != b'Q': raise ValueError('unexpected reply to G: %r' % q)
        t2 = read_table(card, rc); st, nh, fl = q[1] & 15, q[10], q[11]
        say('rebuilt %d routes from the table: status %d, headers %d, failures %d; table now %s' % (len(routes), st, nh, fl, {n: (s, k, h) for n, (s, k, h) in t2.items()}))
        if st != 3 or fl: say('the rebuild did not complete: read `failmap`')
    else: raise ValueError('unknown card command %r' % cmd)
