#!/usr/bin/env python3
"""import_engine_v1.py (ledger #1901): the import recipe engine.  A RECIPE turns a table in a file (csv, .xy, text, or the raw bytes of a file) into the numbers a flow or the card needs.
It has the three blocks of Alan's sketch (7 Dec 2026):
  input    how to read the file: layout 'columns' (each column is a variable, headings, if any, in row 1) or 'rows' (each row is a variable, headings in column 1) or 'bytes'
           (the file's bytes as 32-bit words, least significant byte first, the way the card reads text); headings yes/no; names for the variables when there are no headings.
  actions  the ACTION LIBRARY: a label -> a chain of action words, each with its values (a number, or the name of a column), and a label may use other labels (@label).
           Word steps are the job designer's own (`add 5`, `shl 2`, `xor arg`, `diff`, `prefix`, `pair add`, `... then sum`; jobmaker_v2.parse / reference: the card's 32-bit arithmetic exactly),
           a function saved in the designer's library can be used as func:NAME; the import actions below work on real numbers on the PC.
  steps    the DATA ENTRY: a numbered list; each step says which columns it reads (from), which action label, and the names of the columns it makes (result).  Later steps may read earlier results.
  output   mixture (a position column and a weight column), table (named columns) or commands (a text template filled in once per row: a listing only, nothing is run).
Import actions (real numbers, PC): cover lo hi (leaves the scan out if it does not reach lo..hi) | resample n lo hi | baseline window | normalise | scale01 | signature nd | quantise posmax wtot | fadd fsub fmul fdiv (a number or a second column) | to_words scale | to_float.
Byte actions (words, as the card's programs treat them): byte N (byte N of each word, 0 = least significant) | unpack4 (a word -> its four bytes, least significant first) | pack4 | bswap | hswap | crc32 (the standard CRC-32 of the words taken as bytes, as programs/crc32.s).
A recipe is saved under its name and is never changed under that name (save_recipe refuses a different recipe under an old name): a new version gets a new name.
Command line:  python3 import_engine_v1.py RECIPE.json FILE_OR_FOLDER [--preview] [--out FILE.npz] [--commands FILE.score] [--library LIB.json]
"""
import sys, os, re, json, glob, zlib, argparse
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); sys.path.insert(0, os.path.join(HERE, 'fpga'))
import jobmaker_v2 as JM
import unmix_ref_v1 as U

M32 = 0xFFFFFFFF
NAME_RE = re.compile(r'^[a-z][a-z0-9_]{0,23}$')
FORMAT = 'import_recipe_v1'


class RecipeProblem(Exception):
    """the recipe or the file is wrong: the message says where"""


class SkipScan(Exception):
    """this file is left out (not an error of the recipe): the message says why"""


# ---------------------------------------------------------------- reading
def _num(t, where):
    try: return float(t)
    except ValueError: raise RecipeProblem('%s: %r is not a number' % (where, t))


def read_table(path, inp):
    """-> (names, {name: float array} or {'words': uint words}), by the recipe's input block"""
    layout = inp.get('layout', 'columns')
    if layout == 'bytes':
        b = open(path, 'rb').read(); b += b'\0' * (-len(b) % 4)
        return ['words'], {'words': np.array([int.from_bytes(b[i:i + 4], 'little') for i in range(0, len(b), 4)], dtype=np.int64)}, {'words': 'w'}
    rows = []
    with open(path, encoding='utf-8', errors='replace') as fh:
        for n, line in enumerate(fh, 1):
            t = line.split('#', 1)[0].replace(',', ' ').replace(';', ' ').replace('\t', ' ').split() if inp.get('delimiter', 'auto') == 'auto' else line.split('#', 1)[0].rstrip('\n').split(inp['delimiter'])
            if t: rows.append((n, t))
    if not rows: raise SkipScan('%s: empty' % os.path.basename(path))
    heads = bool(inp.get('headings', False))
    if layout == 'columns':
        names = rows[0][1] if heads else list(inp.get('names') or ['C%d' % (i + 1) for i in range(len(rows[0][1]))])
        body = rows[1:] if heads else rows
        ncol = len(names)
        for n, t in body:
            if len(t) != ncol: raise RecipeProblem('%s line %d: %d values, %d columns expected' % (os.path.basename(path), n, len(t), ncol))
        cols = {nm: np.array([_num(t[j], '%s line %d column %s' % (os.path.basename(path), n, nm)) for n, t in body]) for j, nm in enumerate(names)}
    elif layout == 'rows':
        names = [t[0] for n, t in rows] if heads else list(inp.get('names') or ['R%d' % (i + 1) for i in range(len(rows))])
        cols = {nm: np.array([_num(x, '%s line %d' % (os.path.basename(path), n)) for x in (t[1:] if heads else t)]) for nm, (n, t) in zip(names, rows)}
    else: raise RecipeProblem('input layout must be columns, rows or bytes, not %r' % layout)
    if len(set(names)) != len(names): raise RecipeProblem('the column names are not all different: %s' % names)
    return names, cols, {nm: 'f' for nm in names}


