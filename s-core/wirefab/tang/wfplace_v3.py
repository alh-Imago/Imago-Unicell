#!/usr/bin/env python3
"""wfplace_v3.py (ledger #2045): wfplace_v2.py (left as is) for wfprog_v5: the tapped core (`sink2 X`) can be ANY core: it is put on a fork cell (the seeds rotate through the fork cells), the rest of the program is placed around it as before, and the second sink goes near the tapped core. A tap on the result core is placed exactly as in wfplace_v2.
wfplace_v2.py (ledger #2041): wfplace_v1.py (left as is) plus the FORK: a program with `sink2 X` (wfprog_v4.py) is placed with its result core on one of the FORK CELLS of the build (forkcells=[...], the cells that carry wf_mut2_v14) and gets a second sink cell near it; place() returns (place, sink_cell, sink2_cell) for such a program (sink2_cell is None otherwise), preload() checks it in the RTL simulation of the fork grid (wfgrid_sim_v11) and keeps sink2_cell in each placement. Programs without sink2 are placed and checked exactly as in wfplace_v1 (same seeds, same cells).
wfplace_v1.py (ledger #2024): put a Program (wfprog_v3.py) on the cells of a general grid build and check it in the RTL simulation of that build (wfgrid_sim_v6, the simulation that matched the card in #2013, #2015).
Cell kinds give the roles a cell can host: W none, S source, K sink, I source+sink, C core, F core+source+sink; at most one core, one source and one sink per cell (a core and a source may share an F cell: the multiplier does).
place(): greedy and seeded: the sink cell first, then the last core near it, then each producer near the cell that consumes it (distance plus a random jitter); `tries` seeds, each tried in the simulation with `inputs` word sets; the first that gives the right sink word in every run wins."""
import os, sys, random
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
from wfprog_v5 import Program, PlacedProgram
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
def place(prog, W, H, kinds, seed, blocked=(), forkcells=None):
    rnd = random.Random(seed); n = W * H; used = set((c, ro) for c in blocked for ro in 'csk')
    def pick(role, near):
        c_ = [c for c in range(n) if role in CAPS[kinds[c]] and (c, role) not in used]
        if not c_: return None
        c = min(c_, key=lambda c: (dist(c, near, W) if near is not None else 0) + rnd.random() * 2.5); used.add((c, role)); return c
    fk = getattr(prog, 'sink2', None) is not None; pl = {}; s2 = None
    if fk:
        fc_ = [c for c in (forkcells or []) if 'c' in CAPS[kinds[c]] and (c, 'c') not in used]
        if not fc_: return None
        fc = fc_[seed % len(fc_)]; used.add((fc, 'c')); pl[prog.sink2] = fc
        if prog.sink2 == prog.sink:
            sc = pick('k', fc); s2 = pick('k', fc) if sc is not None else None
            if sc is None or s2 is None: return None
            return (pl, sc, s2) if all(go_in(i, fc, pl, pick, prog, rnd) for i in prog.nodes[prog.sink]['ins']) else None
        sc = pick('k', None)
        if sc is None: return None
        def go_t(nm, near):
            if nm == prog.sink2: c = fc
            else:
                c = pick(role_of(prog, nm), near)
                if c is None: return False
            pl[nm] = c
            return all(go_t(i, c) for i in prog.nodes[nm]['ins'])
        if not go_t(prog.sink, sc): return None
        s2 = pick('k', fc)
        return (pl, sc, s2) if s2 is not None else None
    sc = pick('k', None)
    if sc is None: return None
    def go(nm, near):
        c = pick(role_of(prog, nm), near)
        if c is None: return False
        pl[nm] = c
        return all(go(i, c) for i in prog.nodes[nm]['ins'])
    return (pl, sc, None) if go(prog.sink, sc) else None
def go_in(nm, near, pl, pick, prog, rnd):
    c = pick(role_of(prog, nm), near)
    if c is None: return False
    pl[nm] = c
    return all(go_in(i, c, pl, pick, prog, rnd) for i in prog.nodes[nm]['ins'])
def sample_inputs(prog, k, seed=7):
    rnd = random.Random(seed); m = (1 << prog.width) - 1; sets = []
    for i in range(k):
        mode = i % 4; s = {}
        for nm in prog.free_sources:
            w = prog.nodes[nm]['word']
            s[nm] = w if w is not None and i == 0 else (0 if mode == 1 else m if mode == 2 else rnd.randrange(m + 1))
        sets.append(s)
    return sets
def cells_of(place, sink_cell, sink2_cell=None): return sorted(set(place.values()) | {sink_cell} | ({sink2_cell} if sink2_cell is not None else set()))
def preload(prog, W, H, kinds, locks=(1, 1), lockmap=None, watch=40, tries=12, ninputs=6, say=print, first_seed=1, keep=1, forkcells=None):
    fk = getattr(prog, 'sink2', None) is not None
    if fk:
        import wfgrid_sim_v11 as simm; d = simm.Design(W, H, kinds=kinds, watch=watch, anysink=True, idcell=True, fork=list(forkcells))
    else:
        import wfgrid_sim_v6 as simm; d = simm.Design(W, H, kinds=kinds, watch=watch, locks=tuple(locks), lockmap=lockmap)
    inputs = sample_inputs(prog, ninputs); found = []
    # pass 1: alternatives that avoid the role cells of the ones already found (so one dead cell cannot take all of them); pass 2 (only if still short): any
    for avoid in (True, False):
        for seed in range(first_seed, first_seed + tries):
            if len(found) >= keep: break
            if any(f['seed'] == seed for f in found): continue
            blocked = set(c for f in found for c in cells_of(f['place'], f['sink_cell'], f.get('sink2_cell'))) if avoid else ()
            r = place(prog, W, H, kinds, seed, blocked, forkcells)
            if r is None: say('  seed %d: no cell for every node%s' % (seed, ' away from the earlier placements' if avoid and found else '')); continue
            pl, sc, s2 = r
            if any(f['place'] == pl and f['sink_cell'] == sc and f.get('sink2_cell') == s2 for f in found): continue
            pp = PlacedProgram(prog, pl, sc, W, H, inputs, sink2_cell=s2); res = d.run(pp, [(i, 0) for i in range(len(inputs))]); good = sum(1 for i, q in enumerate(res) if q['ok'] and (s2 is None or (q.get('word2') == pp.expect2(i, 0) and q.get('fork') and q.get('sink2') == s2)))
            st = sorted(set(q['status'] for q in res)); say('  seed %d: cells %s, sink cell %d%s: %d of %d runs right (status %s, header %s clocks)' % (seed, ' '.join('%s@%d' % kv for kv in pl.items()), sc, (', second sink %d' % s2) if s2 is not None else '', good, len(res), '/'.join(map(str, st)), '-'.join(str(q['setup']) for q in res[:1])))
            if good == len(res): found.append(dict(place=pl, sink_cell=sc, sink2_cell=s2, seed=seed, inputs=inputs, runs=len(res), tries=seed - first_seed + 1))
        if len(found) >= keep: break
    return found or None
if __name__ == '__main__': print(__doc__)
