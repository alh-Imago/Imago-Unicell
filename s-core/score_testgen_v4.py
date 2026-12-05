#!/usr/bin/env python3
"""score_testgen_v4.py (ledger #1832): score_testgen_v3.py (left as it is) importing score_pick_v10, so a build name may also end in j<K> (the scan window in bytes, #1825/#1828: ht4s8u32n2i1024d8192j128), which score_pick_v8 did not know ("not a build name": `build collect` could not write the test batches of the first j build, #1831).  The window changes nothing in what the build can do, so the batch is the same as for the build without j; the only addition is one comment line in the header that names the window.  Text of v3 follows.
score_testgen_v3.py (ledger #1795): score_testgen_v2.py (left as it is) importing score_pick_v8, so a build name may end in d<DSH>; for a build with a shared RAM bigger than 256 words the batch also has BIG-WINDOW jobs (a vsum and a vmax of about DSH-24 words on every block, a vscale of about DSH/2-24 words, and a vxor of DSH/2-24 words: vxor, like vscale, writes as many words as it reads, so its window is input plus output; the first version of this file gave it DSH-24 words and the batch stopped at that line on the card, #1797), the thing a bigger shared RAM is for.  Nothing else changed.
score_testgen_v2.py (ledger #1692): score_testgen_v1.py (left as it is) with level 6 (ht): names parse through score_pick_v4, the manifest is make_manifest_v7, and the widest fusion is the unit's width, not capped by the block's slices.  Text of v1 follows.
score_testgen_v1.py (ledger #1654): write the card test batches FROM THE BUILD, not by hand.  Given a build name (hs4s8u16n1i1024) it asks make_manifest_v7 what that build can do (multiply level, byte/half loads,
byte stores, fused byte loads, misalignment traps) and writes only the tests that apply, sized to the build's own blocks, slices and widest fusion:
  <name>_test.score    everything ALIGNED must MATCH; partial fusion last (the shell stops at a failed run)
  <name>_traps.score   only for level 5: odd-address lh, lhu, sh must TRAP (run it with `batch FILE continue`)
The level comes from the name letter through score_pick_v4 (k m q p r s), not from a store guess.  Files go to <store>/tests/ (never into the repo).  Nothing is run: it writes text.
    python3 score_testgen_v4.py hs4s8u16n1i1024 [store-folder]"""
import os, sys, math
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import score_pick_v10 as PK, make_manifest_v7 as MM

def features(name):
    p = PK.parse_name(name)
    if not p: raise ValueError('%s is not a build name (like hs4s8u16n1i1024)' % name)
    ulw = PK._ulw(p['w']); m = MM.manifest(p['nb'], p['s'], ulw, p['nu'], p['imem'], p['level'])
    maxlw = (m['unit_lw'] if p['level'] >= 6 else min(int(math.log2(p['s'])), m['unit_lw'])) if p['w'] > 1 else 0      # v2 (#1692): at level 6 a job may ask for the unit's whole width, also wider than the block
    return dict(p, manifest=m, maxlw=maxlw, high_mul=p['level'] >= 2, narrow=bool(m.get('narrow_loads')), stores=bool(m.get('byte_store_unit')),
                fused_narrow=bool(m.get('fused_narrow_loads')), traps=bool(m.get('misalignment_traps')))

def _jobs(kind, n, arg=None, args=None):
    out = ['clear']
    for i in range(n):
        a = args[i % len(args)] if args else arg
        out.append('add %s seq %d 16 1%s' % (kind, 1000 * (i + 1), '' if a is None else ' arg=%s' % a))
    return out + ['run']

