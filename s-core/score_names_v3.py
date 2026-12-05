#!/usr/bin/env python3
# score_names_v3.py (ledger #1828): score_names_v2.py (left as proven) importing score_pick_v10 and score_store_v6 (build names with a j<JK> part). The text below is v2's.
"""score_names_v2.py (ledger #1795): score_names_v1.py (left as it is) importing score_pick_v8 and score_store_v5 (a build name may end in d<DSH>); nothing else changed.
score_names_v1.py (ledger #1659): the user's OWN name for a build, and what is known about how it was made, as a table row kept NEXT TO THE BUILD'S FILE.
The build's own name (hs4s8u16n1i1024: the shape) is never touched: it stays the name of the folder, the project, the bitstream and the measured record, and everything that reads it still reads it.
Beside the bitstream, `<name>.build.json` holds one row:
  user_name   the user's own words (a date, a card, a project), optional, unique among the current builds, never a shape name
  note        free text, optional
  date, software_commit, software_modified, tool, tool_version, part, board     written automatically when the build is collected
  job_started the start time of the Vivado run it came from (so a re-collect of the same run changes nothing)
A rebuild of the SAME shape (newer software, a larger card of the same model) does not overwrite the old build: `collect` moves the old files and row to <store>/archive/<name>_<date>_<n>/ first.
Nothing is deleted.  The user's name can be used wherever a build name can (`use`, `load`)."""
import os, re, sys, json, time, shutil, subprocess
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import score_pick_v10 as PK, score_store_v6 as ST

LABEL_MAX = 60

def label_problem(text):
    t = (text or '').strip()
    if not t: return 'the name is empty'
    if len(t) > LABEL_MAX: return 'the name is %d characters; at most %d' % (len(t), LABEL_MAX)
    if any(ord(c) < 32 for c in t): return 'the name has control characters'
    if PK.parse_name(t) or re.match(r'^h[a-z]\d+s\d+u\d+n\d+', t): return 'that looks like a shape name (like hs4s8u16n1i1024); the shape name is the build\'s own name and cannot be used as your name for it'
    return None

def row_path(b):
    """where the row of a build lives: beside its bitstream (None if the build has no bitstream file yet)"""
    if not b.get('bit'): return None
    return os.path.join(os.path.dirname(b['bit']), '%s.build.json' % b['name'])

def read_row(b):
    p = row_path(b)
    try: return json.load(open(p)) if p else None
    except (OSError, ValueError): return None

def write_row(b, row):
    p = row_path(b)
    if not p: raise ValueError('%s has no bitstream file in the store yet, so there is no place for its row' % b['name'])
    json.dump(row, open(p, 'w'), indent=1); return p

def rows(store=None):
    """-> list of (build dict, row) for every current build that has a row"""
    out = []
    for b in ST.find_builds(store):
        r = read_row(b)
        if r: out.append((b, r))
    return out

def resolve(text, store=None):
    """the build name the user's own name stands for, or None.  Case does not matter; a shape name is never taken for a user's name"""
    t = (text or '').strip().lower()
    for b, r in rows(store):
        if (r.get('user_name') or '').strip().lower() == t and t: return b['name']
    return None

def set_label(name, user_name=None, note=None, store=None):
    """give a build the user's name and/or note (creating the row if the build has none).  -> the row"""
    b = ST.get_build(store, name)
    if user_name is not None:
        why = label_problem(user_name)
        if why: raise ValueError(why)
        other = resolve(user_name, store)
        if other and other != b['name']: raise ValueError('the name %r is already used for %s' % (user_name.strip(), other))
    r = read_row(b) or {'name': b['name']}
    if user_name is not None: r['user_name'] = user_name.strip()
    if note is not None: r['note'] = note.strip()
    write_row(b, r); return r

def automatic(name, k7, repo=HERE):
    """what is known about how this build was made (software version, Vivado version from the log, card part, date)"""
    try: commit = subprocess.run(['git', '-C', repo, 'rev-parse', '--short', 'HEAD'], capture_output=True, text=True, timeout=20).stdout.strip() or None
    except (OSError, subprocess.TimeoutExpired): commit = None
    try: dirty = bool(subprocess.run(['git', '-C', repo, 'status', '--porcelain', '--', '.'], capture_output=True, text=True, timeout=20).stdout.strip())
    except (OSError, subprocess.TimeoutExpired): dirty = None
    part = None
    try: part = re.search(r'set part\s+(\S+)', open(os.path.join(repo, 'k7', 'vivado', 'run_vivado_v5.tcl')).read()).group(1)
    except (OSError, AttributeError): pass
    vv = None
    try:
        m = re.search(r'Vivado v(\d+\.\d+(?:\.\d+)?)', open(os.path.join(k7, 'vivado_%s_v5.log' % name), errors='replace').read(400000)); vv = m.group(1) if m else None
    except OSError: pass
    return dict(date=time.strftime('%Y-%m-%d'), software_commit=commit, software_modified=dirty, tool='Vivado', tool_version=vv, part=part, board='kintex_xc7k480t')

def archive_old(store_dir, name, job_started, new_bit=None):
    """if the store already holds a DIFFERENT build of this name (another Vivado run), move its folder (bitstream, reports, row) and manifest to <store>/archive/<name>_<date>_<n>/.  -> the archive folder or None"""
    cur = os.path.join(store_dir, 'vivado_out_%s' % name)
    if not os.path.isdir(cur) or not os.path.exists(os.path.join(cur, '%s.bit' % name)): return None
    import filecmp
    if new_bit and os.path.isfile(new_bit) and filecmp.cmp(new_bit, os.path.join(cur, '%s.bit' % name), shallow=False): return None      # the very same bitstream (a build collected before rows existed, or collected twice)
    try: old = json.load(open(os.path.join(cur, '%s.build.json' % name)))
    except (OSError, ValueError): old = {}
    if old.get('job_started') is not None and job_started is not None and abs(float(old['job_started']) - float(job_started)) < 1: return None      # the same run collected again
    day = old.get('date') or time.strftime('%Y-%m-%d', time.localtime(os.path.getmtime(os.path.join(cur, '%s.bit' % name))))
    n = 1
    while os.path.exists(os.path.join(store_dir, 'archive', '%s_%s_%d' % (name, day, n))): n += 1
    dst = os.path.join(store_dir, 'archive', '%s_%s_%d' % (name, day, n)); os.makedirs(dst)
    shutil.move(cur, os.path.join(dst, 'vivado_out_%s' % name))
    mf = os.path.join(store_dir, 'sc_k7_%s.manifest.json' % name)
    if os.path.isfile(mf): shutil.move(mf, dst)
    return dst

def table_text(store=None):
    rs = rows(store)
    if not rs: return 'no build has a row yet (a build made with `build ... go` and collected gets one; `build label NAME TEXT` gives any build your own name)'
    L = ['%-22s %-24s %-11s %-9s %-9s %s' % ('build', 'your name', 'date', 'software', 'Vivado', 'card part / note')]
    for b, r in rs:
        L.append('%-22s %-24s %-11s %-9s %-9s %s' % (b['name'], (r.get('user_name') or '-')[:24], r.get('date') or '?', (r.get('software_commit') or '?') + ('+' if r.get('software_modified') else ''), r.get('tool_version') or '?', ' '.join(x for x in (r.get('part'), ('- ' + r['note']) if r.get('note') else None) if x)))
    return '\n'.join(L)
