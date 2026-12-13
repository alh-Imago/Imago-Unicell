#!/usr/bin/env python3
"""run_multi_v2.py (ledger #1979): crowded-grid RTL runs, one line per seed. For each seed: (1) P programs placed (gen_multi_v1.py), loaded in order until the first that does not lock; every loaded program streams at once, sinks and leak checked; (2) a clean re-run with exactly the loaded programs (must show 0 bad streams and 0 leaked cells: locks of loaded programs all release); (3) for the two-layer cell, a 'blockage check' of the failing header: in the lock state at the failure a generous search (any cell, either layer, layer change where both layers are free, node cells and face rules ignored) looks for ANY route from the failing header's start to its target; 'blocked' = no route exists, so the failure is genuine.
Usage: run_multi_v2.py KIND(two|one) W H P NB NOSELF MODE STALL seed1,seed2,..."""
import sys, os, subprocess, re
here = os.path.dirname(os.path.abspath(__file__)); os.chdir(here)
KIND = sys.argv[1]; W, H, P, NB, NS, MODE, STALL = [int(x) for x in sys.argv[2:9]]; seeds = [int(x) for x in sys.argv[9].split(',')]
d = '/tmp/multi2_%s_%d_%d_%d' % (KIND, NB, NS, os.getpid()); os.makedirs(d, exist_ok=True)
open(d + '/wf_mut2_v6.v', 'w').write(open('wf_mut2_v6.v').read().replace('parameter NB = 0', 'parameter NB = %d' % NB).replace('parameter NOSELF = 1', 'parameter NOSELF = %d' % NS))
SRC = [d + '/tb.v'] + ([d + '/wf_mut2_v6.v', 'wf_cell_v5.v'] if KIND == 'two' else ['wf_mut_v2.v']) + ['wf_cell_v4.v', 'wf_func_v4.v', 'wf_nodes_v4.v']
def run(p, seed, dbg):
    g = subprocess.run([sys.executable, 'gen_multi_v1.py'] + [str(x) for x in (W, H, p, seed, MODE, STALL, KIND)], capture_output=True, text=True)
    open(d + '/tb.v', 'w').write(g.stdout.replace('DBG = 0', 'DBG = 1') if dbg else g.stdout)
    subprocess.run(['iverilog', '-g2012', '-o', d + '/t.vvp', '-I.'] + SRC, check=True, capture_output=True)
    return subprocess.run(['vvp', d + '/t.vvp'], capture_output=True, text=True).stdout, g.stderr
def blocked(out, err, strict=False):
    progs = [tuple(int(x) for x in l.split()[2:6]) for l in err.splitlines() if l.startswith('PROG')]
    lines = out.splitlines(); k = max(i for i, l in enumerate(lines) if 'locked=0' in l)
    m = re.match(r'prog (\d+) hdr (\d+)', lines[k]); pn, sel = int(m.group(1)), int(m.group(2)); a, b, f, s = progs[pn]
    src, dst = (a, f) if sel == 0 else (b, f) if sel == 1 else (f, s)
    rows = [l.split()[1:] for l in lines[k + 1:k + 1 + H]]
    ua = re.match(r'USEDALL ([01]+)', lines[k + 1 + H]).group(1)[::-1]            # bit 6*C+f = face f of cell C held by its node
    mu = re.match(r'USED src=([01]+) dst=([01]+)', lines[k + 2 + H]); us = mu.group(1)[::-1]; ud = mu.group(2)[::-1]       # bit f = face f used by that node
    lk = {(q, r): (rows[r][q][0] == 'A', rows[r][q][1] == 'B') for r in range(H) for q in range(W)}
    D = [(1, 0), (1, -1), (0, -1), (-1, 0), (-1, 1), (0, 1)]
    def nbf(c): return [(fi, (c[0] + d_[0], c[1] + d_[1])) for fi, d_ in enumerate(D) if 0 <= c[0] + d_[0] < W and 0 <= c[1] + d_[1] < H]
    cs, cd = (src % W, src // W), (dst % W, dst // W)
    banks = (0,) if NB else (0, 1)                                    # nodes of the NB=1 cell sit on bank A only
    for fi, n in nbf(cs):
        if n == cd and us[fi] == '0' and ud[(fi + 3) % 6] == '0' and not all(lk[cd][b] for b in banks): return False   # (v2b: the sink cell must also have a free bank to land on)      # touching: direct hand-over possible
    seen = set(); st = []
    for fi, n in nbf(cs):
        if us[fi] == '1': continue
        for bk in banks:
            if not lk[n][bk]: st.append((n, bk)); seen.add((n, bk))
    goal = {n: fi for fi, n in nbf(cd) if ud[fi] == '0'}               # neighbour n may deliver into dst through face fi of dst
    while st:
        c, bk = st.pop()
        if c in goal and bk in banks: return False
        for fi, n in nbf(c):
            if strict and (ua[6 * (c[1] * W + c[0]) + fi] == '1' or ua[6 * (n[1] * W + n[0]) + (fi + 3) % 6] == '1'): continue
            if not lk[n][bk] and (n, bk) not in seen: seen.add((n, bk)); st.append((n, bk))
        if not lk[c][0] and not lk[c][1] and (c, 1 - bk) not in seen: seen.add((c, 1 - bk)); st.append((c, 1 - bk))
    return True
for s in seeds:
    out, err = run(P, s, KIND == 'two'); m = re.search(r'RESULT multi.*', out)
    if not m: print('seed %d: NO RESULT' % s, flush=True); continue
    L = int(re.search(r'loaded=(\d+)', m.group(0)).group(1)); ff = int(re.search(r'first_fail_header=(\d+)', m.group(0)).group(1))
    bs = int(re.search(r'bad_streams=(\d+)', m.group(0)).group(1))
    extra = ''
    if ff and KIND == 'two': extra = ' failure %s' % ('GENUINE (no route even by the generous search)' if blocked(out, err) else ('GENUINE under the strict search (no route if every node-held face is closed on both layers)' if blocked(out, err, True) else 'UNEXPLAINED (a route exists even with node-held faces closed)'))
    c = 'no programs loaded'
    if L:
        o2, _ = run(L, s, False); m2 = re.search(r'RESULT multi.*', o2); c = 'clean re-run of the %d loaded: %s' % (L, re.search(r'loaded=.*', m2.group(0)).group(0) if m2 else 'NO RESULT')
    print('seed %d %s NB=%d: loaded=%d of %d first_fail_header=%d bad_streams=%d;%s ; %s' % (s, KIND, NB, L, P, ff, bs, extra, c), flush=True)