# ---------------------------------------------------------------- actions (real numbers)
def _baseline(y, w):
    w = max(3, int(w) | 1); h = w // 2
    yp = np.pad(y, h, mode='edge'); mn = np.array([yp[i:i + w].min() for i in range(len(y))])
    return np.convolve(np.pad(mn, h, mode='reflect'), np.ones(w) / w, mode='valid')


def quantise(pos, w, posmax=127, wtot=2048):
    """the flows' integers: positions 0..1 -> rint(p*posmax); weights -> integers adding to wtot (the largest remainder takes the difference)"""
    p = np.rint(np.asarray(pos) * posmax).astype(np.int64)
    w = np.asarray(w, float); w = w / w.sum() * wtot; iw = np.floor(w).astype(np.int64); iw[np.argmax(w - iw)] += wtot - iw.sum()
    return p, iw


def _need(vals, n, act):
    if len(vals) < n: raise RecipeProblem('%s needs %d value%s, got %d' % (act, n, '' if n == 1 else 's', len(vals)))


def a_cover(ctx, ins, vals):
    _need(vals, 2, 'cover'); lo, hi = float(vals[0]), float(vals[1]); x = ins[0][0]
    if x[0] > lo + 1e-9 or x[-1] < hi - 1e-9: raise SkipScan('covers %.2f..%.2f, not %.2f..%.2f' % (x[0], x[-1], lo, hi))
    return [ins[0], ins[1]] if len(ins) > 1 else [ins[0]]


def a_resample(ctx, ins, vals):
    _need(vals, 3, 'resample'); n = int(vals[0]); lo, hi = float(vals[1]), float(vals[2]); g = np.linspace(lo, hi, n)
    return [(g, 'f'), (np.interp(g, ins[0][0], ins[1][0]), 'f')]


def a_baseline(ctx, ins, vals):
    _need(vals, 1, 'baseline'); x, y = ins[0][0], ins[1][0]; step = (x[-1] - x[0]) / (len(x) - 1); tot0 = y.sum()
    yy = np.clip(y - _baseline(y, float(vals[0]) / step), 0, None)
    if yy.sum() <= 0: raise SkipScan('nothing left after the baseline')
    ctx['mass_kept'] = yy.sum() / tot0
    return [ins[0], (yy, 'f')]


def a_normalise(ctx, ins, vals):
    y = ins[-1][0]; s = y.sum()
    if s <= 0: raise SkipScan('total is not positive, cannot make unit mass')
    return [(y / s, 'f')]


def a_scale01(ctx, ins, vals):
    x = ins[0][0]; n = len(x); d = np.diff(x)
    if n > 2 and np.abs(d - d.mean()).max() < 1e-9 * abs(d.mean()): return [(np.linspace(0.0, 1.0, n), 'f')]   # evenly spaced: exactly 0..1 with exact ends
    return [((x - x[0]) / (x[-1] - x[0]), 'f')]


def a_signature(ctx, ins, vals):
    nd = int(vals[0]) if vals else 64; p, w = U.signature(ins[0][0], ins[1][0], nd); return [(np.asarray(p), 'f'), (np.asarray(w), 'f')]


def a_quantise(ctx, ins, vals):
    pm = int(vals[0]) if vals else 127; wt = int(vals[1]) if len(vals) > 1 else 2048; p, w = quantise(ins[0][0], ins[1][0], pm, wt); return [(p, 'w'), (w, 'w')]


def _fbin(name, fn):
    def act(ctx, ins, vals):
        a = ins[0][0]
        if len(ins) > 1: b = ins[1][0]
        else:
            _need(vals, 1, name); b = vals[0] if isinstance(vals[0], np.ndarray) else float(vals[0])
        return [(fn(a, b), 'f')]
    return act


