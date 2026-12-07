"""test_import_editor_v1.py (ledger #1904): the import editor page (editor/import_editor_v1.html).  The page's CORE (state -> recipe JSON, and the checks) is run in node; the recipe it makes for the PXRD example
must equal recipes/pxrd_4_21_v1.json (but for the one-line 'about') and give the engine's own numbers on a generated scan; the checks must catch the mistakes the engine would.  Needs node.  python3 test_import_editor_v1.py"""
import os, sys, json, subprocess, tempfile, shutil
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import import_engine_v1 as E
if not shutil.which('node'): print('SKIP: node is not installed'); sys.exit(2)
bad = 0
def check(n, c):
    global bad; print('%-112s %s' % (n, 'ok' if c else 'FAIL')); bad += (not c)
html = open(os.path.join(HERE, 'editor', 'import_editor_v1.html')).read()
core = html.split('/*CORE-START*/')[1].split('/*CORE-END*/')[0]
def node(js):
    p = tempfile.mktemp(suffix='.js'); open(p, 'w').write(core + '\n' + js)
    r = subprocess.run(['node', p], capture_output=True, text=True); os.remove(p)
    if r.returncode: raise RuntimeError(r.stderr)
    return json.loads(r.stdout)
res = node('const S = exampleState(); console.log(JSON.stringify({recipe: buildRecipe(S), errs: checkRecipe(S)}));')
mine = res['recipe']; ref = json.load(open(os.path.join(HERE, 'recipes', 'pxrd_4_21_v1.json')))
check('the example state gives no errors', res['errs'] == [])
a = dict(mine); b = dict(ref); a.pop('about'); b.pop('about')
check('the recipe the page builds equals recipes/pxrd_4_21_v1.json (except the about line)', a == b)
check('the engine accepts it (check_recipe)', E.check_recipe(json.loads(json.dumps(mine))) is not None)
d = tempfile.mkdtemp(); x = np.linspace(4.0, 21.52, 2201); y = 400 + 3000 * np.exp(-((x - 8) / 0.3) ** 2)
p = os.path.join(d, 's.xy'); open(p, 'w').write('\n'.join('%.5f %.1f' % (u, v) for u, v in zip(x, y)) + '\n')
r1 = E.apply_recipe(mine, p); r2 = E.apply_recipe(ref, p)
check('on a generated scan the page\'s recipe gives exactly the same positions and weights as the saved one', np.array_equal(r1['table']['pos'][0], r2['table']['pos'][0]) and np.array_equal(r1['table']['w'][0], r2['table']['w'][0]))
def errs_of(mod):
    return node('const S = exampleState(); ' + mod + ' console.log(JSON.stringify(checkRecipe(S)));')
e = errs_of("S.steps[1].from = 'nosuch y0'; S.columns = ['C1','C2'];"); check('a step reading a column nobody makes is caught', any('nosuch' in s for s in e))
e = errs_of("S.steps[0].action = 'Nope';"); check('a step using an action that is not in the library is caught', any('Nope' in s for s in e))
e = errs_of("S.labs[0].items.push({word: '@Range', values: ''});"); check('an action that uses itself is caught', any('uses itself' in s for s in e))
e = errs_of("S.labs[0].items.push({word: '@Ghost', values: ''});"); check('@NAME of an action that does not exist is caught', any('Ghost' in s for s in e))
e = errs_of("S.labs[1].items[0].word = 'resamplee';"); check('an unknown action word is caught', any('unknown word' in s for s in e))
e = errs_of("S.name = '9bad';"); check('a bad recipe name is caught', any('recipe name' in s for s in e))
e = errs_of("S.out.weight = 'zz';"); check('an output column no step makes is caught', any('zz' in s for s in e))
e = errs_of("S.steps = [];"); check('no steps is caught', any('no steps' in s for s in e))
# a commands recipe built by the page runs in the engine
js = "const S = emptyState(); S.name='sumrows_p'; S.input={layout:'columns',headings:'yes',names:'',exts:''}; S.columns=['alpha','beta'];" \
     "S.labs=[{name:'Same',items:[{word:'fadd',values:'0'}]}]; S.steps=[{from:'alpha',action:'Same',result:'x'},{from:'beta',action:'Same',result:'y'}];" \
     "S.out={kind:'commands',position:'',weight:'',columns:'x y',template:'add vsum {x:.0f} {y:.0f}'}; console.log(JSON.stringify({recipe: buildRecipe(S), errs: checkRecipe(S)}));"
res = node(js); check('a commands recipe made by the page has no errors', res['errs'] == [])
f = os.path.join(d, 'c.csv'); open(f, 'w').write('alpha,beta\n1,10\n2,20\n')
rr = E.run(E.check_recipe(res['recipe']), f); o = E.output_of(res['recipe'], rr)
check('and the engine makes its listing: add vsum 1 10 / add vsum 2 20', o == ['add vsum 1 10', 'add vsum 2 20'])
# word steps and a label that uses another one
js = "const S = emptyState(); S.name='words_p'; S.input={layout:'bytes',headings:'yes',names:'',exts:''}; S.columns=['words'];" \
     "S.labs=[{name:'Bump',items:[{word:'add',values:'5'},{word:'shl',values:'1'}]},{name:'Both',items:[{word:'@Bump',values:''},{word:'then',values:'sum'}]}]; S.steps=[{from:'words',action:'Both',result:'t'}];" \
     "S.out={kind:'table',position:'',weight:'',columns:'t',template:''}; console.log(JSON.stringify({recipe: buildRecipe(S), errs: checkRecipe(S)}));"
res = node(js); check('a bytes recipe with word steps and @label has no errors', res['errs'] == [])
f = os.path.join(d, 'b.bin'); open(f, 'wb').write(bytes([1, 0, 0, 0, 2, 0, 0, 0]))
rr = E.run(E.check_recipe(res['recipe']), f); o = E.output_of(res['recipe'], rr)
check('and the engine gives (1+5)*2 + (2+5)*2 = 26', int(o[0]['t'][0]) == 26)
print('FAILED %d' % bad if bad else 'ALL PASSED'); sys.exit(1 if bad else 0)
