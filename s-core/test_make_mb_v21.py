"""test_make_mb_v21.py (ledger #1825): k7/make_mb_v21.py writes what make_mb_v20.py writes when the 8th argument JK (the JTAG scan window in bytes) is left out or 32, and with another JK names the build j<JK>, uses sc_top_k7_v25 and the v31 / v12 chain, RXGAP 32 and a FAW that fits; refuses JK 0, 256 and a JK below level 6. (Old header of test_make_mb_v20.py (ledger #1794): k7/make_mb_v20.py writes the same files as make_mb_v18.py when DSH is left out, and with a DSH puts it in the top, the name suffix d<DSH> and the manifest; it refuses sizes that are not a power of 2 from 32 to 4096."""
import os, sys, subprocess, tempfile, shutil, json, filecmp
HERE = os.path.dirname(os.path.abspath(__file__)); K7 = os.path.join(HERE, 'k7'); bad = 0
def check(name, cond):
    global bad; print('%-110s %s' % (name, 'ok' if cond else 'FAIL')); bad += (not cond)
def gen(script, args, d):
    shutil.copy(os.path.join(K7, script), d)
    for f in ('Makefile.v2', 'targets_v1.json', 'builds_measured_v1.json'): shutil.copy(os.path.join(K7, f), d) if os.path.exists(os.path.join(K7, f)) else None
    for f in ('make_manifest_v7.py', 'targets_v1.json', 'builds_measured_v1.json'): shutil.copy(os.path.join(HERE, f), d) if os.path.exists(os.path.join(HERE, f)) else None
    return subprocess.run([sys.executable, script] + args, cwd=d, capture_output=True, text=True)
import re
base = ['2', '4', '2', '1', '128', '6']
def rd(d, n): return open(os.path.join(d, n)).read()
a, b = tempfile.mkdtemp(), tempfile.mkdtemp()
r20 = gen('make_mb_v20.py', base + ['8192'], a); r21 = gen('make_mb_v21.py', base + ['8192'], b)
nm = ['sc_k7_ht2s4u4n1i128d8192.v', 'sc_k7_ht2s4u4n1i128d8192.manifest.json']
check('v20 and v21 (no JK, DSH 8192) both run', r20.returncode == 0 and r21.returncode == 0)
check('v21 without JK: the same top as v20', rd(a, nm[0]) == rd(b, nm[0]))
m20, m21 = json.loads(rd(a, nm[1])), json.loads(rd(b, nm[1]))
check('v21 without JK: manifest as v20 except that it now names sc_top_k7_v24 / sc_sys_v31 for the DSH 8192 chain and has jtag_window_bytes 32', {k: v for k, v in m21.items() if k not in ('top', 'dispatcher', 'jtag_window_bytes')} == {k: v for k, v in m20.items() if k not in ('top', 'dispatcher')} and m21['top'] == 'sc_top_k7_v24' and m21['dispatcher'] == 'sc_sys_v31' and m21['jtag_window_bytes'] == 32)
check('v21 without JK: the Makefile differs from v20 only in its first line', rd(a, 'Makefile.ht2_s4_u4_n1_i128d8192').split('\n', 1)[1] == rd(b, 'Makefile.ht2_s4_u4_n1_i128d8192').split('\n', 1)[1])
c = tempfile.mkdtemp(); r = gen('make_mb_v21.py', base + ['8192', '32'], c)
check('an explicit JK 32 writes the same top as no JK', r.returncode == 0 and rd(c, nm[0]) == rd(b, nm[0]))
for jk, faw in ((128, 10), (255, 11), (64, 9), (33, 9), (100, 10)):
    d = tempfile.mkdtemp(); r = gen('make_mb_v21.py', base + ['8192', str(jk)], d); nme = 'ht2s4u4n1i128d8192j%d' % jk
    ok = r.returncode == 0 and os.path.exists(os.path.join(d, 'sc_k7_%s.v' % nme))
    top = rd(d, 'sc_k7_%s.v' % nme) if ok else ''; mk = rd(d, 'Makefile.ht2_s4_u4_n1_i128d8192j%d' % jk) if ok else ''
    check('JK %d: name suffix j%d, top is sc_top_k7_v25 with .JK(%d) .RXGAP(32) .FAW(%d), 2**FAW >= 8*JK' % (jk, jk, jk, faw), ok and 'sc_top_k7_v25' in top and '.JK(%d), .RXGAP(32), .FAW(%d)' % (jk, faw) in top and (1 << faw) >= 8 * jk and (faw == 9 or (1 << (faw - 1)) < 8 * jk))
    check('JK %d: the Makefile lists sc_sys_v31, sc_block_v12, sc_top_k7_v25 and none of the v30 / v11 / v23 / v24 files; project name has the suffix' % jk, ok and all(x in mk for x in ('sc_sys_v31', 'sc_block_v12', 'sc_top_k7_v25')) and not any(x in mk for x in ('sc_sys_v30', 'sc_block_v11', 'sc_top_k7_v23', 'sc_top_k7_v24')) and 'PROJECT = sc_k7_%s' % nme in mk)
    mj = json.loads(rd(d, 'sc_k7_%s.manifest.json' % nme)) if ok else {}
    check('JK %d: manifest has the build name with the suffix, jtag_window_bytes %d, top sc_top_k7_v25, no file left under a shorter name' % (jk, jk), mj.get('build') == nme and mj.get('jtag_window_bytes') == jk and mj.get('top') == 'sc_top_k7_v25' and not os.path.exists(os.path.join(d, 'sc_k7_ht2s4u4n1i128d8192.manifest.json')))
d = tempfile.mkdtemp(); r = gen('make_mb_v21.py', base + ['256', '128'], d); top = rd(d, 'sc_k7_ht2s4u4n1i128j128.v') if r.returncode == 0 else ''
check('JK 128 with the default DSH 256: name suffix j128 only, top sc_top_k7_v25 with .DSH(256)', r.returncode == 0 and 'sc_top_k7_v25' in top and '.DSH(256)' in top)
for v in ('0', '256', '300'):
    d = tempfile.mkdtemp(); r = gen('make_mb_v21.py', base + ['256', v], d)
    check('JK %s is refused (1 to 255, the 8-bit count)' % v, r.returncode != 0 and 'JK' in r.stderr)
d = tempfile.mkdtemp(); r = gen('make_mb_v21.py', ['2', '4', '2', '1', '128', '5', '256', '128'], d)
check('JK 128 below level 6 is refused', r.returncode != 0 and 'level 6' in r.stderr)
d = tempfile.mkdtemp(); r = gen('make_mb_v21.py', ['2', '4', '2', '1', '128', '5'], d)
check('level 5 without JK still runs (older lines unchanged)', r.returncode == 0)
print('FAILED %d' % bad if bad else 'ALL PASSED'); sys.exit(1 if bad else 0)
