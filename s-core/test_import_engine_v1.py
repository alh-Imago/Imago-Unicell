#!/usr/bin/env python3
"""test_import_engine_v1.py (ledger #1901): import_engine_v1: the PXRD recipe gives exactly unmix_import_v1's numbers; layouts; word steps equal the designer's reference; byte steps; real-number steps; errors; commands; recipes never changed under a name."""
import sys, os, json, zlib, tempfile
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); sys.path.insert(0, os.path.join(HERE, 'fpga'))
import numpy as np
import import_engine_v1 as E, unmix_import_v1 as IM, jobmaker_v2 as JM
bad = 0
def check(name, cond, extra=''):
    global bad; print('%-120s %s %s' % (name[:120], 'ok' if cond else 'FAIL', extra)); bad += (not cond)
def recipe(steps, actions, inp=None, out=None, name='t_one'):
    return {'format': E.FORMAT, 'name': name, 'input': inp or {'layout': 'columns', 'headings': False, 'names': ['a', 'b']}, 'actions': actions, 'steps': steps, 'output': out or {'kind': 'table'}}
def problem(r, text, fname='f.csv', **kw):
    with tempfile.TemporaryDirectory() as td:
        p = os.path.join(td, fname); open(p, 'w' if isinstance(text, str) else 'wb').write(text)
        return E.apply_recipe(r, p, **kw)
R = json.load(open(os.path.join(HERE, 'recipes', 'pxrd_4_21_v1.json')))
# 1 the PXRD recipe against unmix_import_v1
with tempfile.TemporaryDirectory() as td:
    rng = np.random.default_rng(3); xg = np.linspace(4.0, 21.52, 900)
    for i in range(7):
        c = 8 + 7 * rng.random(); y = 400 + 3000 * np.exp(-((xg - c) / 0.3) ** 2) + 2000 * np.exp(-((xg - 11 - i / 3.0) / 0.3) ** 2) + rng.random(900) * 20
        np.savetxt(os.path.join(td, 's%d.xy' % i), np.c_[xg, y], fmt='%.5f %.1f')
    np.savetxt(os.path.join(td, 'short.xy'), np.c_[xg[:300], y[:300]]); open(os.path.join(td, 'notes.txt'), 'w').write('not data')
    rr = E.run(R, td); out = E.output_of(R, rr); d = IM.load([td]); sig = IM.signatures(d)
    check('the PXRD recipe reads the same 7 scans and leaves out the same short one', rr['names'] == d['names'] and [n for n, _ in rr['skipped']] == [n for n, _ in d['skipped']] == ['short.xy'], str(rr['skipped'])[:60])
    check('its 64 positions and weights are EXACTLY unmix_import_v1\'s signatures (every scan)', all(np.array_equal(p, s_[0]) and np.array_equal(w, s_[1]) for (p, w), s_ in zip(out, sig)))
    check('the mass kept by the baseline step is the importer\'s', all(abs(res['ctx']['mass_kept'] - mk) < 1e-15 for res, mk in zip(rr['results'], d['mass_kept'])))
    rq = json.loads(json.dumps(R)); rq['name'] = 'pxrd_q_v1'; rq['steps'].append({'from': ['pos', 'w'], 'action': 'Q', 'result': ['ip', 'iw']}); rq['actions']['Q'] = {'do': [['quantise', 127, 2048]]}; rq['output'] = {'kind': 'mixture', 'position': 'ip', 'weight': 'iw'}
    oq = E.output_of(rq, E.run(rq, td)); import unmix_blind_ref_v1 as BR
    check('quantise: integer positions 0..127 and weights adding to 2048, equal to the blind flow\'s own rounding', all(np.array_equal(p, BR.quant_pos(s_[0])) and np.array_equal(w, BR.quant_w(s_[1])) and w.sum() == 2048 for (p, w), s_ in zip(oq, sig)))
    pvw = os.path.join(td, 'prev.npz'); rc = E.main([os.path.join(HERE, 'recipes', 'pxrd_4_21_v1.json'), td, '--preview', '--out', pvw], out=lambda *a: None)
    check('command line: runs, --out writes names, positions and weights', rc == 0 and np.load(pvw)['pos'].shape == (7, 64))