def test_text(name):
    f = features(name); nb, mx = f['nb'], f['maxlw']; L = []
    fus = (('the widest fusion is lw %d (%d slices)' % (mx, 1 << mx)) if (1 << mx) <= f['s'] else ('the widest fusion is lw %d (%d lanes: wider than the %d slices of a block, so a block is reserved whole)' % (mx, 1 << mx, f['s']))) if mx else 'no fusion unit: everything runs at lw 0'
    L += ['# %s: test batch WRITTEN FROM THE BUILD by score_testgen_v2.py (ledger #1654); not hand-made.  Everything here is ALIGNED and must MATCH.' % name,
          '# the build: %d blocks x %d slices, %s lanes per unit, level %d (%s); %s.' % (nb, f['s'], f['w'] if f['w'] > 1 else 'no', f['level'], PK.LEVEL_TEXT[f['level']], fus),
          '# applicable: high multiply %s, byte/half loads %s, byte stores %s, byte loads on fused tasks %s, misalignment traps %s.' % tuple('yes' if x else 'no' for x in (f['high_mul'], f['narrow'], f['stores'], f['fused_narrow'], f['traps'])),
          '# Needs the build on the card:  load %s     Run it:  batch <this file>' % name,
          '# scan window of this build: %d bytes (a j in the name sets it; no j means 32); the shell sets the host window from the build it holds.' % f['jk'], 'use %s' % name, 'set linkcheck on']
    if f['high_mul']: L.append('register vmulhu programs/vmulhu.s expect=programs.examples_v7:vmulhu_ref out=same')
    if f['narrow']: L.append('register vbyte programs/vbyte.s expect=programs.examples_v7:vbyte_ref out=same')
    if f['stores']: L.append('register vbswap programs/vbswap.s expect=programs.examples_v7:vbswap_ref out=same')
    def single():
        r = []
        if f['narrow']: r += _jobs('vbyte', 1)
        if f['high_mul']: r += _jobs('vmulhu', 1, arg=4294967295)
        if f['stores']: r += _jobs('vbswap', 1, arg=0) + _jobs('vbswap', 1, arg=1)
        if not r: r += _jobs('vsum', 1) + _jobs('vmax', 1) + _jobs('vxor', 1, arg=255)
        return r
    L += ['set blocks 1', 'set lw 0'] + single()
    if mx: L += ['set lw %d' % mx] + single()
    L += ['set blocks %d' % nb]
    if mx and f['fused_narrow']: L += ['set lw %d' % mx] + _jobs('vbyte', nb)
    if f['stores']: L += ['set lw 0'] + _jobs('vbswap', nb, args=[0, 1])
    elif not f['narrow']: L += ['set lw 0'] + _jobs('vsum', nb)
    if f['dsh'] > 256:
        big, half = f['dsh'] - 24, f['dsh'] // 2 - 24
        L += ['# ---- big windows: this build has %d shared words per block (a job window of up to about %d words)' % (f['dsh'], f['dsh'] - 9), 'set blocks %d' % nb, 'set lw 0', 'clear',
              'add vsum seq 1 %d 1' % big, 'add vmax seq 7 %d 3' % big, 'add vscale seq 5 %d 1 arg=3' % half, 'add vxor seq 1 %d 1 arg=255' % half, 'run']
    if mx > 1 and f['high_mul']:
        L += ['# ---- partial fusion (last: the shell stops at a failed run)', 'set blocks 1']
        for lw in range(1, mx): L += ['set lw %d' % lw] + _jobs('vmulhu', 1, arg=4294967295)
    if mx and f['narrow'] and not f['fused_narrow']:
        L += ['# ---- EXPECTED TO TRAP (byte loads on fused tasks are not in this level): last', 'set blocks 1', 'set lw %d' % mx] + _jobs('vbyte', 1)
    return '\n'.join(L) + '\n'

def traps_text(name):
    f = features(name)
    if not f['traps']: return None
    nb, mx = f['nb'], f['maxlw']; L = ['# %s, traps: WRITTEN FROM THE BUILD by score_testgen_v2.py (ledger #1654).  ODD-ADDRESS lh, lhu and sh must TRAP.  Run with `batch <this file> continue`.' % name,
          '# EXPECTED for every run except the last: status 0, n_out 0, 0 of N jobs correct (the job never finishes).  A MATCH is a FAILURE (the odd address was silently aligned down).',
          '# The LAST run is an ordinary aligned job and must MATCH: the card still works after the traps.', 'use %s' % name, 'set linkcheck on',
          'register vmis programs/vmis.s expect=programs.examples_v8:vmis_ref out=same', 'register vbyte programs/vbyte.s expect=programs.examples_v7:vbyte_ref out=same']
    vm = lambda n, args: ['clear'] + ['add vmis seq 2147516416 8 1 arg=%d' % args[i % len(args)] for i in range(n)] + ['run']
    L += ['set blocks 1', 'set lw 0'] + vm(1, [0]) + vm(1, [1]) + vm(1, [2])
    if mx: L += ['set lw %d' % mx] + vm(1, [0]) + vm(1, [1]) + vm(1, [2])
    L += ['set blocks %d' % nb, 'set lw 0'] + vm(nb, [0, 1, 2]) + ['set blocks 1', 'set lw %d' % mx] + _jobs('vbyte', 1)
    return '\n'.join(L) + '\n'

def write(name, store=None):
    d = os.path.join(os.path.abspath(os.path.expanduser(store)) if store else os.path.expanduser('~/score_builds'), 'tests'); os.makedirs(d, exist_ok=True)
    out = []
    p = os.path.join(d, '%s_test.score' % name); open(p, 'w').write(test_text(name)); out.append(p)
    t = traps_text(name)
    if t: p = os.path.join(d, '%s_traps.score' % name); open(p, 'w').write(t); out.append(p)
    return out

if __name__ == '__main__':
    if len(sys.argv) < 2: print(__doc__); sys.exit(1)
    for p in write(sys.argv[1], sys.argv[2] if len(sys.argv) > 2 else None): print('wrote', p)