def a_to_words(ctx, ins, vals):
    """every input column -> whole 32-bit words: rint(value x scale), wrapped to 32 bits (scale: the first value, default 1)"""
    sc = float(vals[0]) if vals else 1.0; return [(np.rint(c[0] * sc).astype(np.int64) & M32, 'w') for c in ins]


def a_to_float(ctx, ins, vals): return [(c[0].astype(float), 'f') for c in ins]


# ---------------------------------------------------------------- actions (words, bytes)
def _words_of(col, act):
    a, k = col
    if k != 'w': raise RecipeProblem('%s works on whole 32-bit words but this column is real numbers: use to_words first' % act)
    return [int(v) & M32 for v in a]


def a_byte(ctx, ins, vals):
    _need(vals, 1, 'byte'); n = int(vals[0])
    if not 0 <= n <= 3: raise RecipeProblem('byte N: N is 0..3 (0 = least significant)')
    return [(np.array([(w >> (8 * n)) & 255 for w in _words_of(ins[0], 'byte')], dtype=np.int64), 'w')]


def a_unpack4(ctx, ins, vals):
    ws = _words_of(ins[0], 'unpack4'); return [(np.array([(w >> (8 * k)) & 255 for w in ws for k in range(4)], dtype=np.int64), 'w')]


def a_pack4(ctx, ins, vals):
    ws = _words_of(ins[0], 'pack4')
    if len(ws) % 4: raise RecipeProblem('pack4 needs a multiple of 4 values, got %d' % len(ws))
    if any(w > 255 for w in ws): raise RecipeProblem('pack4 takes bytes (0..255); a value is bigger')
    return [(np.array([ws[i] | ws[i + 1] << 8 | ws[i + 2] << 16 | ws[i + 3] << 24 for i in range(0, len(ws), 4)], dtype=np.int64), 'w')]


def a_bswap(ctx, ins, vals): return [(np.array([int.from_bytes(w.to_bytes(4, 'little'), 'big') for w in _words_of(ins[0], 'bswap')], dtype=np.int64), 'w')]


def a_hswap(ctx, ins, vals): return [(np.array([((w & 0xFFFF) << 16) | (w >> 16) for w in _words_of(ins[0], 'hswap')], dtype=np.int64), 'w')]


def a_crc32(ctx, ins, vals):
    b = b''.join(w.to_bytes(4, 'little') for w in _words_of(ins[0], 'crc32')); return [(np.array([zlib.crc32(b) & M32], dtype=np.int64), 'w')]


ACTIONS = {'cover': a_cover, 'resample': a_resample, 'baseline': a_baseline, 'normalise': a_normalise, 'scale01': a_scale01, 'signature': a_signature, 'quantise': a_quantise,
           'fadd': _fbin('fadd', np.add), 'fsub': _fbin('fsub', np.subtract), 'fmul': _fbin('fmul', np.multiply), 'fdiv': _fbin('fdiv', np.divide),
           'to_words': a_to_words, 'to_float': a_to_float, 'byte': a_byte, 'unpack4': a_unpack4, 'pack4': a_pack4, 'bswap': a_bswap, 'hswap': a_hswap, 'crc32': a_crc32}
WORD_STEPS = set(JM.STEP0) | set(JM.STEP1) | {'pair'}


def a_words(ctx, ins, vals, arg=0):
    """the designer's own recipe words (add 5, shl 2, xor arg, diff, prefix, pair add, ... then sum) on 32-bit words: jobmaker_v2.parse and reference, the card's arithmetic"""
    try: steps, red = JM.parse([str(v) for v in vals])
    except JM.RecipeError as e: raise RecipeProblem('recipe words %s: %s' % (' '.join(str(v) for v in vals), e))
    if len(ins) == 2:
        a, b = _words_of(ins[0], 'words'), _words_of(ins[1], 'words')
        if len(a) != len(b) or not steps or steps[0][0] != 'pair': raise RecipeProblem('two columns of equal length need the recipe to start with `pair OP` (first column OP second column)')
        inputs = a + b
    else: inputs = _words_of(ins[0], 'words')
    return [(np.array(JM.reference(steps, red, inputs, arg), dtype=np.int64), 'w')]