# 2 layouts
r = recipe([{'from': ['a', 'b'], 'action': 'Same', 'result': ['a2', 'b2']}], {'Same': {'do': [['fadd', 0]]}}, inp={'layout': 'columns', 'headings': True})
r['steps'][0]['from'] = ['H1']; r['steps'][0]['result'] = ['o']
res = problem(r, 'H1,H2\n1,2\n3,4\n5,6\n'); check('columns with headings in row 1: columns are named by the headings', list(res['table']) == ['H1', 'H2', 'o'] and res['table']['H2'][0].tolist() == [2, 4, 6])
r2 = recipe([{'from': ['p'], 'action': 'Same', 'result': ['o']}], {'Same': {'do': [['fadd', 1]]}}, inp={'layout': 'columns', 'headings': False, 'names': ['p', 'q']})
res = problem(r2, '1 2\n3 4\n'); check('no headings: the names given in the recipe are used (space separated), fadd 1 works', res['table']['o'][0].tolist() == [2, 4])
r3 = recipe([{'from': ['H1'], 'action': 'Same', 'result': ['o']}], {'Same': {'do': [['fadd', 1]]}}, inp={'layout': 'rows', 'headings': True})
res = problem(r3, 'H1,1,2,3\nH2,4,5,6\n'); check('layout rows, headings in column 1: each row is a variable', res['table']['H2'][0].tolist() == [4, 5, 6] and res['table']['o'][0].tolist() == [2, 3, 4])
r4 = recipe([{'from': ['words'], 'action': 'U', 'result': ['b']}], {'U': {'do': [['unpack4']]}}, inp={'layout': 'bytes'})
res = problem(r4, b'ABCDE'); check('layout bytes: 5 bytes -> 2 words, least significant byte first, padded with 0; unpack4 gives the bytes back', res['table']['words'][0].tolist() == [0x44434241, 0x45] and res['table']['b'][0].tolist() == [65, 66, 67, 68, 69, 0, 0, 0])
# 3 word steps are the designer's
r5 = recipe([{'from': ['w'], 'action': 'Inc', 'result': ['o']}], {'Inc': {'do': [['add', 1], ['shl', 2]]}}, inp={'layout': 'columns', 'headings': False, 'names': ['f']})
r5['steps'].insert(0, {'from': ['f'], 'action': 'W', 'result': ['w']}); r5['actions']['W'] = {'do': [['to_words', 1]]}
res = problem(r5, '1\n2\n4294967295\n'); check('add 1 then shl 2 on words, wrapping at 32 bits (4294967295 + 1 -> 0), as the card does', res['table']['o'][0].tolist() == [8, 12, 0], res['table']['o'][0].tolist())
steps, red = JM.parse(['diff', 'then', 'max']); check('the same words through the designer reference agree (diff then max)', JM.reference(steps, red, [5, 9, 20], 0) == [11])
r6 = recipe([{'from': ['f'], 'action': 'W', 'result': ['w']}, {'from': ['w'], 'action': 'D', 'result': ['o']}], {'W': {'do': [['to_words', 1]]}, 'D': {'do': [['diff']]}}, inp={'layout': 'columns', 'headings': False, 'names': ['f']})
res = problem(r6, '5\n9\n20\n'); check('diff: subtract the previous word (first minus 0)', res['table']['o'][0].tolist() == [5, 4, 11])
r7 = recipe([{'from': ['f'], 'action': 'W', 'result': ['w']}, {'from': ['w'], 'action': 'P', 'result': ['o']}], {'W': {'do': [['to_words', 1]]}, 'P': {'do': [['prefix'], ['then', 'sum']]}}, inp={'layout': 'columns', 'headings': False, 'names': ['f']})
res = problem(r7, '1\n2\n3\n'); check('running total then sum of results: (1,3,6) -> 10', res['table']['o'][0].tolist() == [10])
r8 = recipe([{'from': ['f', 'g'], 'action': 'W', 'result': ['a2', 'b2']}, {'from': ['a2', 'b2'], 'action': 'Pa', 'result': ['o']}], {'W': {'do': [['to_words', 1]]}, 'Pa': {'do': [['pair', 'sub']]}}, inp={'layout': 'columns', 'headings': False, 'names': ['f', 'g']})
res = problem(r8, '10 3\n20 5\n'); check('two columns with pair sub: first minus second, word by word', res['table']['o'][0].tolist() == [7, 15])
# 4 bytes
words = [0x11223344, 0xDEADBEEF, 0xFFFFFFFF, 0]
rb = recipe([{'from': ['words'], 'action': 'U', 'result': ['u']}, {'from': ['u'], 'action': 'P', 'result': ['p']}, {'from': ['words'], 'action': 'S', 'result': ['s']}, {'from': ['words'], 'action': 'H', 'result': ['h']}, {'from': ['words'], 'action': 'C', 'result': ['c']}, {'from': ['words'], 'action': 'B2', 'result': ['b2']}],
            {'U': {'do': [['unpack4']]}, 'P': {'do': [['pack4']]}, 'S': {'do': [['bswap']]}, 'H': {'do': [['hswap']]}, 'C': {'do': [['crc32']]}, 'B2': {'do': [['byte', 2]]}}, inp={'layout': 'bytes'})
