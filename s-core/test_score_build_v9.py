"""test_score_build_v9.py (ledger #1846; clone of test_score_build_v5.py, which imports score_build_v8, with score_build_v9 and the two checks marked v9 at the end).  Header of the original follows.
test_score_build_v8.py (ledger #1645): the Kintex `build` module with a FAKE vivado (a shell script that writes the files a real run leaves, in the layout parse_timing and run_builds_v1.sh already read).  It tests the plumbing: files made in the work folder, nothing in the repo, detached launch, status, collect, the safe-to-load verdict.  It does NOT test Vivado or its real output."""
import os, sys, json, time, shutil, tempfile, subprocess
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import score_build_v9 as B
bad = 0
def check(name, cond):
    global bad
    print('%-112s %s' % (name, 'ok' if cond else 'FAIL')); bad += (not cond)
HDR = '    WNS(ns)      TNS(ns)  TNS Failing Endpoints  TNS Total Endpoints      WHS(ns)      THS(ns)  THS Failing Endpoints  THS Total Endpoints\n    -------      -------  ---------------------  -------------------      -------      -------  ---------------------  -------------------\n'
repo_before = subprocess.run(['git', '-C', HERE, 'status', '--porcelain'], capture_output=True, text=True).stdout
store = tempfile.mkdtemp(); fb = tempfile.mkdtemp()
# ---- prepare
info = B.prepare(3, 4, 16, 16, 1, 1024, store=store)
check('prepare: every step ok (copy, generator, stage, Makefile found by the Vivado script, sources staged, recipe equal, top written)', info['ok'] and len(info['steps']) == 7)
check('prepare works in <store>/_work_<name>, not in the repo', info['work'] == os.path.join(store, '_work_hp4s16u16n1i1024') and os.path.isfile(os.path.join(info['k7'], 'Makefile.hp4_s16_u16_n1_i1024')))
check('prepare leaves the repo unchanged (git status the same as before)', subprocess.run(['git', '-C', HERE, 'status', '--porcelain'], capture_output=True, text=True).stdout == repo_before)
try: B.prepare(3, 4, 16, 2, 1, 1024, store=store); r = 'no error'
except ValueError as e: r = str(e)
check('prepare refuses 2 lanes (no unit files in the repo)', 'lanes 2' in r)
try: B.prepare(3, 4, 16, 16, 1, 1000, store=store); r = 'no error'
except ValueError as e: r = str(e)
check('prepare refuses a code store that is not a power of two', 'power of two' in r)
# ---- launch with a fake vivado
def mk(d, wns, whs, fail, nine):
    lines = "printf '%s\\n' 'Starting synth_design' 'Starting Placer' 'Starting Routing' > vivado_$N" + "_v5.log\n"
    for _ in range(nine): lines += "echo 'Synth 8-9873 something' >> vivado_${N}_v5.log\n"
    p = os.path.join(d, 'vivado')
    open(p, 'w').write('#!/bin/sh\nN=$6\nsleep ${FAKE_SLEEP:-0}\nmkdir -p vivado_out_$N\n' + lines +
        "printf '%s\\n' '" + HDR.split('\n')[0] + "' '" + HDR.split('\n')[1] + "' '      %s        0.000                      %d               95811        %s        0.000                      0               95811' > vivado_out_$N/timing_summary.txt\n" % (wns, fail, whs) +
        "printf '| Slice LUTs*             |  75307 |     0 |    298600 | 25.22 |\\n| Slice Registers         |  54038 |     0 |    597200 |  9.05 |\\n| DSPs                    |     12 |     0 |      1920 |  0.63 |\\n' > vivado_out_$N/utilization_routed.txt\necho bits > vivado_out_$N/$N.bit\n")
    os.chmod(p, 0o755)
mk(fb, '1.250', '0.061', 0, 0)
os.environ['PATH'] = fb + os.pathsep + os.environ['PATH']; os.environ['FAKE_SLEEP'] = '3'
ok, how = B.vivado_found(); check('vivado_found sees the fake on the path', ok and 'path' in how)
job = B.launch(info)
st = B.status(info['name'], store=store); check('right after launch the build is running (detached, pid recorded)', st['state'] == 'running' and str(job['pid']) in st['text'])
check('status of a name never started says so', B.status('hp9s9u9n9i9', store=store)['state'] == 'none')
for _ in range(40):
    time.sleep(0.5)
    if B.status(info['name'], store=store)['state'] == 'finished': break