# ---------------------------------------------------------------- recipes
def check_recipe(r):
    """-> the recipe (checked: name, steps, labels) or RecipeProblem"""
    if r.get('format') != FORMAT: raise RecipeProblem('format must be %r' % FORMAT)
    if not NAME_RE.match(str(r.get('name', ''))): raise RecipeProblem('name: a to z, 0 to 9 and _ only, starts with a letter, at most 24 characters')
    acts = r.get('actions', {})
    for lab, ent in acts.items():
        if not isinstance(ent, dict) or not isinstance(ent.get('do'), list) or not ent['do']: raise RecipeProblem('action %r: needs "do": [item, ...]' % lab)
    def walk(lab, seen):
        if lab in seen: raise RecipeProblem('action %r uses itself (through %s)' % (lab, ' -> '.join(seen + [lab])))
        for it in acts[lab]['do']:
            w = it[0] if isinstance(it, list) else it
            if isinstance(w, str) and w.startswith('@'):
                if w[1:] not in acts: raise RecipeProblem('action %r uses @%s which is not in the library' % (lab, w[1:]))
                walk(w[1:], seen + [lab])
    for lab in acts: walk(lab, [])
    steps = r.get('steps', [])
    if not steps: raise RecipeProblem('no steps')
    made = set()
    for i, st in enumerate(steps, 1):
        if st.get('action') not in acts: raise RecipeProblem('step %d: action %r is not in the library' % (i, st.get('action')))
        if not isinstance(st.get('from'), list) or not isinstance(st.get('result'), list) or not st['from'] or not st['result']: raise RecipeProblem('step %d: needs "from": [...] and "result": [...]' % i)
    return r


def _run_label(label, ins, library, ctx, depth=0, table=None, acts=None):
    """one action label: its chain of items run in order.  Consecutive word steps (add, shl, diff, prefix, pair, then sum ...) are joined into ONE designer recipe, as the designer would write them."""
    if depth > 20: raise RecipeProblem('actions nested too deep at %r' % label)
    cur = ins; items = [it if isinstance(it, list) else [it] for it in acts[label]['do']]; i = 0
    def resolve(vals):
        vals = [table[v] if isinstance(v, str) and table is not None and v in table else v for v in vals]
        return [v[0] if isinstance(v, tuple) else v for v in vals]
    isword = lambda w: w in WORD_STEPS or w == 'then'
    while i < len(items):
        word = items[i][0]
        if isword(word):
            words = []
            while i < len(items) and isword(items[i][0]): words += [items[i][0]] + list(items[i][1:]); i += 1
            cur = a_words(ctx, cur, words); continue
        vals = resolve(items[i][1:]); i += 1
        if word.startswith('@'): cur = _run_label(word[1:], cur, library, ctx, depth + 1, table, acts)
        elif word.startswith('func:'):
            nm = word[5:]
            if library is None or nm not in library: raise RecipeProblem('func:%s is not in the library given (--library)' % nm)
            cur = a_words(ctx, cur, list(library[nm]))
        elif word in ACTIONS: cur = ACTIONS[word](ctx, cur, vals)
        else: raise RecipeProblem('unknown action word %r (import actions: %s; word steps: %s)' % (word, ', '.join(sorted(ACTIONS)), ', '.join(sorted(WORD_STEPS))))
    return cur


def apply_recipe(r, path, library=None):
    """one file through the recipe -> dict(table {name: (array, kind)}, log [(step, [(name, first values)])], ctx {mass_kept...})"""
    names, cols, kinds = read_table(path, r.get('input', {}))
    table = {nm: (cols[nm], kinds[nm]) for nm in names}; ctx = {}; log = []
    for i, st in enumerate(r['steps'], 1):
        for c in st['from']:
            if c not in table: raise RecipeProblem('step %d reads column %r which is not there (columns: %s)' % (i, c, ', '.join(table)))
        out = _run_label(st['action'], [table[c] for c in st['from']], library, ctx, 0, {k: v for k, v in table.items()}, r['actions'])
        if len(out) != len(st['result']): raise RecipeProblem('step %d: action %r makes %d column%s, "result" names %d' % (i, st['action'], len(out), '' if len(out) == 1 else 's', len(st['result'])))
        for nm, col in zip(st['result'], out): table[nm] = col
        log.append((i, [(nm, table[nm][0][:5].tolist(), len(table[nm][0])) for nm in st['result']]))
    return dict(table=table, log=log, ctx=ctx)


def files_of(src):
    if os.path.isfile(src): return [src]
    return sorted(set(glob.glob(os.path.join(src, '**', '*'), recursive=True)), key=lambda p: (os.path.basename(p), p))