raw = b''.join(w.to_bytes(4, 'little') for w in words); res = problem(rb, raw, 'x.bin')['table']
check('pack4(unpack4(w)) gives the words back', res['p'][0].tolist() == words)
check('bswap reverses the four bytes (0x11223344 -> 0x44332211), hswap swaps the halfwords (-> 0x33441122)', res['s'][0].tolist()[0] == 0x44332211 and res['h'][0].tolist()[0] == 0x33441122)
check('crc32 of the words as bytes (least significant first) equals zlib.crc32', res['c'][0].tolist() == [zlib.crc32(raw)])
check('byte 2 is the third byte from the bottom (0x11223344 -> 0x22)', res['b2'][0].tolist()[0] == 0x22)
# 5 labels inside labels, the designer library
r9 = recipe([{'from': ['f'], 'action': 'W', 'result': ['w']}, {'from': ['w'], 'action': 'Both', 'result': ['o']}], {'W': {'do': [['to_words', 1]]}, 'Inc': {'do': [['add', 1]]}, 'Both': {'do': ['@Inc', ['shl', 1], 'func:dbl']}}, inp={'layout': 'columns', 'headings': False, 'names': ['f']})
res = problem(r9, '1\n2\n', library={'dbl': ['mul', 2]}); check('@label in a chain, and func:NAME from the designer library: ((x+1) shl 1) mul 2', res['table']['o'][0].tolist() == [8, 12])
# 6 errors say where
def fails(r, text, what, **kw):
    try: problem(r, text, **kw); return False
    except E.RecipeProblem as e: return what in str(e)
