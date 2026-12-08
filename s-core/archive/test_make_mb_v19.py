"""test_make_mb_v19.py (ledger #1794): k7/make_mb_v19.py writes the same files as make_mb_v18.py when DSH is left out, and with a DSH puts it in the top, the name suffix d<DSH> and the manifest; it refuses sizes that are not a power of 2 from 32 to 4096."""
import os, sys, subprocess, tempfile, shutil, json, filecmp
HERE = os.path.dirname(os.path.abspath(__file__)); K7 = os.path.join(HERE, 'k7'); bad = 0
def check(name, cond):
    global bad; print('%-110s %s' % (name, 'ok' if cond else 'FAIL')); bad += (not cond)
def gen(script, args, d):
    shutil.copy(os.path.join(K7, script), d)
    for f in ('Makefile.v2', 'targets_v1.json', 'builds_measured_v1.json'): shutil.copy(os.path.join(K7, f), d) if os.path.exists(os.path.join(K7, f)) else None
    for f in ('make_manifest_v7.py', 'targets_v1.json', 'builds_measured_v1.json'): shutil.copy(os.path.join(HERE, f), d) if os.path.exists(os.path.join(HERE, f)) else None
    return subprocess.run([sys.executable, script] + args, cwd=d, capture_output=True, text=True)
base = ['2', '4', '2', '1', '128', '6']
a, b, c = tempfile.mkdtemp(), tempfile.mkdtemp(), tempfile.mkdtemp()
r18 = gen('make_mb_v18.py', base, a); r19 = gen('make_mb_v19.py', base, b); r4 = gen('make_mb_v19.py', base + ['4096'], c)
check('v18 and v19 (no DSH) both run', r18.returncode == 0 and r19.returncode == 0)
names = ['Makefile.ht2_s4_u4_n1_i128', 'sc_k7_ht2s4u4n1i128.v', 'sc_k7_ht2s4u4n1i128.manifest.json']
check('v19 without DSH writes the same top and manifest as v18 (the Makefile differs only in its first line)', all(filecmp.cmp(os.path.join(a, n), os.path.join(b, n), shallow=False) for n in names[1:]) and open(os.path.join(a, names[0])).read().split('\n', 1)[1] == open(os.path.join(b, names[0])).read().split('\n', 1)[1])
check('v19 with 4096: runs, top has .DSH(4096), name has the suffix d4096', r4.returncode == 0 and '.DSH(4096)' in open(os.path.join(c, 'sc_k7_ht2s4u4n1i128d4096.v')).read() and os.path.exists(os.path.join(c, 'Makefile.ht2_s4_u4_n1_i128d4096')))
m = json.load(open(os.path.join(c, 'sc_k7_ht2s4u4n1i128d4096.manifest.json')))
check('manifest of the 4096 build: build name with d4096, dsh_words 4096, no file left under the plain name', m['build'] == 'ht2s4u4n1i128d4096' and m['dsh_words'] == 4096 and not os.path.exists(os.path.join(c, 'sc_k7_ht2s4u4n1i128.manifest.json')))
check('the Makefile of the 4096 build names the project with the suffix', 'PROJECT = sc_k7_ht2s4u4n1i128d4096' in open(os.path.join(c, 'Makefile.ht2_s4_u4_n1_i128d4096')).read())
for v in ('8192', '100', '16'):
    d = tempfile.mkdtemp(); r = gen('make_mb_v19.py', base + [v], d); check('DSH %s is refused (not a power of 2 from 32 to 4096)' % v, r.returncode != 0 and 'DSH' in r.stderr)
for d in (a, b, c): shutil.rmtree(d, ignore_errors=True)
print('FAILED %d' % bad if bad else 'ALL PASSED'); sys.exit(1 if bad else 0)