def run(r, src, library=None, ext=None):
    """every file under src through the recipe -> dict(names, results [apply_recipe results], skipped [(name, why)]).  ext: only files with these endings (default: the recipe's input "extensions" list, else .xy .csv .dat .tsv, or any file for layout bytes; a text file with other letters, say .txt, is only read when named in "extensions")"""
    check_recipe(r); layout = r.get('input', {}).get('layout', 'columns')
    ext = ext or r.get('input', {}).get('extensions') or (None if layout == 'bytes' else ('.xy', '.csv', '.dat', '.tsv'))
    names = []; results = []; skipped = []
    for p in files_of(src):
        if os.path.isdir(p) or (ext and not p.lower().endswith(tuple(ext))): continue
        try: res = apply_recipe(r, p, library)
        except SkipScan as e: skipped.append((os.path.basename(p), str(e))); continue
        names.append(os.path.basename(p)); results.append(res)
    return dict(names=names, results=results, skipped=skipped)


def output_of(r, run_result):
    """the recipe's output block: mixture -> [(position array, weight array)]; table -> [{name: array}]; commands -> [lines]"""
    o = r.get('output', {}); kind = o.get('kind', 'table')
    if kind == 'mixture': return [(res['table'][o['position']][0], res['table'][o['weight']][0]) for res in run_result['results']]
    if kind == 'table': return [{c: res['table'][c][0] for c in o.get('columns', list(res['table']))} for res in run_result['results']]
    if kind == 'commands':
        lines = []
        cols = o['columns']
        for res in run_result['results']:
            arrs = [res['table'][c][0] for c in cols]; n = min(len(a) for a in arrs)
            for k in range(n):
                vals = {c: (int(a[k]) if res['table'][c][1] == 'w' else float(a[k])) for c, a in zip(cols, arrs)}
                lines.append(o['template'].format(**vals))
        return lines
    raise RecipeProblem('output kind must be mixture, table or commands')


def save_recipe(directory, r):
    """write DIR/NAME.json; a different recipe under an existing name is refused (a new version needs a new name)"""
    check_recipe(r); os.makedirs(directory, exist_ok=True); path = os.path.join(directory, r['name'] + '.json')
    text = json.dumps(r, indent=1, sort_keys=True)
    if os.path.exists(path) and json.dumps(json.load(open(path)), indent=1, sort_keys=True) != text: raise RecipeProblem('%s already exists with a different recipe: save the changed one under a new name' % r['name'])
    open(path, 'w').write(text + '\n'); return path


def main(argv=None, out=print):
    ap = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    ap.add_argument('recipe'); ap.add_argument('source'); ap.add_argument('--preview', action='store_true', help='print the first values of every column every step makes, for the first file')
    ap.add_argument('--out'); ap.add_argument('--commands'); ap.add_argument('--library')
    a = ap.parse_args(argv)
    try:
        r = check_recipe(json.load(open(a.recipe))); lib = None
        if a.library: lib = {e['name']: e['words'] for e in json.load(open(a.library)).get('lib', [])}
        rr = run(r, a.source, lib)
    except (RecipeProblem, OSError, ValueError) as e: out('recipe problem: %s' % e); return 2
    out('recipe %s: %d file%s read, %d left out' % (r['name'], len(rr['names']), '' if len(rr['names']) == 1 else 's', len(rr['skipped'])))
    for nm, why in rr['skipped']: out('  left out: %s (%s)' % (nm, why))
    if a.preview and rr['results']:
        out('first file: %s' % rr['names'][0])
        for i, cols in rr['results'][0]['log']:
            for nm, first, n in cols: out('  step %d -> %-10s %d values, first %s' % (i, nm, n, first))
    if not rr['results']: return 1
    o = output_of(r, rr)
    if r.get('output', {}).get('kind') == 'commands':
        out('%d command lines (a listing: nothing is run):' % len(o))
        for ln in o[:10]: out('  ' + ln)
        if a.commands: open(a.commands, 'w').write('\n'.join(o) + '\n'); out('saved %s' % a.commands)
    elif a.out:
        if r['output']['kind'] == 'mixture': np.savez(a.out, names=np.array(rr['names']), pos=np.array([p for p, w in o]), w=np.array([w for p, w in o]))
        else: np.savez(a.out, names=np.array(rr['names']), **{'%d_%s' % (i, k): v for i, t in enumerate(o) for k, v in t.items()})
        out('saved %s' % a.out)
    return 0


if __name__ == '__main__': sys.exit(main(sys.argv[1:]))
