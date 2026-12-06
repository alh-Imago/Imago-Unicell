#!/usr/bin/env python3
# score_build_v9.py (ledger #1846): score_build_v8.py (left as proven) generating the test batches of a collected build with score_testgen_v4 (a j<K> build name gets its window noted in the files and parses through score_pick_v10) instead of score_testgen_v3.  Nothing else changed.
# (Old header of v8:) score_build_v8.py (ledger #1828): score_build_v7.py (left as proven) importing score_pick_v10 and taking a JTAG scan window jk (default 32): with jk other than 32 it calls k7/make_mb_v21.py and stage_mb_v19.sh and names the build with the j<JK> suffix; with the default it does what v7 does (make_mb_v20.py, stage_mb_v18.sh).
# score_build_v7.py (ledger #1814): score_build_v6.py (left as proven) importing score_pick_v9 (shared RAM up to 8192 words), calling k7/make_mb_v20.py and stage_mb_v18.sh.  The text below is v6's.
"""score_build_v6.py (ledger #1795): score_build_v5.py (left as it is) with the SHARED RAM size: prepare(..., dsh=256) calls k7/make_mb_v20.py with the size and names the build with the d<DSH> suffix (score_pick_v9, score_store_v5, score_names_v2), and the results now include the BLOCK RAM tiles from Vivado's utilization_routed.txt (the line `| Block RAM Tile | N |`, N may end in .5), which `collect` writes into builds_measured_v1.json as bram_tiles, so the cost of a bigger shared RAM is measured, not guessed.  Everything else is v5 unchanged.
score_build_v5.py (ledger #1749): score_build_v4.py (left as it is) importing score_pick_v7 (the second-unit term fitted on three pairs).  score_build_v4.py (ledger #1723): score_build_v3.py (left as it is) importing score_pick_v6.  score_build_v3.py (ledger #1717): score_build_v2.py (left as it is) importing score_pick_v5.  score_build_v2.py - the Kintex `build` of the picker (ledger #1645; PICKER_SCOPE_v1.md stage 3).  It makes the build files in a WORK FOLDER (never in the repo's k7/), stages the RTL, checks the Vivado script will find them,
and only on `go` starts k7/run_builds_v1.sh (Vivado in the background, detached: it keeps running if the shell is closed).  Afterwards `status` says how far it is and `collect` reads the results back into the store.
It does not load anything onto a card.  The recipe is the real generator (k7/make_mb_v18.py) and the stage script (k7/stage_mb_v18.sh): this module only calls them.
The results parser is written from the layout run_builds_v1.sh already greps (Vivado 2026.2 `Slice LUTs`, the `WNS(ns)` table); no real Vivado output file was available when it was written, so the first real build is what proves it."""
import os, re, sys, json, time, shutil, subprocess
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import score_pick_v10 as PK, score_store_v6 as ST, score_names_v3 as NM

COPY_FILES = ['k7/make_mb_v20.py', 'k7/make_mb_v21.py', 'k7/Makefile.v2', 'k7/stage.sh', 'k7/run_builds_v1.sh', 'k7/sc_k7_v1.xdc', 'make_manifest_v7.py', 'targets_v1.json', 'builds_measured_v1.json']
DEFAULT_BASE = os.path.expanduser('~/score_builds')
DEFAULT_SETTINGS = '/media/alan/InternalHDD/Xilinx/2026.2/Vivado/settings64.sh'

def base_dir(store=None): return os.path.abspath(os.path.expanduser(store)) if store else DEFAULT_BASE

def work_dir(name, store=None): return os.path.join(base_dir(store), '_work_' + name)

def _settings():
    return os.environ.get('VIVADO_SETTINGS', DEFAULT_SETTINGS)

