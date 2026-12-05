"""test_score_jk_v1.py (ledger #1828): the JTAG scan window in the names and commands: score_pick_v10 (name, legality, commands), score_build_v8 (prepare), score_store_v6 (name, record), score_shell_v42 (`pick`, `build` without go, the SCORE_JTAG_K setting follows the build the shell holds) and host_sc.py (uses jtagport_v2).  No card, no Vivado, no iverilog."""
import os, sys, io, json, tempfile
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import score_pick_v10 as PK, score_build_v8 as BD, score_store_v6 as ST, score_shell_v42 as S
bad = 0
def check(name, cond):
    global bad
    print('%-130s %s' % (name, 'ok' if cond else 'FAIL')); bad += (not cond)
N = 'ht4s8u32n2i1024d8192j128'
p = PK.parse_name(N)
check('parse_name reads d8192j128: dsh 8192, jk 128', p and p['dsh'] == 8192 and p['jk'] == 128 and p['nb'] == 4)
check('no j part: jk 32 (every older name parses as before)', all(PK.parse_name(n)['jk'] == 32 for n in ('ht4s8u32n2i1024', 'ht4s8u32n2i1024d8192', 'hp4s16u16n1i1024', 'hs2s24u32n1i1024')))
check('j without d: ht4s8u32n2i1024j64 gives dsh 256, jk 64', PK.parse_name('ht4s8u32n2i1024j64')['dsh'] == 256 and PK.parse_name('ht4s8u32n2i1024j64')['jk'] == 64)
check('short_name and project_name build the same suffix', PK.short_name(6, 4, 8, 32, 2, 1024, 8192, 128) == N and PK.project_name(6, 4, 8, 32, 2, 1024, 8192, 128) == 'sc_k7_' + N and PK.short_name(6, 4, 8, 32, 2, 1024, 256, 128).endswith('i1024j128'))
check('legal: 128 at level 6 ok; 0 and 256 refused; 128 at level 5 refused', not PK.legal(4, 8, 32, 2, 1024, 6, 8192, 128) and PK.legal(4, 8, 32, 2, 1024, 6, 256, 0) and PK.legal(4, 8, 32, 2, 1024, 6, 256, 256) and PK.legal(4, 8, 32, 2, 1024, 5, 256, 128))
r = PK.pick_report(4, 8, 32, 2, 1024, 6, 8192, 128)
check('pick report: files line names sc_sys_v31, sc_block_v12, sc_top_k7_v25; commands use make_mb_v21.py with 8192 128 and stage_mb_v19.sh', 'dispatcher sc_sys_v31, block sc_block_v12, top sc_top_k7_v25' in r and 'make_mb_v21.py 4 8 5 2 1024 6 8192 128' in r and 'stage_mb_v19.sh' in r)
check('pick report: the window line says it is not measured and names SCORE_JTAG_K', 'JTAG scan window: 128 bytes' in r and 'SCORE_JTAG_K=128' in r and 'not measured' in r)
r32 = PK.pick_report(4, 8, 32, 2, 1024, 6, 8192)
check('pick report without jk is as v9: make_mb_v20.py 4 8 5 2 1024 6 8192, stage_mb_v18.sh, no window line', 'make_mb_v20.py 4 8 5 2 1024 6 8192' in r32 and 'stage_mb_v18.sh' in r32 and 'JTAG scan window' not in r32 and 'sc_top_k7_v24' in r32)
check('recipe_sources: jk 128 gives v31 / v12 / v25; dsh 8192 alone gives v24; neither gives v23', PK.recipe_sources(6, 32, 256, 128)[-1] == 'sc_top_k7_v25' and PK.recipe_sources(6, 32, 8192)[-1] == 'sc_top_k7_v24' and PK.recipe_sources(6, 32)[-1] == 'sc_top_k7_v23')
d = tempfile.mkdtemp()
for kw in (dict(dsh=8192, jk=128), dict(jk=255), dict(dsh=4096, jk=64)):
    i = BD.prepare(6, 4, 8, 32, 2, 1024, store=d, **kw)
    check('prepare %s: every step ok incl. the recipe list equal to the generator Makefile' % kw, i['ok'] and any('make_mb_v21.py' in t for t, _ in i['steps']) and any('stage_mb_v19.sh' in t for t, _ in i['steps']))
try: BD.prepare(5, 4, 8, 32, 2, 1024, store=d, jk=128); r = 'no error'
except ValueError as e: r = str(e)
check('prepare below level 6 with jk 128 is refused', 'level 6' in r)
check('store NAME_RE reads the j part', ST.NAME_RE.match(N).group(8) == '128' and ST.NAME_RE.match('ht4s8u32n2i1024').group(8) is None)
sh = S.Shell(out=io.StringIO()); sh.set['linkcheck'] = False
os.environ.pop('SCORE_JTAG_K', None)
sh.build = {'name': N}; check('the shell holding a j128 build sets SCORE_JTAG_K=128', os.environ.get('SCORE_JTAG_K') == '128')
sh.build = {'name': 'ht4s8u32n2i1024d8192'}; check('holding a build without j removes it (32)', 'SCORE_JTAG_K' not in os.environ)
sh.build = {'name': 'mine', 'jk': 64}; check('a record with its own jk (a name of your own) sets it', os.environ.get('SCORE_JTAG_K') == '64')
sh.build = None; check('no build removes it', 'SCORE_JTAG_K' not in os.environ)
buf = io.StringIO(); sh = S.Shell(out=buf); sh.set['linkcheck'] = False
sh.run_lines('pick 4 8 32 2 1024 6 dsh=8192 jk=128'); o = buf.getvalue()
check('shell: pick ... dsh=8192 jk=128 names the build and the v21 generator', N in o and 'make_mb_v21.py' in o)
buf.truncate(0); buf.seek(0); sh.run_lines('pick 4 8 32 2 1024 5 jk=128'); check('shell: pick at level 5 with jk=128 is refused with the reason', 'level 6' in buf.getvalue())
src = open(os.path.join(HERE, 'host_sc.py')).read()
check('host_sc.py imports jtagport_v2', 'import jtagport_v2 as jtagport' in src)
print('FAILED %d' % bad if bad else 'ALL PASSED'); sys.exit(1 if bad else 0)