st = B.status(info['name'], store=store); check('after the fake run ends the state is finished and the bitstream is present', st['state'] == 'finished' and 'present' in st['text'])
r = B.parse_results(info['name'], info['k7'])
check('parse_results: LUTs 75307, registers 54038, DSP 12, setup 1.25, hold 0.061, 0 failing, 0 Synth 8-9873', (r['luts'], r['registers'], r['dsp'], r['setup_ns'], r['hold_ns'], r['fail_endpoints'], r['synth_8_9873']) == (75307, 54038, 12, 1.25, 0.061, 0, 0))
check('a clean result is safe to load', r['safe_to_load'] and not r['why_not'])
# ---- collect: copies into the store, adds a NEW record only (work on a copy of the repo json)
repo2 = tempfile.mkdtemp(); shutil.copy(os.path.join(HERE, 'builds_measured_v1.json'), repo2)
r, txt = B.collect(info['name'], store=store, repo=repo2)
d = json.load(open(os.path.join(repo2, 'builds_measured_v1.json')))
check('collect copies bit and reports to <store>/vivado_out_<name>/ (where `builds` looks)', os.path.isfile(os.path.join(store, 'vivado_out_' + info['name'], info['name'] + '.bit')) and os.path.isfile(os.path.join(store, 'vivado_out_' + info['name'], 'timing_summary.txt')))
check('collect copies the build manifest into the store (#1654: without it the shell guesses the features from the name letters)', os.path.isfile(os.path.join(store, 'sc_k7_hp4s16u16n1i1024.manifest.json')))
check('collect adds the measured figures as a new record in builds_measured_v1.json', d.get('hp4s16u16n1i1024', {}).get('luts') == 75307 and 'SAFE TO LOAD' in txt)
r, txt = B.collect(info['name'], store=store, repo=repo2)
check('collect again does not overwrite the record', 'already has a record' in txt)
_row = json.load(open(os.path.join(store, 'vivado_out_%s' % info['name'], '%s.build.json' % info['name'])))
check('collect writes the table row beside the bitstream with date, software, tool and part (#1659)', _row['name'] == info['name'] and _row['date'] and _row['board'] == 'kintex_xc7k480t' and 'part' in _row and 'software_commit' in _row)
_jn = B.launch.__module__ and B.job_name('no-such-name', store); check('job_name finds nothing for an unknown name', _jn is None)
_jp = B.job_path(B.work_dir(info['name'], store)); _jd = json.load(open(_jp)); _jd['user_name'] = 'Test Name 7'; json.dump(_jd, open(_jp, 'w'))
check('job_name finds the build a name was given to at launch, case ignored (#1666: `build status` takes your name)', B.job_name('test name 7', store) == info['name'])
check('collect writes the test batch made from the build into <store>/tests and shows its path and the batch line (#1662)', os.path.isfile(os.path.join(B.base_dir(store), 'tests', '%s_test.score' % info['name'])) and ('%s_test.score' % info['name']) in txt and 'batch ' in txt)
check('a build below level 5 gets no traps batch, so none is listed', not os.path.exists(os.path.join(B.base_dir(store), 'tests', '%s_traps.score' % info['name'])) and '_traps.score' not in txt)
check('collecting the same run again keeps one row and archives nothing', 'moved to' not in txt and not os.path.isdir(os.path.join(store, 'archive')))
# ---- unsafe results are called unsafe
for label, args, expect in (('negative setup slack', ('-0.300', '0.061', 0, 0), 'setup slack'), ('failing endpoints', ('0.5', '0.061', 7, 0), 'failing endpoints'), ('Synth 8-9873 lines', ('0.5', '0.061', 0, 2), '8-9873'), ('hold slack of zero', ('0.5', '0.000', 0, 0), 'hold slack')):
    mk(fb, *args); k = tempfile.mkdtemp(); sub = os.path.join(k, 'k7'); os.makedirs(sub)
    subprocess.run(['sh', '-c', 'cd %s && FAKE_SLEEP=0 vivado -mode batch -source x -tclargs hp4s16u16n1i1024' % sub], check=True)
    r = B.parse_results('hp4s16u16n1i1024', sub); check('%s: not safe to load, and the reason says so' % label, not r['safe_to_load'] and any(expect in w for w in r['why_not']))
