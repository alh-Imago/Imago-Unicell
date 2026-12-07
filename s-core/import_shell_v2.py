#!/usr/bin/env python3
"""import_shell_v2.py (ledger #1908; v1 left as it is, with one change: a data file or folder that is not there is named: "cannot read X: no such file or folder", where v1 let the engine say "[Errno 2] No such file or directory"; Alan met it on 7 Dec with FILE.csv). import_shell_v1.py (ledger #1902): the shell command `import` (score_shell_v48.py), on top of import_engine_v1.py.

  import RECIPE.json SOURCE [preview] [save FILE] [run]
      SOURCE is a file or a folder.  The recipe (a saved recipe, or just its name in recipes/) is applied to every file; the shell says how many were read and which were left out and why.
      - output kind commands: the lines are a LISTING.  `save FILE.score` writes them as a batch file; `run` also runs them as shell commands (a batch: stops at the first error).
      - output kind mixture or table: a summary is printed; `save FILE.npz` keeps the numbers.
  import BATCH.score DATAFILE (column C | row R | bytes) [headings yes|no] [dry]
      A BATCH FILE (shell commands, as `batch` takes them) applied to ONE series of numbers of the data file: every `{data}` in the batch is replaced by the numbers of the series
      (also `{n}` = how many, `{name}` = the series' name).  `column C` / `row R`: C and R are a heading or a number counted from 1; `bytes` = the file's bytes as 32-bit words (text becomes numbers).
      The numbers must be whole (0 to 4,294,967,295): a series with other numbers needs a recipe first (to_words).  `dry` prints the lines it would run and runs nothing.
"""
import os, sys, re, json
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import import_engine_v1 as E
import numpy as np

RECIPES = os.path.join(HERE, 'recipes')
M32 = 0xFFFFFFFF


class ImportError_(Exception):
    """the command cannot be done: the message says why (the shell shows it as an error)"""


def find_recipe(name):
    for p in (name, os.path.join(RECIPES, name), os.path.join(RECIPES, name + '.json')):
        if os.path.isfile(p): return p
    raise ImportError_('no recipe %r (looked for it as given and in recipes/)' % name)


def _looks_numeric(tok):
    try: float(tok); return True
    except ValueError: return False


def _first_token(path):
    with open(path, encoding='utf-8', errors='replace') as fh:
        for line in fh:
            t = line.split('#', 1)[0].replace(',', ' ').replace(';', ' ').replace('\t', ' ').split()
            if t: return t[0]
    return None


def series_of(path, how, ref, headings=None):
    """one series of whole numbers from a data file -> (name, [ints]).  how: column | row | bytes; ref: heading or 1-based number; headings None = by looking at the first value"""
    if how == 'bytes':
        names, cols, kinds = E.read_table(path, {'layout': 'bytes'}); return os.path.basename(path), [int(v) for v in cols['words']]
    if headings is None:
        t = _first_token(path)
        if t is None: raise ImportError_('%s is empty' % os.path.basename(path))
        headings = not _looks_numeric(t)
    inp = {'layout': 'columns' if how == 'column' else 'rows', 'headings': bool(headings)}
    try: names, cols, kinds = E.read_table(path, inp)
    except (E.RecipeProblem, E.SkipScan) as e: raise ImportError_(str(e))
    if ref in names: nm = ref
    elif ref.isdigit() and 1 <= int(ref) <= len(names): nm = names[int(ref) - 1]
    else: raise ImportError_('%s %r is not in the file (%s: %s)' % (how, ref, 'columns' if how == 'column' else 'rows', ', '.join(names[:12]) + (' ...' if len(names) > 12 else '')))
    out = []
    for k, v in enumerate(cols[nm], 1):
        if v != int(v) or not 0 <= v <= M32:
            raise ImportError_('%s %s, value %d is %r: the card works on whole numbers 0 to 4294967295; make the numbers whole with a recipe (to_words) first' % (how, nm, k, float(v)))
        out.append(int(v))
    if not out: raise ImportError_('%s %s has no numbers' % (how, nm))
    return nm, out


def fill(text, name, words):
    if '{data}' not in text: raise ImportError_('the batch file has no {data} to put the numbers into (write {data} where the numbers go, e.g. `add vsum {data}`)')
    return text.replace('{data}', ' '.join(str(w) for w in words)).replace('{n}', str(len(words))).replace('{name}', name)


def do_import(sh, a, ShellError):
    """sh: the shell (say, run_script); a: the words after `import`"""
    if len(a) < 2: raise ShellError('usage: import RECIPE.json SOURCE [preview] [save FILE] [run]    or    import BATCH.score DATAFILE (column C | row R | bytes) [headings yes|no] [dry]    (help import)')
    what, src, opts = a[0], os.path.expanduser(a[1]), a[2:]
    src_path = src
    if not os.path.exists(src): raise ShellError('cannot read %s: no such file or folder (the data to import is the second word; a heading or a name written in capitals in an example is a placeholder)' % a[1])
    if what.lower().endswith('.json') or (not os.path.isfile(os.path.expanduser(what)) and os.path.isfile(os.path.join(RECIPES, what + '.json'))): return _recipe(sh, what, src_path, opts, ShellError)
    return _batch(sh, what, src_path, opts, ShellError)