check('an unknown action word is named', fails(recipe([{'from': ['a'], 'action': 'X', 'result': ['o']}], {'X': {'do': [['frobnicate']]}}), '1 2\n', 'frobnicate'))
check('a column that is not there is named, with the columns that are', fails(recipe([{'from': ['zz'], 'action': 'X', 'result': ['o']}], {'X': {'do': [['fadd', 1]]}}), '1 2\n', "'zz'"))
check('a result count that does not match is refused', fails(recipe([{'from': ['a'], 'action': 'X', 'result': ['o', 'p']}], {'X': {'do': [['fadd', 1]]}}), '1 2\n', 'makes 1 column'))
check('a word step on real numbers is refused with the way out (to_words)', fails(recipe([{'from': ['a'], 'action': 'X', 'result': ['o']}], {'X': {'do': [['add', 1]]}}), '1 2\n', 'to_words'))
check('a cell that is not a number is named with its line and column', fails(recipe([{'from': ['a'], 'action': 'X', 'result': ['o']}], {'X': {'do': [['fadd', 1]]}}), '1 2\n3 x\n', 'line 2 column b'))
check('a row with the wrong number of values is named', fails(recipe([{'from': ['a'], 'action': 'X', 'result': ['o']}], {'X': {'do': [['fadd', 1]]}}), '1 2\n3\n', 'line 2'))
for nm, rr_ in (('a label that uses itself', recipe([{'from': ['a'], 'action': 'X', 'result': ['o']}], {'X': {'do': ['@X']}})), ('a missing @label', recipe([{'from': ['a'], 'action': 'X', 'result': ['o']}], {'X': {'do': ['@Y']}})), ('a wrong format tag', dict(recipe([{'from': ['a'], 'action': 'X', 'result': ['o']}], {'X': {'do': [['fadd', 1]]}}), format='nope')), ('a bad name', recipe([{'from': ['a'], 'action': 'X', 'result': ['o']}], {'X': {'do': [['fadd', 1]]}}, name='Bad Name'))):
    try: E.check_recipe(rr_); ok_ = False
    except E.RecipeProblem: ok_ = True
    check('refused when the recipe has ' + nm, ok_)
# 7 commands
rc_ = recipe([{'from': ['a'], 'action': 'Same', 'result': ['x']}, {'from': ['b'], 'action': 'Same', 'result': ['y']}], {'Same': {'do': [['fadd', 0]]}}, out={'kind': 'commands', 'columns': ['x', 'y'], 'template': 'seq {x} {y}'}, inp={'layout': 'columns', 'headings': False, 'names': ['a', 'b']})
with tempfile.TemporaryDirectory() as td:
    open(os.path.join(td, 'c.csv'), 'w').write('1,2\n3,4\n'); rr = E.run(rc_, td); lines = E.output_of(rc_, rr)
    check('commands output: one filled-in line per row, a listing only', lines == ['seq 1.0 2.0', 'seq 3.0 4.0'], str(lines))
# 8 saved recipes are never changed under a name
with tempfile.TemporaryDirectory() as td:
    p1 = E.save_recipe(td, R); E.save_recipe(td, R); R2 = json.loads(json.dumps(R)); R2['actions']['Clean'] = {'do': [['baseline', 2.0]]}
    try: E.save_recipe(td, R2); ok_ = False
    except E.RecipeProblem as e: ok_ = 'new name' in str(e)
    check('saving the same recipe again is fine; a changed recipe under the same name is refused and the file is unchanged', ok_ and json.load(open(p1)) == R)
# 9 on the real scans, if they are here
real = '/tmp/ds'
if os.path.isdir(real):
    folders = [os.path.join(real, f) for f in sorted(os.listdir(real)) if f.startswith(('ef85', 'cca1', '1b6a'))]
    if folders:
        rr = E.run(R, folders[0]); [rr['names'].extend([]) for _ in ()]
        allr = [E.run(R, f) for f in folders]; names = sum((x['names'] for x in allr), []); outs = sum((E.output_of(R, x) for x in allr), [])
        d = IM.load(folders); sig = dict(zip(d['names'], IM.signatures(d)))
        check('on the real scans (%d): every signature is exactly the importer\'s' % len(names), len(names) == len(d['names']) == 31 and all(np.array_equal(p, sig[n][0]) and np.array_equal(w, sig[n][1]) for n, (p, w) in zip(names, outs)))
print('ALL PASSED' if not bad else '%d FAILED' % bad); sys.exit(1 if bad else 0)