def vivado_found():
    """-> (ok, how).  ok only if `vivado` can really be found: on the path, or on the path AFTER sourcing the settings file in bash (Vivado's settings64.sh uses `source` inside, so plain sh cannot read it: #1649)"""
    if shutil.which('vivado'): return True, 'vivado is on the path'
    st = _settings()
    if not os.path.isfile(st): return False, 'Vivado not found: it is not on the path and %s does not exist (set VIVADO_SETTINGS to your settings64.sh)' % st
    try: r = subprocess.run(['bash', '-c', 'source "$1" >/dev/null 2>&1; command -v vivado', 'x', st], capture_output=True, text=True, timeout=60)
    except (OSError, subprocess.TimeoutExpired) as e: return False, 'could not run bash to read %s: %s' % (st, e)
    p = r.stdout.strip().split('\n')[-1] if r.stdout.strip() else ''
    if p: return True, 'Vivado found after sourcing %s (%s)' % (st, p)
    return False, 'the settings file %s exists but sourcing it in bash did not put vivado on the path' % st

def prepare(level, nb, s, w, nu, imem, store=None, repo=HERE, dsh=256, jk=32):
    """make the build files and stage the RTL in the work folder; check what the Vivado script will look for.  -> dict(name, work, k7, steps[list of (text, ok)], ok)"""
    why = PK.legal(nb, s, w, nu, imem, level, dsh, jk)
    if why: raise ValueError('cannot be built: ' + '; '.join(why))
    name = PK.short_name(level, nb, s, w, nu, imem, dsh, jk); work = work_dir(name, store); k7 = os.path.join(work, 'k7')
    steps = []
    def step(text, ok): steps.append((text, bool(ok))); return ok
    os.makedirs(os.path.join(k7, 'vivado'), exist_ok=True)
    for f in COPY_FILES: shutil.copy(os.path.join(repo, f), os.path.join(work, f.replace('k7/', 'k7/') if f.startswith('k7/') else f))
    for f in ('k7/stage_mb_v%d.sh' % n for n in (2, 6, 7, 8, 9, 10, 12, 13, 14, 15, 16, 17, 18, 19)): shutil.copy(os.path.join(repo, f), os.path.join(work, f))
    shutil.copy(os.path.join(repo, 'k7/vivado/run_vivado_v5.tcl'), os.path.join(k7, 'vivado')); shutil.copy(os.path.join(repo, 'k7/vivado/clock50_v1.xdc'), os.path.join(k7, 'vivado'))
    step('copied the build chain into %s' % k7, True)
    ulw = PK._ulw(w)
    gen = 'make_mb_v21.py' if jk != 32 else 'make_mb_v20.py'; extra = ([str(dsh)] if (dsh != 256 or jk != 32) else []) + ([str(jk)] if jk != 32 else [])
    r = subprocess.run([sys.executable, gen, str(nb), str(s), str(ulw), str(nu), str(imem), str(level)] + extra, cwd=k7, capture_output=True, text=True)
    if not step('%s %d %d %d %d %d %d%s' % (gen, nb, s, ulw, nu, imem, level, (' ' + ' '.join(extra)) if extra else ''), r.returncode == 0): steps.append((r.stderr[-300:], False)); return dict(name=name, work=work, k7=k7, steps=steps, ok=False)
    stg = 'stage_mb_v19.sh' if jk != 32 else 'stage_mb_v18.sh'
    r = subprocess.run(['sh', stg], cwd=k7, capture_output=True, text=True, env=dict(os.environ, S_CORE=repo))
    if not step('%s (RTL copied into rtl/)' % stg, r.returncode == 0): steps.append((r.stderr[-300:], False)); return dict(name=name, work=work, k7=k7, steps=steps, ok=False)
    # what run_vivado_v5.tcl does: find the Makefile whose PROJECT is sc_k7_<name>, take its source list, read each file, read sc_k7_<name>.v
    found = None
    for f in sorted(os.listdir(k7)):
        if f.startswith('Makefile.'):
            txt = open(os.path.join(k7, f)).read()
            if re.search(r'PROJECT\s*=\s*sc_k7_%s\s' % re.escape(name), txt):
                m = re.search(r'ADDITIONAL_SOURCES\s*=\s*([^\n]*)', txt)
                if m: found = (f, m.group(1).split()); break
    step('the Vivado script will find a Makefile with PROJECT = sc_k7_%s' % name, found)
    if found:
        miss = [x for x in found[1] if not os.path.isfile(os.path.join(k7, x))]
        step('all %d source files of that Makefile are staged%s' % (len(found[1]), (' (missing: %s)' % ', '.join(miss)) if miss else ''), not miss)
        step('the recipe list equals the Makefile list', [x[4:-3] for x in found[1]] == PK.recipe_sources(level, w, dsh, jk))
    step('sc_k7_%s.v (the top) was written' % name, os.path.isfile(os.path.join(k7, 'sc_k7_%s.v' % name)))
    return dict(name=name, work=work, k7=k7, steps=steps, ok=all(ok for _, ok in steps))