r = B.parse_results('hp4s16u16n1i1024', tempfile.mkdtemp()); check('no files at all: not safe, no figures, no crash', not r['safe_to_load'] and r['luts'] is None)
os.environ['PATH'] = os.pathsep.join(p for p in os.environ['PATH'].split(os.pathsep) if p != fb); os.environ['VIVADO_SETTINGS'] = '/nonexistent/settings64.sh'
try: B.launch(info); r = 'launched'
except RuntimeError as e: r = str(e)
check('with no Vivado, launch refuses and says what to set', 'Vivado not found' in r and 'VIVADO_SETTINGS' in r)
# ---- #1649: settings64.sh needs bash (it uses `source` inside); the old launch ran it under sh and Vivado never started
os.environ['PATH'] = os.pathsep.join(p for p in os.environ['PATH'].split(os.pathsep) if p != fb)
sd = tempfile.mkdtemp(); fb2 = tempfile.mkdtemp(); mk(fb2, '1.250', '0.061', 0, 0)
sf = os.path.join(sd, 'settings64.sh'); inner = os.path.join(sd, 'inner.sh'); open(inner, 'w').write('export PATH=%s:$PATH\n' % fb2)
open(sf, 'w').write('source %s\n' % inner)      # like Vivado's own file: the PATH is set inside a script it loads with the bash command `source`; plain sh cannot load it
_sh_strict = subprocess.run(['sh', '-c', 'source /dev/null'], capture_output=True, text=True).returncode != 0
if _sh_strict: check('control: this settings file fails under plain sh on this machine (the bug of #1649)', subprocess.run(['sh', '-c', '. %s; command -v vivado' % sf], capture_output=True, text=True).stdout.strip() == '')
else: print('%-112s %s' % ('control: sh on this machine understands `source`, so the bug of #1649 cannot be reproduced here (the tests below still pass through bash)', 'SKIP'))
os.environ['VIVADO_SETTINGS'] = sf
ok, how = B.vivado_found(); check('vivado_found sources the settings file in bash and sees vivado (not just the file)', ok and 'after sourcing' in how)
open(sf, 'w').write('# does nothing\n'); ok, how = B.vivado_found(); check('a settings file that does not put vivado on the path is NOT called found', (not ok) and 'did not put vivado on the path' in how)
open(sf, 'w').write('source %s\n' % inner)
os.environ['FAKE_SLEEP'] = '0'
info2 = B.prepare(3, 4, 16, 16, 1, 1024, store=tempfile.mkdtemp()); B.launch(info2)
for _ in range(40):
    time.sleep(0.5)
    if B.status(info2['name'], store=os.path.dirname(info2['work']))['state'] == 'finished': break