def _word_after(opts, key, ShellError):
    i = opts.index(key)
    if i + 1 >= len(opts): raise ShellError('%s needs a value' % key)
    return opts[i + 1]


def _recipe(sh, what, src, opts, ShellError):
    known = ('preview', 'run', 'save')
    save = _word_after(opts, 'save', ShellError) if 'save' in opts else None
    for i, o in enumerate(opts):
        if o not in known and not (i > 0 and opts[i - 1] == 'save'): raise ShellError('unknown option %r (preview, save FILE, run)' % o)
    try:
        path = find_recipe(os.path.expanduser(what)); r = E.check_recipe(json.load(open(path)))
        rr = E.run(r, src)
    except (ImportError_, E.RecipeProblem) as e: raise ShellError(str(e))
    except (OSError, ValueError) as e: raise ShellError('%s' % e)
    sh.say('recipe %s: %d file%s read, %d left out' % (r['name'], len(rr['names']), '' if len(rr['names']) == 1 else 's', len(rr['skipped'])))
    for nm, why in rr['skipped']: sh.say('  left out: %s (%s)' % (nm, why))
    if 'preview' in opts and rr['results']:
        sh.say('first file: %s' % rr['names'][0])
        for i, cols in rr['results'][0]['log']:
            for nm, first, n in cols: sh.say('  step %d -> %-10s %d values, first %s' % (i, nm, n, [round(float(x), 6) for x in first]))
    if not rr['results']: raise ShellError('no file could be read with this recipe')
    try: o = E.output_of(r, rr)
    except (E.RecipeProblem, KeyError, IndexError) as e: raise ShellError('output: %s' % e)
    kind = r.get('output', {}).get('kind')
    sh.imported = dict(recipe=r['name'], names=rr['names'], output=o, kind=kind)
    if kind == 'commands':
        sh.say('%d command line%s (a listing: nothing is run unless you add `run`):' % (len(o), '' if len(o) == 1 else 's'))
        for ln in o[:8]: sh.say('  ' + ln)
        if len(o) > 8: sh.say('  ... %d more' % (len(o) - 8))
        if save: open(os.path.expanduser(save), 'w').write('\n'.join(o) + '\n'); sh.say('saved %s (run it with `batch %s`)' % (save, save))
        if 'run' in opts:
            if not o: raise ShellError('no command lines to run')
            sh.run_script('\n'.join(o), stop=True, label=r['name'])
    else:
        if 'run' in opts: raise ShellError('`run` is for a recipe whose output is commands; this one gives %s' % kind)
        if kind == 'mixture': sh.say('%d mixture%s of %s points each (positions and weights)' % (len(o), '' if len(o) == 1 else 's', ', '.join(sorted({str(len(p)) for p, w in o}))))
        else: sh.say('%d table%s, columns: %s' % (len(o), '' if len(o) == 1 else 's', ', '.join(o[0]) if o else '-'))
        if save:
            save = os.path.expanduser(save)
            if kind == 'mixture': np.savez(save, names=np.array(rr['names']), pos=np.array([p for p, w in o]), w=np.array([w for p, w in o]))
            else: np.savez(save, names=np.array(rr['names']), **{'%d_%s' % (i, k): v for i, t in enumerate(o) for k, v in t.items()})
            sh.say('saved %s' % save)
    return rr


def _batch(sh, what, src, opts, ShellError):
    how = ref = None; headings = None; dry = False; i = 0
    while i < len(opts):
        o = opts[i]
        if o in ('column', 'row'):
            if i + 1 >= len(opts): raise ShellError('%s needs a heading or a number' % o)
            how, ref = o, opts[i + 1]; i += 2; continue
        if o == 'bytes': how = 'bytes'
        elif o == 'dry': dry = True
        elif o == 'headings':
            if i + 1 >= len(opts) or opts[i + 1] not in ('yes', 'no'): raise ShellError('headings is yes or no')
            headings = opts[i + 1] == 'yes'; i += 2; continue
        else: raise ShellError('unknown option %r (column C, row R, bytes, headings yes|no, dry)' % o)
        i += 1
    if how is None: raise ShellError('say which series of the data file: column C, row R or bytes')
    try:
        text = open(os.path.expanduser(what)).read()
    except OSError as e: raise ShellError('cannot read %s: %s' % (what, e.strerror))
    try:
        name, words = series_of(src, how, ref, headings)
        text = fill(text, name, words)
    except (ImportError_, E.RecipeProblem, OSError) as e: raise ShellError(str(e))
    sh.say('%s %s: %d numbers' % (how, name, len(words)))
    lines = [ln for ln in text.split('\n') if ln.strip() and not ln.strip().startswith('#')]
    if dry:
        sh.say('dry: %d line%s, nothing is run:' % (len(lines), '' if len(lines) == 1 else 's'))
        for ln in lines: sh.say('  ' + (ln if len(ln) <= 110 else ln[:100] + ' ... (%d characters)' % len(ln)))
        return words
    sh.run_script(text, stop=True, label=os.path.basename(what))
    return words