def job_path(work): return os.path.join(work, 'build_job.json')

def job_name(text, store=None):
    """the build a user's own name was given to at launch (`name=` in `build ... go`), found in the job records of the work folders; works while the build is still running, when no row beside a bitstream exists yet.  None if no job has that name"""
    import glob
    t = (text or '').strip().lower()
    for p in sorted(glob.glob(os.path.join(base_dir(store), '_work_*', 'build_job.json'))):
        try: j = json.load(open(p))
        except (OSError, ValueError): continue
        if t and (j.get('user_name') or '').strip().lower() == t: return j.get('name')
    return None

def launch(info, user_name=None, note=None):
    """start run_builds_v1.sh detached; -> the job record"""
    ok, how = vivado_found()
    if not ok: raise RuntimeError(how)
    name = info['name']; k7 = info['k7']
    out = open(os.path.join(k7, 'build_%s.out' % name), 'w')
    cmd = ['sh', 'run_builds_v1.sh', name] if shutil.which('vivado') else ['bash', '-c', 'source "$1" && exec sh run_builds_v1.sh "$2"', 'x', _settings(), name]      # settings64.sh needs bash (#1649)
    p = subprocess.Popen(cmd, cwd=k7, stdout=out, stderr=subprocess.STDOUT, start_new_session=True)
    job = dict(name=name, pid=p.pid, started=time.time(), started_text=time.strftime('%Y-%m-%d %H:%M:%S'), k7=k7, vivado=how, user_name=user_name, note=note)
    json.dump(job, open(job_path(info['work']), 'w'), indent=1); return job

def _alive(pid):
    try: os.kill(pid, 0)
    except ProcessLookupError: return False
    except PermissionError: return True
    try:
        st = open('/proc/%d/stat' % pid).read().split(')')[-1].split()[0]
        return st != 'Z'
    except OSError: return True

def status(name, store=None):
    """-> dict(state, text): 'none' (no job here), 'running', 'finished' (the process ended)"""
    work = work_dir(name, store)
    try: job = json.load(open(job_path(work)))
    except (OSError, ValueError): return dict(state='none', text='no build of %s has been started from this store folder (%s)' % (name, work))
    k7 = job['k7']; alive = _alive(job['pid']); mins = (time.time() - job['started']) / 60.0
    log = os.path.join(k7, 'vivado_%s_v5.log' % name); phase = ''
    try:
        for line in open(log, errors='replace'):
            m = re.match(r'^(Starting|Phase|Command:|\d+\))\s*(.*)', line.strip())
            if m and ('Starting' in line or 'Command:' in line): phase = line.strip()[:90]
    except OSError: pass
    bit = os.path.join(k7, 'vivado_out_%s' % name, '%s.bit' % name)
    if alive: return dict(state='running', text='%s is running (started %s, %.0f minutes ago, pid %d); last stage in the log: %s' % (name, job['started_text'], mins, job['pid'], phase or 'none yet'), job=job)
    have = os.path.isfile(bit); txt = '%s: the Vivado run has ended (started %s); bitstream %s; `build collect %s` reads the results' % (name, job['started_text'], 'present' if have else 'MISSING', name)
    if not have: txt += '\nnothing was produced. Last lines of what the run printed:\n' + _tail(os.path.join(k7, 'build_%s.out' % name), 6) + '\nand of the Vivado log:\n' + _tail(log, 6)
    return dict(state='finished', text=txt, job=job)

