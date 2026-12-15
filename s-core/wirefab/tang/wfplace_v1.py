#!/usr/bin/env python3
"""wfplace_v1.py (ledger #2024): put a Program (wfprog_v3.py) on the cells of a general grid build and check it in the RTL simulation of that build (wfgrid_sim_v6, the simulation that matched the card in #2013, #2015).
Cell kinds give the roles a cell can host: W none, S source, K sink, I source+sink, C core, F core+source+sink; at most one core, one source and one sink per cell (a core and a source may share an F cell: the multiplier does).
place(): greedy and seeded: the sink cell first, then the last core near it, then each producer near the cell that consumes it (distance plus a random jitter); `tries` seeds, each tried in the simulation with `inputs` word sets; the first that gives the right sink word in every run wins."""
import os, sys, random
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
from wfprog_v3 import Program, PlacedProgram
CAPS = {'W': '', 'S': 's', 'K': 'k', 'I': 'sk', 'C': 'c', 'F': 'csk'}
def dist(c, d, W):
    q1, r1, q2, r2 = c % W, c // W, d % W, d // W; dq, dr = q2 - q1, r2 - r1; return max(abs(dq), abs(dr), abs(dq + dr))
def role_of(prog, nm): return 'c' if prog.nodes[nm]['kind'] == 'core' else 's'
def fits(prog, place, sink_cell, kinds):
    """None if the placement is allowed on this word map, else the reason"""
    used = {}
    for nm, c in list(place.items()) + [(None, sink_cell)]:
        if not 0 <= c < len(kinds): return 'cell %d is not on the grid' % c
        r = 'k' if nm is None else role_of(prog, nm)
        if r not in CAPS[kinds[c]]: return 'cell %d (kind %s) cannot host a %s' % (c, kinds[c], {'c': 'core', 's': 'source', 'k': 'sink'}[r])
        if (c, r) in used: return 'cell %d hosts two %ss' % (c, {'c': 'core', 's': 'source', 'k': 'sink'}[r])
        used[(c, r)] = 1
    return None
def place(prog, W, H, kinds, seed, blocked=()):
    rnd = random.Random(seed); n = W * H; used = set((c, ro) for c in blocked for ro in 'csk')
    def pick(role, near):
        c_ = [c for c in range(n) if role in CAPS[kinds[c]] and (c, role) not in used]
        if not c_: return None
        c = min(c_, key=lambda c: (dist(c, near, W) if near is not None else 0) + rnd.random() * 2.5); used.add((c, role)); return c
    sc = pick('k', None)
    if sc is None: return None
    pl = {}
    def go(nm, near):
        c = pick(role_of(prog, nm), near)
        if c is None: return False
        pl[nm] = c
        return all(go(i, c) for i in prog.nodes[nm]['ins'])
    return (pl, sc) if go(prog.sink, sc) else None
def sample_inputs(prog, k, seed=7):
    rnd = random.Random(seed); m = (1 << prog.width) - 1; sets = []
    for i in range(k):
        mode = i % 4; s = {}
        for nm in prog.free_sources:
            w = prog.nodes[nm]['word']
            s[nm] = w if w is not None and i == 0 else (0 if mode == 1 else m if mode == 2 else rnd.randrange(m + 1))
        sets.append(s)
    return sets
def cells_of(place, sink_cell): return sorted(set(place.values()) | {sink_cell})
def preload(prog, W, H, kinds, locks=(1, 1), lockmap=None, watch=40, tries=12, ninputs=6, say=print, first_seed=1, keep=1):
    import wfgrid_sim_v6 as simm
    d = simm.Design(W, H, kinds=kinds, watch=watch, locks=tuple(locks), lockmap=lockmap); inputs = sample_inputs(prog, ninputs); found = []
    # pass 1: alternatives that avoid the role cells of the ones already found (so one dead cell cannot take all of them); pass 2 (only if still short): any
    for avoid in (True, False):
        for seed in range(first_seed, first_seed + tries):
            if len(found) >= keep: break
            if any(f['seed'] == seed for f in found): continue
            blocked = set(c for f in found for c in cells_of(f['place'], f['sink_cell'])) if avoid else ()
            r = place(prog, W, H, kinds, seed, blocked)
            if r is None: say('  seed %d: no cell for every node%s' % (seed, ' away from the earlier placements' if avoid and found else '')); continue
            pl, sc = r
            if any(f['place'] == pl and f['sink_cell'] == sc for f in found): continue
            pp = PlacedProgram(prog, pl, sc, W, H, inputs); res = d.run(pp, [(i, 0) for i in range(len(inputs))]); good = sum(1 for q in res if q['ok'])
            st = sorted(set(q['status'] for q in res)); say('  seed %d: cells %s, sink cell %d: %d of %d runs right (status %s, header %s clocks)' % (seed, ' '.join('%s@%d' % kv for kv in pl.items()), sc, good, len(res), '/'.join(map(str, st)), '-'.join(str(q['setup']) for q in res[:1])))
            if good == len(res): found.append(dict(place=pl, sink_cell=sc, seed=seed, inputs=inputs, runs=len(res), tries=seed - first_seed + 1))
        if len(found) >= keep: break
    return found or None
if __name__ == '__main__': print(__doc__)