check('launch through bash: the fake vivado ran from the settings file and left a bitstream', os.path.isfile(os.path.join(info2['k7'], 'vivado_out_' + info2['name'], info2['name'] + '.bit')))
# a run that produced nothing says why, and collect does not claim files
info3 = B.prepare(3, 4, 16, 16, 1, 2048, store=tempfile.mkdtemp()); open(os.path.join(info3['k7'], 'build_%s.out' % info3['name']), 'w').write('line a\nsource: not found\n')
json.dump(dict(name=info3['name'], pid=999999, started=time.time(), started_text='x', k7=info3['k7'], vivado='x'), open(B.job_path(info3['work']), 'w'))
st = B.status(info3['name'], store=os.path.dirname(info3['work'])); check('a finished run with no bitstream shows the last lines it printed', st['state'] == 'finished' and 'MISSING' in st['text'] and 'source: not found' in st['text'])
r, txt = B.collect(info3['name'], store=os.path.dirname(info3['work']), repo=repo2); check('collect with no bitstream says nothing was produced, copies nothing, changes no record', 'no bitstream was produced' in txt and 'NOT SAFE' in txt and not os.path.exists(os.path.join(os.path.dirname(info3['work']), 'vivado_out_' + info3['name'])))
os.environ.pop('VIVADO_SETTINGS', None)
# ---- #1654: the cause of the failed hs4s8 batch, reproduced with a build that IS in builds_measured_v1.json (hs8s32u32n1i1024, level s): with no manifest in the store the shell guesses from the name letter (r and s unknown -> no byte loads)
import score_store_v4 as _ST, make_manifest_v7 as _MM
_st2 = tempfile.mkdtemp(); _name = 'hs8s32u32n1i1024'
def _nl(): return [b for b in _ST.find_builds(_st2) if b['name'] == _name][0]
_has_repo_manifest = os.path.isfile(os.path.join(HERE, 'k7', 'sc_k7_%s.manifest.json' % _name))
if _has_repo_manifest: print('%-112s %s' % ('SKIP: the repo has its own manifest for %s, so the no-manifest case cannot be reproduced here' % _name, 'SKIP'))
else: check('WITHOUT a manifest in the store the shell wrongly takes %s (level 5) to have no narrow loads: the failure seen on Alan\'s machine' % _name, not _nl().get('narrow_loads'))
_MM.write(8, 32, 5, 1, 1024, 5, outdir=_st2)      # what make_mb_v18.py writes beside the Makefile and collect now copies into the store
check('WITH the manifest in the store the same build has narrow loads', bool(_nl().get('narrow_loads')))
# ---- v6 (ledger #1795): the shared RAM size
info = B.prepare(6, 4, 8, 32, 2, 1024, store=store, dsh=4096)
check('prepare with dsh 4096: every step ok, the build is named ht4s8u32n2i1024d4096 and its work folder too', info['ok'] and info['name'] == 'ht4s8u32n2i1024d4096' and info['work'] == os.path.join(store, '_work_ht4s8u32n2i1024d4096'))
check('prepare with dsh 4096: the top has .DSH(4096) and the manifest says dsh_words 4096', '.DSH(4096)' in open(os.path.join(info['k7'], 'sc_k7_ht4s8u32n2i1024d4096.v')).read() and json.load(open(os.path.join(info['k7'], 'sc_k7_ht4s8u32n2i1024d4096.manifest.json')))['dsh_words'] == 4096)
info2 = B.prepare(6, 4, 8, 32, 2, 1024, store=store)
check('prepare without dsh: the plain name, DSH(256), as before', info2['name'] == 'ht4s8u32n2i1024' and '.DSH(256)' in open(os.path.join(info2['k7'], 'sc_k7_ht4s8u32n2i1024.v')).read())
info8 = B.prepare(6, 4, 8, 32, 2, 1024, store=store, dsh=8192)
check('v7: prepare with dsh 8192: every step ok (all source files of the Makefile staged), named d8192, top has .DSH(8192) and sc_top_k7_v24', info8['ok'] and info8['name'] == 'ht4s8u32n2i1024d8192' and '.DSH(8192)' in open(os.path.join(info8['k7'], 'sc_k7_ht4s8u32n2i1024d8192.v')).read() and 'sc_top_k7_v24' in open(os.path.join(info8['k7'], 'sc_k7_ht4s8u32n2i1024d8192.v')).read())
check('v7: the 8192 work folder holds the v31 / v12 / v24 RTL (staged by stage_mb_v18.sh)', all(os.path.exists(os.path.join(info8['k7'], 'rtl', f)) for f in ('sc_sys_v31.sv', 'sc_block_v12.sv', 'sc_top_k7_v24.sv')))
try: B.prepare(6, 4, 8, 32, 2, 1024, store=store, dsh=100); r = 'no error'
except ValueError as e: r = str(e)
check('prepare refuses a shared RAM that is not a power of two from 32 to 8192', 'shared RAM' in r)
_u = os.path.join(tempfile.mkdtemp(), 'u.txt')
open(_u, 'w').write('| Slice LUTs*             |  75307 |     0 |    298600 | 25.22 |\n| Slice Registers         |  54038 |     0 |    597200 |  9.05 |\n|   Block RAM Tile    | 172.5 |     0 |       955 | 18.06 |\n|   RAMB36/FIFO*    |   165 |     0 |       955 | 17.28 |\n| DSPs                    |     12 |     0 |      1920 |  0.62 |\n')
u = B.parse_utilization(_u)
check('parse_utilization reads the Block RAM Tile line (172.5) and still the LUTs, registers and DSPs', u['bram_tiles'] == 172.5 and u['luts'] == 75307 and u['registers'] == 54038 and u['dsp'] == 12)
check('parse_utilization: no Block RAM line gives None, not 0', B.parse_utilization(os.path.join(HERE, 'no_such_file.txt'))['bram_tiles'] is None)
# ---- v9 (ledger #1846): collect writes the test batches with score_testgen_v4
import glob, importlib
src9 = open(os.path.join(HERE, 'score_build_v9.py')).read()
check('v9: collect imports score_testgen_v4 (not v3), also in its retry hint', 'import score_testgen_v4 as TG' in src9 and 'import score_testgen_v3' not in src9 and 'python3 score_testgen_v4.py' in src9)
tf = glob.glob(os.path.join(B.base_dir(store), 'tests', '*'))
check('v9: the store has test files for the collected build, written by testgen v4 (they carry the scan-window comment line)', len(tf) >= 1 and all('# scan window of this build' in open(f).read() for f in tf))
print('FAILED %d' % bad if bad else 'ALL PASSED'); sys.exit(1 if bad else 0)