def _tail(path, n):
    try: lines = [l.rstrip() for l in open(path, errors='replace') if l.strip()]
    except OSError: return '  (file not found: %s)' % path
    return '\n'.join('  | ' + l[:150] for l in lines[-n:]) if lines else '  (empty)'

def parse_utilization(path):
    """Vivado utilization_routed.txt -> dict(luts, registers, dsp, bram_tiles) (None where a line is missing; bram_tiles may end in .5)"""
    out = dict(luts=None, registers=None, dsp=None, bram_tiles=None)
    try: txt = open(path, errors='replace').read()
    except OSError: return out
    for key, pats in (('luts', (r'\|\s*Slice LUTs\*?\s*\|\s*(\d+)', r'\|\s*CLB LUTs\*?\s*\|\s*(\d+)')), ('registers', (r'\|\s*Slice Registers\s*\|\s*(\d+)', r'\|\s*CLB Registers\s*\|\s*(\d+)')), ('dsp', (r'\|\s*DSPs\s*\|\s*(\d+)',))):
        for p in pats:
            m = re.search(p, txt)
            if m: out[key] = int(m.group(1)); break
    m = re.search(r'\|\s*Block RAM Tile\s*\|\s*([\d.]+)', txt)
    if m: out['bram_tiles'] = float(m.group(1))
    return out

def parse_results(name, k7):
    """read what a finished build left; -> dict (None where unknown) with the verdict of K7_BUILDS_AND_LOADING_v1.md section 2"""
    od = os.path.join(k7, 'vivado_out_%s' % name); t = ST.parse_timing(os.path.join(od, 'timing_summary.txt')) or {}
    u = parse_utilization(os.path.join(od, 'utilization_routed.txt')); log = os.path.join(k7, 'vivado_%s_v5.log' % name)
    try: ltxt = open(log, errors='replace').read()
    except OSError: ltxt = ''
    bit = os.path.join(od, '%s.bit' % name)
    r = dict(luts=u['luts'], registers=u['registers'], dsp=u['dsp'], bram_tiles=u['bram_tiles'], setup_ns=t.get('setup'), hold_ns=t.get('hold'), fail_endpoints=t.get('fail'),
             synth_8_9873=ltxt.count('Synth 8-9873'), error_lines=len([l for l in ltxt.split('\n') if l.startswith('ERROR')]), bit=os.path.isfile(bit), log_found=bool(ltxt))
    why = []
    if not r['bit']: why.append('no bitstream')
    if r['setup_ns'] is None or r['hold_ns'] is None: why.append('timing figures not found')
    else:
        if r['setup_ns'] <= 0: why.append('setup slack %.3f is not positive' % r['setup_ns'])
        if r['hold_ns'] <= 0: why.append('hold slack %.3f is not positive' % r['hold_ns'])
    if r['fail_endpoints']: why.append('%s failing endpoints' % r['fail_endpoints'])
    if r['synth_8_9873']: why.append('%d lines of Synth 8-9873 (expect 0)' % r['synth_8_9873'])
    if r['error_lines']: why.append('%d ERROR lines in the log' % r['error_lines'])
    r['safe_to_load'] = not why; r['why_not'] = why; return r

