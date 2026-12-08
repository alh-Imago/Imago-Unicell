"""test_make_mb_v20.py (ledger #1794): k7/make_mb_v20.py writes the same files as make_mb_v18.py when DSH is left out, and with a DSH puts it in the top, the name suffix d<DSH> and the manifest; it refuses sizes that are not a power of 2 from 32 to 4096."""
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
r18 = gen('make_mb_v19.py', base, a); r19 = gen('make_mb_v20.py', base, b); r4 = gen('make_mb_v20.py', base + ['4096'], c)
check('v19 and v20 (no DSH) both run', r18.returncode == 0 and r19.returncode == 0)
names = ['Makefile.ht2_s4_u4_n1_i128', 'sc_k7_ht2s4u4n1i128.v', 'sc_k7_ht2s4u4n1i128.manifest.json']
check('v20 without DSH writes the same top and manifest as v19 (the Makefile differs only in its first line)', all(filecmp.cmp(os.path.join(a, n), os.path.join(b, n), shallow=False) for n in names[1:]) and open(os.path.join(a, names[0])).read().split('\n', 1)[1] == open(os.path.join(b, names[0])).read().split('\n', 1)[1])
check('v20 with 4096: runs, top has .DSH(4096), name has the suffix d4096', r4.returncode == 0 and '.DSH(4096)' in open(os.path.join(c, 'sc_k7_ht2s4u4n1i128d4096.v')).read() and os.path.exists(os.path.join(c, 'Makefile.ht2_s4_u4_n1_i128d4096')))
m = json.load(open(os.path.join(c, 'sc_k7_ht2s4u4n1i128d4096.manifest.json')))
check('manifest of the 4096 build: build name with d4096, dsh_words 4096, no file left under the plain name', m['build'] == 'ht2s4u4n1i128d4096' and m['dsh_words'] == 4096 and not os.path.exists(os.path.join(c, 'sc_k7_ht2s4u4n1i128.manifest.json')))
check('the Makefile of the 4096 build names the project with the suffix', 'PROJECT = sc_k7_ht2s4u4n1i128d4096' in open(os.path.join(c, 'Makefile.ht2_s4_u4_n1_i128d4096')).read())
for v in ('16384', '100', '16'):
    d = tempfile.mkdtemp(); r = gen('make_mb_v20.py', base + [v], d); check('DSH %s is refused (not a power of 2 from 32 to 8192)' % v, r.returncode != 0 and 'DSH' in r.stderr)
d8 = tempfile.mkdtemp(); r8 = gen('make_mb_v20.py', base + ['8192'], d8)
top8 = open(os.path.join(d8, 'sc_k7_ht2s4u4n1i128d8192.v')).read() if r8.returncode == 0 else ''
mk8 = open(os.path.join(d8, 'Makefile.ht2_s4_u4_n1_i128d8192')).read() if r8.returncode == 0 else ''
check('DSH 8192 at level 6: runs, top is sc_top_k7_v24 with .DSH(8192) .SHL(14)', r8.returncode == 0 and 'sc_top_k7_v24' in top8 and '.DSH(8192)' in top8 and '.SHL(14)' in top8 and 'sc_top_k7_v23' not in top8)
check('DSH 8192: the Makefile lists sc_sys_v31, sc_block_v12, sc_top_k7_v24 and none of the v30 / v11 / v23 files', all(x in mk8 for x in ('sc_sys_v31', 'sc_block_v12', 'sc_top_k7_v24')) and not any(x in mk8 for x in ('sc_sys_v30', 'sc_block_v11', 'sc_top_k7_v23')))
check('DSH 4096: the Makefile still lists the v30 / v11 / v23 files (proven builds unchanged)', all(x in open(os.path.join(c, 'Makefile.ht2_s4_u4_n1_i128d4096')).read() for x in ('sc_sys_v30', 'sc_block_v11', 'sc_top_k7_v23')))
m8 = json.load(open(os.path.join(d8, 'sc_k7_ht2s4u4n1i128d8192.manifest.json'))) if r8.returncode == 0 else {}
check('manifest of the 8192 build: name with d8192, dsh_words 8192', m8.get('build') == 'ht2s4u4n1i128d8192' and m8.get('dsh_words') == 8192)
d5 = tempfile.mkdtemp(); r5 = gen('make_mb_v20.py', ['2', '4', '2', '1', '128', '5', '8192'], d5)
check('DSH 8192 below level 6 is refused', r5.returncode != 0 and 'level 6' in r5.stderr)
for d in (a, b, c): shutil.rmtree(d, ignore_errors=True)
print('FAILED %d' % bad if bad else 'ALL PASSED'); sys.exit(1 if bad else 0)
