"""test_score_testgen_v4.py (ledger #1832): score_testgen_v4 writes the test batches for a build name that ends in j<K> (the first j build's `build collect` said "not a build name").
Checks, none of them needs a card: score_testgen_v3 does refuse the j name (the reason for v4); v4's batch for a j build equals the batch for the same build without j except for the name and one
comment line that gives the window; the big-window jobs of a d8192 build plan on 8,192 words; every job line of the whole batch plans through the real shell planner (each `run` is turned into
`plan`, nothing is sent to a card); the files are written to a store folder; v3's own checks still hold for v4."""
import os, sys, io, tempfile
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import score_testgen_v3 as T3, score_testgen_v4 as T, score_shell_v42 as S
bad = 0
def check(name, cond):
    global bad; print('%-120s %s' % (name, 'ok' if cond else 'FAIL')); bad += (not cond)
J, B = 'ht4s8u32n2i1024d8192j128', 'ht4s8u32n2i1024d8192'
try: T3.test_text(J); refused = False
except ValueError as e: refused = 'not a build name' in str(e)
check('score_testgen_v3 refuses the j name ("not a build name"): the reason for v4', refused)
tj, tb = T.test_text(J), T.test_text(B)
strip = lambda t, n: '\n'.join(l for l in t.replace(n, 'NAME').split('\n') if not l.startswith('# scan window'))
check('v4: the batch for %s equals the batch for %s apart from the name and the window comment line' % (J, B), strip(tj, J) == strip(tb, B))
check('the window line says 128 for the j128 build and 32 for the build without j', '# scan window of this build: 128 bytes' in tj and '# scan window of this build: 32 bytes' in tb)
check('v4 on a build name that v3 knows (d8192, no j): the same lines as v3 apart from the one added comment', strip(T3.test_text(B), B) == strip(tb, B))
try: T.test_text('nonsense'); r = False
except ValueError: r = True
check('a name that is not a build name ("nonsense") is still refused with ValueError', r)
# every job line of the whole batch plans on the real planner: `run` becomes `plan`; `use` and `set linkcheck` are dropped (no store, no card here)
buf = io.StringIO(); sh = S.Shell(out=buf); sh.set['linkcheck'] = False; sh.set['dsh'] = 8192; sh.set['imem'] = 1024; sh.set['blocks'] = 4; sh.set['slices'] = 8; sh.set['unit-lw'] = 5
sh.execute('set mul-units 3'); sh.execute('set narrow-loads on')     # what `use` would set from the build's manifest (byte stores, byte loads, high multiply)
lines = [l for l in tj.split('\n') if l and not l.startswith('#') and not l.startswith('use ') and not l.startswith('set linkcheck')]
n_run = sum(1 for l in lines if l == 'run'); n_exp = sum(1 for i, l in enumerate(tj.split('\n')) if l == 'run')
plans = ['plan' if l == 'run' else l for l in lines]
e0 = sh.errors
for l in plans: sh.execute(l)
o = buf.getvalue(); import jobio_ext_v2 as JX; JX.install(0)
check('the whole j128 batch (%d lines, %d runs) goes through the shell planner: no new error, no "cannot fit"' % (len(plans), n_run), sh.errors == e0 and 'cannot' not in o and 'error' not in o.lower())
traps = T.traps_text(J)
check('the traps batch exists for the j128 build (level 6 has misalignment traps) and names the build', traps is not None and J in traps)
with tempfile.TemporaryDirectory() as d:
    files = T.write(J, d)
    check('write() puts the files in <store>/tests: %s' % ', '.join(os.path.basename(f) for f in files), len(files) == 2 and all(os.path.isfile(f) and os.path.dirname(f) == os.path.join(d, 'tests') for f in files) and open(files[0]).read() == tj)
# the big-window section: 4 jobs that fit the 8,192-word window
txt = tj; i = txt.index('# ---- big windows'); sec = txt[i:].split('# ---- partial')[0]
adds = [l for l in sec.split('\n') if l.startswith('add ')]
check('the big-window section has 4 jobs (vsum, vmax, vscale, vxor) sized from 8,192', len(adds) == 4 and 'add vsum seq 1 8168 1' in adds)
print('FAILED %d' % bad if bad else 'ALL PASSED'); sys.exit(1 if bad else 0)