def collect(name, store=None, repo=HERE):
    """copy bit + reports into <store>/vivado_out_<name>/ (where `builds` looks) and add the measured figures to builds_measured_v1.json (a NEW key only: an existing record is never overwritten).  -> (result dict, text)"""
    work = work_dir(name, store); job = json.load(open(job_path(work))); k7 = job['k7']; r = parse_results(name, k7)
    if not r['bit']: return r, 'nothing to collect: no bitstream was produced, so there is nothing to load (NOT SAFE TO LOAD).  Last lines of the Vivado log:\n' + _tail(os.path.join(k7, 'vivado_%s_v5.log' % name), 8)
    archived = NM.archive_old(base_dir(store), name, job['started'], os.path.join(k7, 'vivado_out_%s' % name, '%s.bit' % name)) if r['bit'] else None      # a different run of the same shape: the old build is moved, never overwritten (#1659)
    dst = os.path.join(base_dir(store), 'vivado_out_%s' % name); os.makedirs(dst, exist_ok=True)
    for f in ('%s.bit' % name, 'timing_summary.txt', 'utilization_routed.txt', 'utilization_synth.txt', 'route_status.txt'):
        p = os.path.join(k7, 'vivado_out_%s' % name, f)
        if os.path.isfile(p): shutil.copy(p, dst)
    shutil.copy(os.path.join(k7, 'vivado_%s_v5.log' % name), dst) if r['log_found'] else None
    if r['bit']:      # the table row, beside the bitstream: the user's own name and note (from `build ... name=`), the date, the software and Vivado versions, the card part
        row = {}
        try: row = json.load(open(os.path.join(dst, '%s.build.json' % name))) if abs(float(json.load(open(os.path.join(dst, '%s.build.json' % name))).get('job_started', -1)) - job['started']) < 1 else {}
        except (OSError, ValueError, TypeError): row = {}
        row.update(NM.automatic(name, k7)); row['name'] = name; row['job_started'] = job['started']
        if job.get('user_name') and not row.get('user_name'): row['user_name'] = job['user_name']
        if job.get('note') and not row.get('note'): row['note'] = job['note']
        json.dump(row, open(os.path.join(dst, '%s.build.json' % name), 'w'), indent=1)
    mf = os.path.join(k7, 'sc_k7_%s.manifest.json' % name)      # #1654: the shell learns what a build can do (byte loads, traps, multiply) from this file; without it it guesses from the name letters
    if os.path.isfile(mf): shutil.copy(mf, base_dir(store))
    tests = []; tests_note = ''      # #1662: the test batches for this build, generated from its manifest, written into <store>/tests/
    if r['bit']:
        try:
            import score_testgen_v4 as TG
            tests = TG.write(name, base_dir(store))
        except Exception as e: tests_note = '\n(the test batches could not be generated: %s; `python3 score_testgen_v4.py %s` tries again)' % (e, name)
    mp = os.path.join(repo, 'builds_measured_v1.json'); d = json.load(open(mp)); added = False
    if name not in d and r['luts'] and r['setup_ns'] is not None:
        d[name] = dict(luts=r['luts'], registers=r['registers'], setup_ns=r['setup_ns'], hold_ns=r['hold_ns'], dsp=r['dsp'], bram_tiles=r.get('bram_tiles'), build_minutes=int(round(((os.path.getmtime(os.path.join(k7, 'vivado_out_%s' % name, '%s.bit' % name)) if r['bit'] else time.time()) - job['started']) / 60.0)), card='built by `build` (score_build_v2); not yet loaded on a card')
        json.dump(d, open(mp, 'w'), indent=1); added = True
    txt = '%s: LUTs %s, registers %s, DSP %s, block RAM tiles %s, setup %s ns, hold %s ns, failing endpoints %s; %s' % (name, r['luts'], r['registers'], r['dsp'], r['bram_tiles'], r['setup_ns'], r['hold_ns'], r['fail_endpoints'], 'SAFE TO LOAD' if r['safe_to_load'] else 'NOT SAFE TO LOAD: ' + '; '.join(r['why_not']))
    txt += ('\nthe earlier build of this name was moved to %s (not overwritten)' % archived if archived else '') + '\nfiles copied to %s (and the manifest to %s)%s' % (dst, base_dir(store), ('; the measured figures were added to builds_measured_v1.json (commit it)' if added else '; builds_measured_v1.json not changed (%s)' % ('this build already has a record' if name in d else 'no figures yet')))
    if tests:
        txt += '\ntest batches made from this build (what it can do decides what they test):\n' + '\n'.join('  ' + t for t in tests) + '\nrun them in the shell after `load %s`:\n' % name + '\n'.join('  batch %s%s' % (t, ' continue' if t.endswith('_traps.score') else '') for t in tests)
    txt += tests_note
    return r, txt
