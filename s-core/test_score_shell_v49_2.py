"""test_score_shell_v49_2.py (ledger #1909): test_score_shell_v49.py with the made-up serial port /dev/ttyUSB1 replaced by one that cannot exist (/dev/ttyUSB_no_such_9), because the test failed on a machine where a real /dev/ttyUSB1 is present.  Old header: test_score_shell_v49.py (ledger #1908; clone of test_score_shell_v48.py with the names changed and the v49 checks added at the end).  Old header: test_score_shell_v49.py (ledger #1902; clone of test_score_shell_v47.py with the names changed and the `import` checks added at the end).  Old header: test_score_shell_v49.py (ledger #1851; clone of test_score_shell_v46.py with the names changed; clone of test_score_shell_v45.py with the names changed and the scblocks check pointing at scblocks_v9; clone of test_score_shell_v44.py with the names changed and the build check pointing at score_build_v9; clone of test_score_shell_v43.py with the names changed and the scblocks check pointing at scblocks_v8).  Old header: test_score_shell_v49.py (ledger #1834; clone of test_score_shell_v42.py with the names changed).  Old header: test_score_shell_v42.py (ledger #1785; clone of test_score_shell_v37.py with the names changed and the v38 checks added at the end: `load` closes the OpenOCD links that runs left open, `release`, the link watcher).  test_score_shell_v37.py (ledger #1744; clone of test_score_shell_v32.py with the shell name and the version changed, the link-check wait set to 0, and the v34 checks added at the end).  test_score_shell_v32.py (ledger #1740; clone of test_score_shell_v31.py with the shell name changed and the v32 checks added at the end).  test_score_shell_v31.py (ledger #1723; clone of test_score_shell_v30.py, level 6 estimate checks changed and v31 checks added at the end).  test_score_shell_v30.py (ledger #1717; clone of test_score_shell_v29.py, with the picker note checked at the end): score_shell_v30 (clone of test_score_shell_v5.py, ledger #1556; the wave tests are in test_score_waves_v1.py): commands, job entry, save/open round trip, planning, a fake run, completion, live colouring, the help file.  No card.  python3 test_score_shell_v30.py"""
import types, os, sys, io, json, subprocess, tempfile, time
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import score_shell_v49 as S, scbatch
S.LINK_WAIT = 0
bad = 0
def check(name, cond):
    global bad
    print('%-108s %s' % (name, 'ok' if cond else 'FAIL')); bad += (not cond)
def fresh():
    buf = io.StringIO(); sh = S.Shell(out=buf); sh.set['linkcheck'] = False; return sh, buf      # the older tests do not touch the link check: the new tests at the end switch it on
def do(sh, buf, text): buf.truncate(0); buf.seek(0); sh.run_lines(text); return buf.getvalue()

sh, buf = fresh()
o = do(sh, buf, 'add vsum 1 2 3 4')
check('add vsum 1 2 3 4: added, expected answer [10] shown at once', 'added job 0' in o and '[10]' in o)
o = do(sh, buf, 'add vmax seq 5 80 3'); check('add vmax seq 5 80 3: the library program comes in by itself, answer 242', '[242]' in o and 'vmax' in sh.programs)
o = do(sh, buf, 'add vxor 1 2 3 arg=255'); check('add with arg=: vxor answer [254, 253, 252]', '[254, 253, 252]' in o)
o = do(sh, buf, 'add vsum 0x10 0x20'); check('hex numbers: 0x10 + 0x20 = 48', '[48]' in o)
o = do(sh, buf, 'add nosuch 1'); check('an unknown kind is an error naming the kinds, nothing added', 'unknown kind' in o and len(sh.jobs) == 4)
o = do(sh, buf, 'add vsum 12abc'); check('a bad number is an error, nothing added', 'not a number' in o and len(sh.jobs) == 4)
o = do(sh, buf, 'add vsum seq 1 5'); check('seq with a missing argument is an error', 'seq needs' in o and len(sh.jobs) == 4)
o = do(sh, buf, 'add vsum 1 2 lw=9'); check('a width the compiler refuses is an error from the host (nothing added)', 'lw must be' in o and len(sh.jobs) == 4)
o = do(sh, buf, 'foo'); check('an unknown command is an error with a hint', 'unknown command' in o)
o = do(sh, buf, 'list'); check('list shows 4 jobs numbered, not saved', '  3  ' in o and '4 job(s)' in o and 'not saved' in o)
o = do(sh, buf, 'show'); check('show prints the answers', '[10]' in o and '[242]' in o)
o = do(sh, buf, 'dup 0 2; remove 5'); check('dup 0 2 adds two copies; remove 5 removes one (4 + 2 - 1 = 5 jobs)', len(sh.jobs) == 5)
sh3, buf3 = fresh()
o = do(sh3, buf3, 'add vsum seq 1 300 1'); check('a job too long for the shared RAM (300 words, build of 256) is added with a warning that says why and the limit (247)', 'added job 0' in o and 'warning' in o and '247' in o)
o = do(sh3, buf3, 'plan'); check('plan refuses it on the default size (the compiler says it cannot fit)', 'cannot fit' in o)
o = do(sh3, buf3, 'set dsh 1024; plan'); check('set dsh 1024: plan accepts the same job (a bigger build)', 'cannot fit' not in o and 'shared 309/1024' in o)
o = do(sh3, buf3, 'add vsum 1 2 3'); check('no warning for a job that fits', 'warning' not in o)
# save / open round trip, and the file works with the existing tools
d = tempfile.mkdtemp(); f = os.path.join(d, 'mine.json')
o = do(sh, buf, 'save %s' % f); check('save writes a job file', 'saved 5 job(s)' in o and os.path.exists(f))
tasks = scbatch.load_jobs(f); check('the saved file loads with scbatch.load_jobs (the tool scblocks.py uses): 5 jobs, same answers', [t.expected() for t in tasks] == [[10], [242], [254, 253, 252], [48], [10]])
sh2, buf2 = fresh(); o = do(sh2, buf2, 'open %s' % f); check('open reads it back: 5 jobs, programs restored', 'opened 5 job(s)' in o and 'vmax' in sh2.programs and 'vxor' in sh2.programs)
check('the round trip keeps the jobs exactly', sh2.jobs == sh.jobs)
o = do(sh2, buf2, 'open /nonexistent.json'); check('open of a missing file is an error, not a crash', 'error' in o)
# quit warning
sh3, buf3 = fresh(); do(sh3, buf3, 'add vsum 1; quit'); check('quit with unsaved jobs warns once', not sh3.quit and 'not saved' in buf3.getvalue())
do(sh3, buf3, 'quit'); check('...and the second quit leaves', sh3.quit)
# settings and plan
o = do(sh, buf, 'set blocks 1; set lw 2; set order width; set estimate off'); check('set: blocks, lw, order accepted', sh.set['blocks'] == 1 and sh.set['lw'] == 2 and sh.set['order'] == 'width')
o = do(sh, buf, 'set order sideways'); check('set order with a bad value is an error', 'auto, kind or width' in o)
o = do(sh, buf, 'set nosuch 1'); check('set of an unknown setting is an error', 'unknown setting' in o)
o = do(sh, buf, 'plan'); check('plan prints batches', 'batch 0' in o and 'jobs (' in o)
shp, bp = fresh(); do(shp, bp, 'open jobs_order_test2.json') if False else None
doc = json.load(open(os.path.join(HERE, 'jobs_order_test2.json')))
shp.jobs = doc['jobs']; shp.programs = {p['name']: p for p in doc['programs']}
o = do(shp, bp, 'set lw auto; set profile example_2x8_nu3_v2; set estimate on; set slices 8; set unit-lw 3; plan')
check('plan with the estimate: vsum lw2, the vgain jobs lw0, vsum submitted first (the choice of #1411)', 'vsum:lw2' in o and 'vgain:lw0' in o and 'submit order: vsum lw2' in o)
# register a program of your own
sh4, buf4 = fresh()
o = do(sh4, buf4, 'register mycount programs/vcount.s expect=programs.examples_v3:vcount_ref out=1; add mycount 1 2 300 arg=100')
check('register your own program, then add a job of that kind (answer [1])', 'registered mycount' in o and '[1]' in o)
o = do(sh4, buf4, 'register bad programs/nosuchfile.s'); check('register of a missing file is an error', 'error' in o)
o = do(sh4, buf4, 'programs'); check('programs lists yours', 'mycount' in o)
# run with a fake link: the shell passes the right arguments, writes through --out and compares
sh5, buf5 = fresh(); do(sh5, buf5, 'add vsum 1 2 3 4; add vmax 7 99 42 13; set blocks 1; set unit-lw 3')
seen = {}
def fake(args):
    seen['args'] = args; out = args[args.index('--out') + 1]
    json.dump([{'job': 0, 'kind': 'vsum', 'result': [10]}, {'job': 1, 'kind': 'vmax', 'result': [99]}], open(out, 'w'))
    return 0, '2 of 2 jobs correct\n'
sh5._call_scblocks = fake; sh5.set['out'] = os.path.join(d, 'r.json')
o = do(sh5, buf5, 'run')
check('run: calls scblocks with port jtag, blocks, submit order, --out; then compares: 2 jobs MATCH', seen['args'][0] == 'jtag' and '--blocks' in seen['args'] and '--out' in seen['args'] and o.count('MATCH') == 2 and '2 of 2 jobs match' in o)
def fake_bad(args):
    out = args[args.index('--out') + 1]; json.dump([{'job': 0, 'kind': 'vsum', 'result': [11]}, {'job': 1, 'kind': 'vmax', 'result': [99]}], open(out, 'w')); return 0, '1 of 2 jobs correct\n'
sh5._call_scblocks = fake_bad; o = do(sh5, buf5, 'run'); check('run with a wrong card number: DIFFERENT shown', 'DIFFERENT' in o and '1 of 2 jobs match' in o)
sh5._call_scblocks = lambda args: (1, 'board not found\n'); o = do(sh5, buf5, 'run'); check('run that fails: error, no compare', 'did not finish' in o and 'MATCH' not in o)
# completion
sh6, _ = fresh()
check('completion: first word = the commands', 'add' in S.completions(sh6, 'ad') and 'plan' in S.completions(sh6, ''))
check('completion: after add = the kinds', 'vmax' in S.completions(sh6, 'add ') and 'vsum' in S.completions(sh6, 'add v'))
check('completion: after add KIND = the options', 'arg=' in S.completions(sh6, 'add vsum 1 ') and 'seq' in S.completions(sh6, 'add vmax '))
check('completion: set, then the values of a setting', 'estimate' in S.completions(sh6, 'set ') and 'auto' in S.completions(sh6, 'set lw '))
check('completion: help lists commands; file names for open', 'save' in S.completions(sh6, 'help ') and any(x.startswith('ladder_1') for x in S.completions(sh6, 'open ladder_1')))
# live colouring (pure function, no terminal needed)
tk = S.tokenize(sh6, 'add vmax 5 0x10 arg=100')
check('colouring: command, kind, numbers, option', [s for s, t in tk if s != 'ws'] == ['command', 'kind', 'number', 'number', 'option'])
check('colouring: an unknown command and an unknown kind are marked bad', S.tokenize(sh6, 'zzz')[0][0] == 'badcommand' and S.tokenize(sh6, 'add zzz 1')[2][0] == 'badcommand')
check('colouring: the coloured line carries ANSI codes and the same text', S.render(sh6, 'add vsum 1').count('\033[') >= 4 and S.render(sh6, 'add vsum 1').replace('\033[0m', '').replace('\033[32m', '').replace('\033[36m', '').replace('\033[33m', '') == 'add vsum 1')

# ---------------- the build store: store, builds, target, fit, use, load (fake loader and fake card, no hardware)
import make_manifest_v2 as M, score_store_v6 as ST, types
sd = tempfile.mkdtemp(prefix='score_store_test_')
os.environ['SCORE_SHELL_CONFIG'] = os.path.join(sd, 'cfg.json')
HDR = '    WNS(ns)      TNS(ns)  TNS Failing Endpoints  TNS Total Endpoints      WHS(ns)      THS(ns)  THS Failing Endpoints  THS Total Endpoints\n    -------      -------  ---------------------  -------------------      -------      -------  ---------------------  -------------------\n'
def mkbuild(nb, s, ulw, imem, slack=None, bit=True):
    p, m = M.write(nb, s, ulw, 1, imem, outdir=sd); n = m['build']
    os.makedirs(os.path.join(sd, 'vivado_out_' + n), exist_ok=True)
    if bit: open(os.path.join(sd, 'vivado_out_%s' % n, n + '.bit'), 'w').write('fake bitstream')
    if slack is not None:
        open(os.path.join(sd, 'vivado_out_%s' % n, 'timing_summary.txt'), 'w').write(HDR + '   %.3f        0.000   %5d               129794        %.3f        0.000                      0               129794\n' % (slack[0], 0 if slack[0] > 0 else 7, slack[1]))
    return n
good = mkbuild(2, 8, 0, 128, (0.358, 0.048)); failed = mkbuild(2, 8, 4, 128, (-0.210, 0.030)); unknown = mkbuild(2, 4, 0, 128, None); nobit = mkbuild(2, 16, 0, 128, (0.5, 0.05), bit=False)
fakeloader = os.path.join(sd, 'fakeloader'); open(fakeloader, 'w').write('x')
check('parse_timing reads Vivado\'s table: setup, hold, failing endpoints', ST.parse_timing(os.path.join(sd, 'vivado_out_%s' % good, 'timing_summary.txt')) == {'setup': 0.358, 'hold': 0.048, 'fail': 0}
      and ST.parse_timing(os.path.join(sd, 'vivado_out_%s' % failed, 'timing_summary.txt'))['setup'] == -0.21)
sh7, buf7 = fresh()
o = do(sh7, buf7, 'store ' + sd)
check('store: sets and remembers the folder (config file written)', sd in o and json.load(open(os.environ['SCORE_SHELL_CONFIG']))['store'] == sd)
sh7b, buf7b = fresh(); check('a new shell finds the folder again from the config file', sh7b.cfg.get('store') == sd)
o = do(sh7, buf7, 'builds')
check('builds: lists the store\'s builds and the repo builds, with the bitfile column', good in o and failed in o and unknown in o and 'hk8s32u32n1i1024' in o and 'recommended' in o)
check('target: both boards, Tang marked with its measured S-Core build (ledger #1638)', 'kintex_xc7k480t' in do(sh7, buf7, 'target') and 'tang_nano_20k' in do(sh7, buf7, 'target') and '1 S-Core build measured' in do(sh7, buf7, 'target'))
o = do(sh7, buf7, 'fit 8 32 5 1 1024'); check('fit: 8 x 32 with 32-lane units is tight on the Kintex card and unknown on the Tang', 'tight' in o and 'unknown' in o and '256 slices' in o)
o = do(sh7, buf7, 'fit 8 4 2 1'); check('fit: a unit size that was not measured is said so, no number invented', 'not known' in o and 'not measured' in o)
o = do(sh7, buf7, 'use ' + good); check('use: sets blocks, slices, unit-lw (none without a unit) and imem', sh7.set['blocks'] == 2 and sh7.set['slices'] == 8 and sh7.set['unit-lw'] is None and sh7.set['imem'] == 128 and 'timing: setup +0.358' in o)
o = do(sh7, buf7, 'use hk8s32u32n1i1024'); check('use: a 32-lane build sets unit-lw 5 and imem 1024', sh7.set['unit-lw'] == 5 and sh7.set['imem'] == 1024 and sh7.set['blocks'] == 8)
o = do(sh7, buf7, 'use hk8s32u32n1'); check('use: a short name that fits one build is accepted (hk8s32u32n1 -> hk8s32u32n1i1024)', sh7.set['unit-lw'] == 5 and sh7.set['imem'] == 1024)
o = do(sh7, buf7, 'use hj4s'); check('use: a short name that fits more than one build is refused, with the alternatives', 'no build' in o and 'similar' in o)
o = do(sh7, buf7, 'use nothing'); check('use: an unknown name says so with no crash', 'no build' in o)
check('scargs passes --imem and --unit-lw to the planner', all(x in sh7.scargs('x.json', True) for x in ('--imem', '1024', '--unit-lw', '5')))
# load: fake loader and fake card
calls = []
card = {'S': 8, 'imem_words': 128, 'healthy': True}
def fake_runner(cmd, **kw):
    calls.append(list(cmd))
    if cmd[0] == fakeloader: return types.SimpleNamespace(returncode=0, stdout='Load SRAM: 100%\nDone\nir: 1 isc_done 1 isc_ena 0 init 1 done 1\n', stderr='')
    txt = "# board version {'version': 12, 'S': %d, 'imem_words': %d, 'dmem_words': 16}  block 0\n" % (card['S'], card['imem_words'])
    txt += 'read order 5 7 0 5 0 gave: B C A B A\nhealthy B C A B A | address stuck at 0: A A A A A\n' if card['healthy'] else 'read order 5 7 0 5 0 gave: A A A A A\n'
    return types.SimpleNamespace(returncode=0, stdout=txt, stderr='')
sh7.set['loader'] = fakeloader; sh7.runner = fake_runner
o = do(sh7, buf7, 'load ' + failed); check('load: a build whose timing failed is refused and the loader is not called', 'refused: timing failed' in o and not calls)
o = do(sh7, buf7, 'load ' + unknown); check('load: unknown timing needs the word confirm; not called without it', 'not known' in o and 'confirm' in o and not calls)
o = do(sh7, buf7, 'load ' + nobit); check('load: no bitstream in the store is said plainly', 'no bitstream found' in o and not calls)
o = do(sh7, buf7, 'load ' + good)
check('load: good build is loaded (SRAM only: exactly loader -c ft232 FILE), then the first-read test; the board matches', calls[0] == [fakeloader, '-c', 'ft232', os.path.join(sd, 'vivado_out_%s' % good, good + '.bit')] and 'first-read test healthy' in o and 'loaded %s' % good in o)
check('load: no flash or write option is ever in the loader command', all(not any('flash' in a.lower() or a in ('-f', '-w', '--write-flash') for a in c) for c in calls))
calls.clear(); card['S'] = 16; o = do(sh7, buf7, 'load ' + good); check('load: a board that reports the wrong slices per block is reported as a mismatch', 'has 16 slices per block' in o)
card['S'] = 8; card['healthy'] = False; o = do(sh7, buf7, 'load ' + good); check('load: an unhealthy first-read test is reported', 'not healthy' in o)
card['healthy'] = True; card['imem_words'] = 1024; o = do(sh7, buf7, 'load ' + good); check('load: wrong code-word count on the board is reported', 'has 1024 code words' in o)
calls.clear(); card['imem_words'] = 128; o = do(sh7, buf7, 'load %s confirm' % unknown); card['S'] = 4; o2 = do(sh7, buf7, 'load %s confirm' % unknown)
check('load: unknown timing with confirm is loaded', calls and calls[0][0] == fakeloader and 'loaded %s' % unknown in o)
def bad_loader(cmd, **kw): return types.SimpleNamespace(returncode=1, stdout='', stderr='mpsse_store: fails to first flush -1 usb bulk write failed\n')
sh7.runner = bad_loader; o = do(sh7, buf7, 'load ' + good); check('load: a USB write failure is reported with the advice to reconnect, not as a success', 'usb bulk write failed' in o and 'reconnect' in o and 'loaded' not in o)
check('find_loader prefers the nix loader over PATH, and a set loader over both', ST.find_loader({'loader': fakeloader}) == fakeloader and (ST.find_loader({}) in (ST.NIX_LOADER, None) or not os.path.isfile(ST.NIX_LOADER)))
def idcode(cmd, **kw): return types.SimpleNamespace(returncode=1, stdout='', stderr='JTAG init failed with: Unknown device with IDCODE: 0x23751093\n')
sh7.runner = idcode; o = do(sh7, buf7, 'load ' + good); check('load: an unknown-IDCODE failure names the loader used and says to use the nix one', 'does not know the chip' in o and fakeloader in o)
check('completion: use and load offer the build names', good in S.completions(sh7, 'use ') and 'confirm' in S.completions(sh7, 'load %s ' % good))

# ---------------- batch scripts (ledger #1541): batch FILE, -f / -c exit codes, the run summary (fake card)
bd = tempfile.mkdtemp(prefix='score_batch_test_')
def bfile(name, text): p = os.path.join(bd, name); open(p, 'w').write(text); return p
shb, bufb = fresh()
def fake_card(args):
    out = args[args.index('--out') + 1]; lw = args[args.index('--lw') + 1] if '--lw' in args else '?'
    json.dump([{'job': 0, 'kind': 'vsum', 'result': [10]}, {'job': 1, 'kind': 'vmax', 'result': [99]}], open(out, 'w'))
    clk = 6548 if lw == '5' else 87652
    return 0, 'all 1 blocks finished in 0.1 s\n  block 0: 1 jobs, 10 steps, %d clocks = 1.75 ms\n2 of 2 jobs correct\n' % clk
shb._call_scblocks = fake_card; shb.set['out'] = os.path.join(bd, 'r.json')
p1 = bfile('two_runs.score', '# design and run in one go\nadd vsum 1 2 3 4\nadd vmax 7 99 42 13 ; set blocks 1\nset lw 0\nrun\n\nset lw 5; run\n')
o = do(shb, bufb, 'batch ' + p1)
check('batch: runs the file (comments and blank lines skipped, ; separates commands), echoes each command, 2 runs', 'two_runs.score 2> add vsum' in o and 'two_runs.score 3> add vmax' in o and 'two_runs.score: 7 commands, 2 runs, 0 errors' in o)
check('batch: the summary lists each run with jobs correct, slowest block clocks and lw (the speedup is readable from it)', 'run 1: 2 of 2 jobs correct, slowest block 87652 clocks, lw 0' in o and 'run 2: 2 of 2 jobs correct, slowest block 6548 clocks, lw 5' in o)
check('batch: the jobs and settings of the batch stay in the shell afterwards', len(shb.jobs) == 2 and shb.set['lw'] == 5 and shb.set['blocks'] == 1)
p2 = bfile('bad.score', 'add vsum 1 2\nbogus\nadd vsum 3\n')
shb2, bufb2 = fresh(); o = do(shb2, bufb2, 'batch ' + p2)
check('batch: stops at the first error (line 2) and says so; the later command did not run', 'stopped at line 2' in o and len(shb2.jobs) == 1)
o = do(shb2, bufb2, 'batch %s continue' % p2); check('batch ... continue: goes on after the error', len(shb2.jobs) == 3 and '3 commands' in o and '1 errors' in o and 'stopped' not in o)
o = do(shb2, bufb2, 'batch /nonexistent/x.score'); check('batch: a file that cannot be read gives an error, no crash', 'cannot read' in o)
o = do(shb2, bufb2, 'batch'); check('batch with no file: usage', 'usage: batch FILE' in o)
shb3, bufb3 = fresh(); shb3._call_scblocks = lambda args: (0, 'all 1 blocks finished in 0.1 s\n  block 0: 1 jobs, 10 steps, 5 clocks = 0.0 ms\n1 of 2 jobs correct\n')
shb3.set['out'] = os.path.join(bd, 'r3.json'); json.dump([{'job': 0, 'kind': 'vsum', 'result': [10]}, {'job': 1, 'kind': 'vsum', 'result': [0]}], open(shb3.set['out'], 'w'))
o = do(shb3, bufb3, 'batch ' + bfile('wrong.score', 'add vsum 1 2 3 4; add vsum 5 6\nrun\n'))
check('a run that is not all correct is marked in the summary and the batch line is not green-clean (1 of 2 shown with the arrow)', 'run 1: 1 of 2 jobs correct' in o and '<-- not all correct' in o)
p3 = bfile('outer.score', 'batch %s\nadd vsum 9\n' % bfile('inner.score', 'add vsum 8\n'))
shb4, bufb4 = fresh(); o = do(shb4, bufb4, 'batch ' + p3); check('batch calls batch (nested): both run', len(shb4.jobs) == 2 and 'inner.score: 1 commands' in o and 'outer.score: 2 commands' in o)
p4 = bfile('loop.score', 'batch %s\n' % os.path.join(bd, 'loop.score')); shb5, bufb5 = fresh(); o = do(shb5, bufb5, 'batch ' + p4); check('batch that calls itself stops at depth 4 with an error', 'nested too deep' in o)
r = subprocess.run([sys.executable, os.path.join(HERE, 'score_shell_v49.py'), '--plain', '-q', '-f', p2], capture_output=True, text=True, cwd=HERE)
check('command line: -f with an error exits with code 1 and stops', r.returncode == 1 and 'stopped at line 2' in r.stdout)
r = subprocess.run([sys.executable, os.path.join(HERE, 'score_shell_v49.py'), '--plain', '-q', '-k', '-f', p2], capture_output=True, text=True, cwd=HERE)
check('command line: -f -k goes on after the error (exit code still 1)', r.returncode == 1 and 'stopped' not in r.stdout and '3 commands' in r.stdout)
r = subprocess.run([sys.executable, os.path.join(HERE, 'score_shell_v49.py'), '--plain', '-q', '-f', bfile('ok.score', 'add vsum 1 2\nlist\n')], capture_output=True, text=True, cwd=HERE)
check('command line: -f of a clean batch exits 0', r.returncode == 0 and '0 errors' in r.stdout)
r = subprocess.run([sys.executable, os.path.join(HERE, 'score_shell_v49.py'), '--plain'], input='add vsum 1 1\nshow\n', capture_output=True, text=True, cwd=HERE)
check('commands piped in still work and end with the batch summary line', '[2]' in r.stdout and 'input: 2 commands' in r.stdout)
check('completion: batch offers files, then continue', any(f.endswith('.json') for f in S.completions(sh7, 'batch ladder_1')) and 'continue' in S.completions(sh7, 'batch x '))
# help file
text = S.help_markdown()
check('SHELL_v49.md is exactly what the shell generates (no drift)', open(os.path.join(HERE, 'SHELL_v49.md')).read() == text)
check('every command has a usage line and help text, and is in a group', all(u and t for _, u, t in S.COMMANDS.values()) and sorted(sum((n for _, n in S.GROUPS), [])) == sorted(S.COMMANDS))
check('SHELL_v49.md mentions every command and every setting', all(('`%s' % c) in text for c in S.COMMANDS) and all(('`%s`' % k) in text for k in S.SETTINGS))
# ---- what is on the card (ledger #1552): use is host-only, load puts it on the card, run refuses a mismatch
card.update(S=8, imem_words=128, healthy=True); shc, bufc = fresh(); do(shc, bufc, 'store ' + sd); calls.clear(); shc.set['loader'] = fakeloader; shc.runner = fake_runner
o = do(shc, bufc, 'card'); check('card: before any load it says it does not know what is on the card', 'nothing was loaded in this session' in o and shc.card_build is None)
o = do(shc, bufc, 'use ' + good); check('use before any load: says these are host settings only and that nothing was loaded', 'host settings only' in o and 'does not know what is on the card' in o and 'load ' + good in o and shc.card_build is None)
o = do(shc, bufc, 'load ' + good); check('load: the shell now says the build is on the card and remembers it', 'now on the card: ' + good in o and shc.card_build == good)
o = do(shc, bufc, 'use ' + good); check('use of the build that is on the card: says so', 'this build is on the card' in o)
o = do(shc, bufc, 'use ' + unknown); check('use of another build after a load: says the card still holds the first one and how to load', 'the card still holds ' + good in o and 'load ' + unknown in o and shc.card_build == good)
o = do(shc, bufc, 'card'); check('card: shows the loaded and the chosen build and that they differ (run will refuse)', good in o and unknown in o and 'they differ' in o)
do(shc, bufc, 'add vsum 1 2 3'); n0 = len(calls); o = do(shc, bufc, 'run')
check('run with a different build chosen than the one on the card is refused before anything reaches the card, naming both and the two ways out', 'the card holds ' + good in o and 'settings are for ' + unknown in o and len(calls) == n0)
do(shc, bufc, 'use ' + good); shc.check_card(); check('run is allowed again once the chosen build is the one on the card (check passes)', True)
card['healthy'] = False; sh9, buf9 = fresh(); do(sh9, buf9, 'store ' + sd); sh9.set['loader'] = fakeloader; sh9.runner = fake_runner
o = do(sh9, buf9, 'load ' + good); check('load whose first-read test fails: the shell no longer claims to know what is on the card', sh9.card_build is None and 'no longer says what is on it' in o)
card['healthy'] = True
sh9.card_build = None; do(sh9, buf9, 'use ' + good); sh9.card_build = None; sh9.build = None
check('a build loaded by hand (nothing loaded in this session) never blocks run: check_card passes', (do(sh9, buf9, 'use ' + unknown) is not None) and sh9.check_card() is None)
# ---- the label in the card (ledger #1556): a fake card_label_v1.py behind the runner
import time as _t, re as _re
cl = dict(blocks=2, S=8, imem=128, shared=256, label=None, link=True, writes=0)
def fake3(cmd, **kw):
    if cmd[0] == fakeloader: cl['label'] = None; return fake_runner(cmd, **kw)         # a load wipes far RAM, as expected of block RAM (to be measured)
    if len(cmd) > 1 and os.path.basename(cmd[1]) == 'card_label_v1.py':
        if not cl['link']: return types.SimpleNamespace(returncode=1, stdout='', stderr='jtagport.LinkError: openocd not found')
        o = 'BOARD version=12 S=%d imem=%d shared=%d\nPROBE blocks=%d\n' % (cl['S'], cl['imem'], cl['shared'], cl['blocks'])
        if cmd[2] == 'write':
            n, nb, s, lanes, units, imem, sh = cmd[3], int(cmd[4]), int(cmd[5]), int(cmd[6]), int(cmd[7]), int(cmd[8]), int(cmd[9]) or cl['shared']
            cl['label'] = dict(name=n, blocks=nb, slices=s, lanes=lanes, units=units, imem=imem, shared=sh, time=int(_t.time())); cl['writes'] += 1
            lab = cl['label']; o += 'LABEL written ok name=%(name)s blocks=%(blocks)d slices=%(slices)d lanes=%(lanes)d units=%(units)d imem=%(imem)d shared=%(shared)d time=%(time)d\n' % lab
        elif cl['label']:
            lab = cl['label']; o += 'LABEL ok name=%(name)s blocks=%(blocks)d slices=%(slices)d lanes=%(lanes)d units=%(units)d imem=%(imem)d shared=%(shared)d time=%(time)d\n' % lab
        else: o += 'LABEL none: empty\n'
        return types.SimpleNamespace(returncode=0, stdout=o, stderr='')
    return fake_runner(cmd, **kw)
def newsh():
    s, b = fresh(); do(s, b, 'store ' + sd); s.set['loader'] = fakeloader; s.runner = fake3; return s, b
card.update(S=8, imem_words=128, healthy=True); cl.update(blocks=2, S=8, imem=128, label=None, link=True, writes=0)
sa, ba = newsh(); o = do(sa, ba, 'load ' + good)
check('load writes the label and says so, counting the card\'s blocks', 'label written on the card' in o and 'the card has 2 blocks' in o and cl['label']['name'] == good and cl['label']['blocks'] == 2 and sa.card_build == good and sa.label_written)
check('the label carries the build\'s own numbers (blocks, slices, lanes, units, code words)', (cl['label']['slices'], cl['label']['imem'], cl['label']['lanes']) == (8, 128, 0))
sb, bb = newsh(); o = do(sb, bb, 'card')
check('a NEW shell (a restart) reads the label with `card`: reports blocks, slices, code words and the name, and knows what is on the card', 'the card reports: version 12, 2 blocks, 8 slices per block, 128 code words' in o and 'label on the card: ' + good in o and sb.card_build == good and sb.card_src == 'label')
sc_, bc_ = newsh(); do(sc_, bc_, 'use ' + unknown); n0 = len(calls); o = do(sc_, bc_, 'add vsum 1 2 3'); o = do(sc_, bc_, 'run')
check('after a restart `run` learns the label by itself and refuses a different chosen build, naming both', 'the card holds ' + good in o and 'settings are for ' + unknown in o)
cl.update(blocks=2, S=8, imem=128, label=dict(name=good, blocks=2, slices=8, lanes=0, units=0, imem=128, shared=256, time=int(_t.time())))
sd_, bd_ = newsh(); o0 = do(sd_, bd_, 'use ' + good); do(sd_, bd_, 'card'); o = do(sd_, bd_, 'use ' + good)
check('after a restart: `use` before reading the card says the shell does not know; after `card` it says the label is on the card', 'does not know what is on the card' in o0 and 'this build is on the card (its label is on the card)' in o)
o = do(sa, ba, 'card'); check('`card` in the shell that did the load: label ok, nothing differs', 'label on the card: ' + good in o and 'they differ' not in o)
cl['label'] = None; o = do(sa, ba, 'card')
check('after a reload by hand (the label is gone) `card` says there is no label and drops what the shell remembered', 'no label on the card' in o and 'probably reloaded by hand' in o and sa.card_build is None)
cl.update(blocks=4); sa2, ba2 = newsh(); o = do(sa2, ba2, 'load ' + good)
check('load of a build whose block count differs from the card\'s probe: an error naming both counts, and the shell does not claim the build', 'the card reports 4 blocks but the build ' + good + ' has 2' in o and sa2.card_build is None)
cl.update(blocks=2, label=None); se, be = newsh(); n0 = cl['writes']; do(se, be, 'use ' + good); o = do(se, be, 'card stamp ' + good)
check('card stamp: the board matches the build, so the label is written and the build is chosen and known', cl['writes'] == n0 + 1 and 'stamped; the board matches the build' in o and se.card_build == good and cl['label']['name'] == good)
cl.update(blocks=4, label=None); sf, bf = newsh(); n0 = cl['writes']; o = do(sf, bf, 'card stamp ' + good)
check('card stamp on a card that does not match the build: refused, says what differs, writes nothing', 'the card has 4 blocks' in o and 'nothing was written' in o and cl['writes'] == n0 and sf.card_build is None)
cl.update(blocks=2, label=None); sg, bg = newsh(); o = do(sg, bg, 'card stamp nothing'); check('card stamp with an unknown build name says so', 'no build' in o)
cl.update(blocks=2, label=None, link=True); sh_, bh_ = newsh(); do(sh_, bh_, 'load ' + good); sh_.set['blocks'] = 3
try: sh_.check_card(); refused = False
except S.ShellError as e: refused = 'ask for 3 blocks but the card has 2' in str(e)
check('run is refused when the settings ask for more blocks than the card has', refused)
sh_.set['blocks'] = 1; sh_.check_card(); check('run is allowed with FEWER blocks than the card has (a valid use)', True)
cl.update(link=False); si, bi = newsh(); o = do(si, bi, 'card')
check('no card link: `card` says it could not read the card and falls back to what the shell remembers, no crash', 'could not read the card' in o and 'nothing was loaded in this session' in o)
si.check_card(); check('no card link: run is not blocked by the label read failing (check_card passes)', True)
cl.update(link=True, label=None); sj, bj = newsh(); sj.card_build = None; sj._learned = False; sj.check_card()
check('no label and nothing loaded: run is not blocked (the shell cannot know; a build loaded by hand is allowed)', sj.card_build is None)
cl.update(blocks=2, S=8, imem=128, label=dict(name=good, blocks=2, slices=16, lanes=0, units=0, imem=128, shared=256, time=int(_t.time()))); sk, bk = newsh(); o = do(sk, bk, 'card')
check('a label that disagrees with the board (16 slices against 8) is not trusted and does not make the shell claim a build', 'not trusted' in o and sk.card_build is None)
cl.update(label=None)
# the real program, from the command line, no terminal
r = subprocess.run([sys.executable, os.path.join(HERE, 'score_shell_v49.py'), '-q', '-c', 'add vsum 5 6 7; show'], capture_output=True, text=True, cwd=HERE)
check('command line: -c "add vsum 5 6 7; show" -q prints [18] with no colour codes when not a terminal', r.returncode == 0 and '[18]' in r.stdout and '\033[' not in r.stdout)
r = subprocess.run([sys.executable, os.path.join(HERE, 'score_shell_v49.py')], input='add vsum 1 1\nshow\n', capture_output=True, text=True, cwd=HERE)
check('commands piped in on standard input work', '[2]' in r.stdout)

# ---- the link check (ledger #1564) ----
import link_check_v2 as LC
class FakeWatch:
    def __init__(self, *seq): self.seq = list(seq); self.n = 0
    def check(self): r = self.seq[min(self.n, len(self.seq) - 1)]; self.n += 1; return r
def lk_shell(*seq, ping_rc=0, ping_text='USB ok: x\nPING ok: the board answered: version 12, 32 slices per block, 1024 code words, shared RAM 256 words\n'):
    s, b = fresh(); s.set['linkcheck'] = True; s.watch = FakeWatch(*seq); sent = []; pings = []
    def rn(cmd, **kw):
        if os.path.basename(cmd[1]) == 'link_check_v2.py': pings.append(cmd[2]); return types.SimpleNamespace(returncode=ping_rc, stdout=ping_text, stderr='')
        return fake_runner(cmd, **kw)
    s.runner = rn
    def sc(args): sent.append(args); out = args[args.index('--out') + 1]; json.dump([{'job': 0, 'kind': 'vsum', 'result': [10]}], open(out, 'w')); return 0, '1 of 1 jobs correct\n'
    s._call_scblocks = sc; s.set['out'] = os.path.join(d, 'lk.json'); do(s, b, 'add vsum 1 2 3 4')
    return s, b, sent, pings
DROP = 'the JTAG adapter dropped off USB and came back since the last check (device 55 -> 56): look for a loose header board or lead; anything that ran in between may have been cut off'
MISS = 'the JTAG adapter is not on the USB bus (no USB device 0403:6014 on the bus): check the USB lead and the header board, then plug it in again'
s, b, sent, pings = lk_shell(('missing', MISS)); o = do(s, b, 'run')
check('adapter missing: run is refused with the plain sentence and NOTHING is sent (no scblocks call, no ping)', 'not on the USB bus' in o and not sent and not pings)
s, b, sent, pings = lk_shell(('first', 'x')); o = do(s, b, 'run')
check('adapter fine and the board answers: run goes through, after one ping, and says the link was checked', len(sent) == 1 and pings == ['ping'] and 'link checked' in o)
s, b, sent, pings = lk_shell(('dropped', DROP)); o = do(s, b, 'run')
check('adapter dropped since the last check: a warning, then the ping decides (here it answers, so the run goes)', 'dropped off USB' in o and len(sent) == 1)
s, b, sent, pings = lk_shell(('first', 'x'), ping_rc=1, ping_text="USB first: x\nPING FAILED: LinkError: unexpected drscan answer: ['drscan:', 'jtag', 'execute', 'failed']\n"); o = do(s, b, 'run')
check('the board does not answer the ping: run stops BEFORE sending, says nothing was sent, quotes the failure and what to check (header board, restart)', 'nothing was sent' in o and 'unexpected drscan' in o and 'header board' in o and not sent)
s, b, sent, pings = lk_shell(('first', 'x')); s.set['linkcheck'] = False; o = do(s, b, 'run')
check('set linkcheck off: no ping, the run goes straight through', not pings and len(sent) == 1 and s.watch.n == 0)
o = do(s, b, 'set linkcheck maybe'); check('set linkcheck takes only on or off', 'on or off' in o); o = do(s, b, 'set linkcheck on'); check('set linkcheck on is accepted', 'linkcheck' in o and 'True' in o)
s, b, sent, pings = lk_shell(('first', 'x'), ('dropped', DROP))
def boom(args): raise IOError("LinkError: unexpected drscan answer: ['drscan:', 'jtag', 'execute', 'failed']")
s._call_scblocks = boom; o = do(s, b, 'run')
check('a link error in the middle of a run: the error, then "what to check" in plain words, then the adapter-dropped note when the adapter changed', 'what to check' in o and 'header board' in o and 'dropped off USB' in o)
s, b, sent, pings = lk_shell(('missing', MISS)); o = do(s, b, 'card'); check('card with no adapter on USB: stops with the sentence before trying openocd', 'not on the USB bus' in o)
s, b, sent, pings = lk_shell(('missing', MISS)); do(s, b, 'store ' + sd); o = do(s, b, 'load ' + good); check('load with no adapter on USB: stops with the sentence before the loader runs', 'not on the USB bus' in o)
# link_check_v2 on its own: a fake sysfs
import tempfile as _tf
sysd = _tf.mkdtemp()
def mkdev(n, vid, pid, bus, dev):
    p = os.path.join(sysd, n); os.makedirs(p)
    for f, v in (('idVendor', vid), ('idProduct', pid), ('busnum', str(bus)), ('devnum', str(dev))): open(os.path.join(p, f), 'w').write(v + '\n')
mkdev('2-8', '0403', '6014', 2, 55); mkdev('1-1', '1d6b', '0002', 1, 1)
w = LC.Watch(sysd); st1, _m = w.check(); st2, _m2 = w.check()
check('link_check: finds the FT232H in a fake /sys, first check "first", second "ok"', (st1, st2) == ('first', 'ok'))
open(os.path.join(sysd, '2-8', 'devnum'), 'w').write('56\n'); st3, m3 = w.check()
check('link_check: a changed device number is reported as dropped, with both numbers', st3 == 'dropped' and '55 -> 56' in m3)
import shutil as _sh; _sh.rmtree(os.path.join(sysd, '2-8')); st4, m4 = w.check(); st5, _m5 = w.check()
check('link_check: adapter gone is "missing" (and stays missing)', st4 == 'missing' and st5 == 'missing' and 'USB lead' in m4)
check('link_check: diagnose knows the loader error, the drscan error, openocd missing, a stopped helper, a wrong marker, and returns None for other text', all(LC.diagnose(x) for x in ('mpsse_store: fails to first flush -1 usb bulk write failed', "unexpected drscan answer: ['drscan:', 'jtag', 'execute', 'failed']", 'openocd not found: run', 'OpenOCD closed the connection', 'the JTAG link answered with a wrong marker')) and LC.diagnose('no jobs yet') is None and LC.diagnose(None) is None)
check('link_check main: no arguments prints the help and exits 2', LC.main([]) == 2)

# ---- v8: the card read failure says why, and where the shell learned what is on the card (ledger #1566) ----
s, b, sent, pings = lk_shell(('first', 'x'))
def rn_bad(cmd, **kw):
    if os.path.basename(cmd[1]) == 'card_label_v1.py': return types.SimpleNamespace(returncode=1, stdout='', stderr="LinkError: unexpected drscan answer: ['drscan:', 'jtag', 'execute', 'failed']\n")
    return fake_runner(cmd, **kw)
s.runner = rn_bad; o = do(s, b, 'card')
check('card that cannot read: gives the helper\'s own error and what to check (header board), not the nix-shell advice', 'could not read the card' in o and 'unexpected drscan' in o and 'header board' in o and 'nix shell nixpkgs#openocd' not in o)
s.card_build = good if 'good' in dir() else 'x'; s.card_src = 'label'; o = do(s, b, 'card')
check('what the shell remembers says "by the label read earlier" when it learned it from the label', 'on the card by the label read earlier' in o)
s.card_src = 'loaded'; o = do(s, b, 'card'); check('and "loaded in this session" when it loaded the build itself', 'loaded in this session' in o)
s._learned = False; s.card_build = None; do(s, b, 'card'); check('a failed read does not count as learned: the next try reads again', s._learned is False)

# ---- v9: one named openocd, better advice (ledger #1568) ----
import openocd_path_v1 as OP, stat
od = tempfile.mkdtemp() if 'tempfile' in dir() else __import__('tempfile').mkdtemp()
fo = os.path.join(od, 'openocd'); open(fo, 'w').write('#!/bin/sh\necho "Open On-Chip Debugger 0.12.0 (fake)" >&2\n'); os.chmod(fo, 0o755)
p0 = os.environ['PATH']
pth, why = OP.find_openocd(user=fo, env={}); check('find_openocd: the user\'s path comes first', pth == fo and why == 'your setting')
pth, why = OP.find_openocd(user=None, env={'SCORE_OPENOCD': fo}); check('find_openocd: SCORE_OPENOCD is the next choice', pth == fo and 'SCORE_OPENOCD' in why)
pth, why = OP.find_openocd(user=os.path.join(od, 'nope'), env={}); check('find_openocd: a user path that is not a file is skipped (falls to the nix path or PATH, never crashes)', pth != os.path.join(od, 'nope'))
check('version: asks the program and returns its first line', OP.version(fo).startswith('Open On-Chip Debugger 0.12.0'))
os.environ['PATH'] = '/usr/bin:/bin'; ch = OP.apply(fo); first = os.environ['PATH'].split(os.pathsep)[0]; ch2 = OP.apply(fo)
check('apply: the openocd folder goes FIRST on PATH, once (a second call changes nothing)', ch and first == od and not ch2 and os.environ['PATH'].split(os.pathsep).count(od) == 1)
import shutil as _s2; check('after apply, shutil.which finds THAT openocd (what jtagport uses)', _s2.which('openocd') == fo)
os.environ['PATH'] = p0
s, b = fresh(); o = do(s, b, 'set openocd ' + os.path.join(od, 'nope')); check('set openocd with a path that is not a program: refused, nothing saved', 'no executable openocd' in o and not json.load(open(os.environ['SCORE_SHELL_CONFIG'])).get('openocd'))
o = do(s, b, 'set openocd ' + fo); check('set openocd PATH: accepted, says it saved it and which openocd and version', 'saved in the config' in o and fo in o and '0.12.0' in o)
check('the path is saved in the config file for next time', json.load(open(os.environ['SCORE_SHELL_CONFIG']))['openocd'] == fo)
os.environ['PATH'] = '/usr/bin:/bin'; s2, b2 = fresh(); check('a new shell reads the saved path and puts it first on PATH again', s2.set['openocd'] == fo and os.environ['PATH'].split(os.pathsep)[0] == od)
o = do(s2, b2, 'set openocd none'); check('set openocd none removes the saved path', not json.load(open(os.environ['SCORE_SHELL_CONFIG'])).get('openocd'))
os.environ['PATH'] = p0
import link_check_v2 as L2
check('advice: the all-ones read names the header board AND the not-loaded case', all(w in L2.diagnose('the JTAG link answered with a wrong marker (0xf)') for w in ('header board', 'load')))
check('advice: "unable to claim usb device" wins over the loader hint that mentions "usb bulk write failed"', 'something else holds it' in L2.diagnose('If it says "usb bulk write failed", reconnect the adapter. unable to open ftdi device: -5 (unable to claim usb device)'))
check('advice: "no device found" says no FPGA on the chain, powered, header seated', all(w in L2.diagnose('Error: no device found') for w in ('powered', 'header board')))
s3, b3, sent, pings = lk_shell(('first', 'x'), ping_rc=1, ping_text="PING FAILED: LinkError: the JTAG link answered with a wrong marker (0xf): is the Kintex S-Core bitstream loaded?\n"); o = do(s3, b3, 'run')
check('run with the header off (all-ones read): refused, nothing sent, advice names the header board first', 'nothing was sent' in o and 'header board' in o and not sent)
def rn_bad2(cmd, **kw):
    if os.path.basename(cmd[1]) == 'card_label_v1.py': return types.SimpleNamespace(returncode=1, stdout='', stderr="LinkError: the JTAG link answered with a wrong marker (0xf)\\n")
    return fake_runner(cmd, **kw)
s4, b4, sent4, pings4 = lk_shell(('first', 'x')); s4.runner = rn_bad2; s4.card_build = 'hk-old'; s4.card_src = 'label'; o = do(s4, b4, 'card')
check('a failed card read shows the remembered build as last known and NOT confirmed now, with the header-board advice', 'NOT confirmed now' in o and 'hk-old' in o and 'header board' in o)

# ---- v10: a clear BATCH START and BATCH END banner (ledger #1578) ----
import io as _io, contextlib as _cx
pb = os.path.join(tempfile.mkdtemp(), 'bn.score'); open(pb, 'w').write('# a comment\nnew\nadd vsum 1 2 3; add vsum 4 5 6\nlist\n')
s5, b5 = fresh(); o = do(s5, b5, 'batch ' + pb)
check('batch: the first line printed is a BATCH START banner naming the file and the number of commands (comments and blanks not counted, `;` splits)', o.split('\n')[0].strip().startswith('=') and 'BATCH START: bn.score (4 commands)' in o.split('\n')[0])
check('batch: the last line printed is a BATCH END banner, and says all good when nothing failed', 'BATCH END: bn.score, all good' in o.strip().split('\n')[-1])
pb2 = os.path.join(os.path.dirname(pb), 'bad.score'); open(pb2, 'w').write('new\nadd nosuchkind 1 2\nlist\n')
o = do(s5, b5, 'batch ' + pb2)
check('batch: after an error the END banner says NOT ALL GOOD, the error count and where it stopped', 'BATCH END: bad.score, NOT ALL GOOD (1 errors, stopped at line 2)' in o.strip().split('\n')[-1])
check('batch: the old summary line is still there (the run count line before the END banner)', 'bad.score: 2 commands, 0 runs, 1 errors' in o)

# ---- v11: the multiply library and the unit count (ledger #1582) ----
import jobio, jobio_ext_v2 as JXT
s6, b6 = fresh()
check('the shell installs the multiply library at start (jobio.build_link is the extended one) and the unit count is 0', JXT.installed() and JXT.state['units'] == 0)
o = do(s6, b6, 'register vmul32l programs/vmul32l.s expect=programs.examples_v4:vmul32_ref out=same')
check('a program that calls lib_mul32 registers: assembles, fits, runs on the interpreter and agrees with the Python answer', 'registered' in o and 'agrees with its Python answer' in o)
o = do(s6, b6, 'add vmul32l seq 1000 5 1 arg=4294967295\nshow')
check('and the shell shows the expected answers for it (low 32 bits of the product)', '[4294966296, 4294966295, 4294966294, 4294966293, 4294966292]' in o.replace('\n', ' ') or '4294966296' in o)
import score_store_v6 as _ST
_g = _ST.get_build
try:
    b0 = _g(s6.cfg.get('store'), 'hk8s32u32n1i1024')
except Exception as e:
    b0 = None
if b0 is not None:
    _ST.get_build = lambda store, name: dict(b0, mul_units=2)
    s6.cfg['store'] = s6.cfg.get('store'); do(s6, b6, 'use hk8s32u32n1i1024')
    check('use of a build whose manifest says mul_units 2 puts 2 in the unit count (the header word 7 of every job)', JXT.state['units'] == 2)
    _ST.get_build = lambda store, name: dict(b0)
    do(s6, b6, 'use hk8s32u32n1i1024')
    check('use of a build with no mul_units field sets the count back to 0 (the software multiply)', JXT.state['units'] == 0)
    _ST.get_build = _g
else:
    print('(the build store has no hk8s32u32n1i1024 here: the mul_units checks were not run)')
    check('the build-store checks could run', False)
# ---- the trap command (ledger #1619): a fake card_trap_v1.py behind the runner
tr = dict(out='TRAP block=0 tid=0 cause=6 why=misaligned_halfword_load_or_store_(sc_sys_v29) addr=0x00001234\nTRAPS found=1 scanned=1x16\n', rc=0, args=None)
def fake_trap(cmd, **kw):
    if len(cmd) > 1 and os.path.basename(cmd[1]) == 'card_trap_v1.py': tr['args'] = cmd[2:]; return types.SimpleNamespace(returncode=tr['rc'], stdout=tr['out'], stderr='')
    return types.SimpleNamespace(returncode=0, stdout='', stderr='')
sht, buft = fresh(); sht.set['linkcheck'] = False; sht.runner = fake_trap
o = do(sht, buft, 'trap')
check('trap: shows the job, the cause number, its meaning and the address', 'block 0 job 0: cause 6, misaligned halfword load or store (sc_sys_v29), address 0x00001234' in o and '1 job trapped' in o)
check('trap: with no arguments asks for the blocks of the settings and 16 job numbers', tr['args'] == [str(sht.set['blocks']), '16'])
do(sht, buft, 'trap 8 40'); check('trap 8 40 passes both numbers on', tr['args'] == ['8', '40'])
tr['out'] = 'TRAPS found=0 scanned=1x16\n'; o = do(sht, buft, 'trap'); check('trap: nothing recorded is said plainly', 'no trap recorded' in o)
tr['rc'] = 1; tr['out'] = 'jtagport.LinkError: openocd not found\n'; o = do(sht, buft, 'trap'); check('trap: a failed read is an error that says why, not "no trap"', 'could not read the trap causes' in o and 'openocd not found' in o and 'no trap recorded' not in o)
# ---- the usage command (ledger #1686): a fake card_usage_v2.py behind the runner
us = dict(rc=0, out='USAGE block=0 slices=24 cycles=9000 allocated=0 running=0 waiting=0 busy=' + ','.join(['4889'] * 16 + ['0'] * 8) + '\nUSAGE block=1 slices=24 cycles=9000 allocated=0 running=0 waiting=0 busy=' + ','.join(['0'] * 24) + '\nUSAGES blocks=2\n', args=None)
def fake_usage(cmd, **kw):
    if len(cmd) > 1 and os.path.basename(cmd[1]) == 'card_usage_v2.py': us['args'] = cmd[2:]; return types.SimpleNamespace(returncode=us['rc'], stdout=us['out'], stderr='')
shu, bufu = fresh(); shu.set['linkcheck'] = False; shu.runner = fake_usage
o = do(shu, bufu, 'usage 2')
check('usage: a group of 16 busy slices and 8 never busy is shown as two ranges', 'slices 0-15: busy 4,889 clocks' in o and 'slices 16-23: never busy' in o and '16 busy at some time' in o and '8 never' in o)
check('usage: a block that held nothing says so', 'block 1' in o and 'slices 0-23: never busy' in o)
check('usage: passes the number of blocks on, and defaults to the blocks of the settings', us['args'] == ['2'] and (do(shu, bufu, 'usage'), us['args'] == [str(shu.set['blocks'])])[1])
us['rc'] = 1; us['out'] = 'jtagport.LinkError: openocd not found\n'; o = do(shu, bufu, 'usage'); check('usage: a failed read is an error that says why', 'could not read the slice usage' in o and 'openocd not found' in o and 'busy' not in o.replace('busy =', ''))
us['rc'] = 0; us['out'] = 'USAGE block=0 slices=24 cycles=9000 allocated=0 running=0 waiting=0 busy=' + ','.join(['5'] * 24) + '\nLAUNCHERR block=0 launch_err=0\nUSAGES blocks=1\n'; o = do(shu, bufu, 'usage 1'); check('usage v40: launch_err 0 prints no warning', 'launch_err' not in o)
us['out'] = 'USAGE block=0 slices=24 cycles=9000 allocated=0 running=0 waiting=0 busy=' + ','.join(['5'] * 24) + '\nLAUNCHERR block=0 launch_err=3\nUSAGES blocks=1\n'; o = do(shu, bufu, 'usage 1'); check('usage v40: launch_err 3 is warned about, with the block and the count, and the usual lines still come', 'block 0' in o and '3 launch' in o and 'not to be trusted' in o and 'slices 0-23: busy 5 clocks' in o)
check('usage is in the help list', 'usage' in do(shu, bufu, 'help') and 'usage [BLOCKS]' in do(shu, bufu, 'help usage'))
# ---- register ... traps (ledger #1620): a program meant to trap is accepted without the interpreter's trial run; without the word it is still refused
import jobio_ext_v2 as _JXT
shr, bufr = fresh(); _JXT.install(3, narrow=True)       # a new Shell resets the extension: install after it
o = do(shr, bufr, 'register vdevnar programs/vdevnar.s expect=iss out=same'); check('a program that traps on the interpreter is refused without the word traps', 'narrow load in the device window' in o and 'registered' not in o)
o = do(shr, bufr, 'register vdevnar programs/vdevnar.s expect=iss out=same traps'); check('with the word traps it registers and says it is meant to trap', 'registered' in o and 'MEANT TO TRAP' in o)
o = do(shr, bufr, 'add vdevnar seq 1 4 1 arg=0'); check('a job of it can be added; its expected answer is zeros', 'error' not in o and '[0, 0, 0, 0]' in o)
tk = shr.tasks(); check('the job compiles into a task for the planner', len(tk) == 1)
# ---- several cards on one machine (ledger #1626): fake /sys, a config file of its own
import tempfile as _tf, shutil as _sh, score_targets_v1 as _TG, score_store_v6 as _ST2
_tmp = _tf.mkdtemp(); _cfgfile = os.path.join(_tmp, 'cfg.json'); os.environ['SCORE_SHELL_CONFIG'] = _cfgfile
_sysfs = os.path.join(_tmp, 'usb'); _ser = os.path.join(_tmp, 'ser'); os.makedirs(_sysfs); os.makedirs(_ser)
def _dev(name, vid, pid, serial, bus=1, num=2):
    d = os.path.join(_sysfs, name); os.makedirs(d)
    for k, v in dict(idVendor=vid, idProduct=pid, bDeviceClass='00', busnum=str(bus), devnum=str(num), serial=serial, product='Single RS232-HS', manufacturer='FTDI').items(): open(os.path.join(d, k), 'w').write(v + '\n')
_dev('1-2', '0403', '6014', 'FT9ABCDE', num=7); _dev('1-3.2', '0403', '6014', 'FT9ZZZZZ', num=9)
_o_scan, _o_usb, _o_find = _TG.scan, _TG.scan_usb, _TG.find_adapter
_TG.scan = lambda **kw: _o_scan(sysfs=_sysfs, serial_dir=_ser, **kw)
_TG.scan_usb = lambda sysfs=None, known=None, all_devices=False: _o_usb(_sysfs, known, all_devices)
_TG.find_adapter = lambda t, sysfs=None: _o_find(t, _sysfs)
for _k in ('SCORE_OPENOCD_CFG', 'SCORE_OPENOCD_TCL'): os.environ.pop(_k, None)
sh0, b0_ = fresh()
check('no targets: the prompt is the plain one, no OpenOCD choice is set (as v14)', sh0.prompt_text() == 'score> ' and 'SCORE_OPENOCD_CFG' not in os.environ)
o = do(sh0, b0_, 'card scan'); check('card scan lists both cables with serial number and position, and a ready card add line for each', 'FT9ABCDE' in o and 'FT9ZZZZZ' in o and 'card add NAME kintex_xc7k480t serial=FT9ABCDE' in o and 'card add NAME kintex_xc7k480t serial=FT9ZZZZZ' in o)
o = do(sh0, b0_, 'card add k7a kintex_xc7k480t'); check('card add with no link and two adapters asks which one', 'error' in o and '2 unregistered adapters' in o)
o = do(sh0, b0_, 'card add k7a kintex_xc7k480t serial=FT9ABCDE'); check('card add registers the first target and makes it current', 'target' in o and 'k7a' in o and 'now the current target' in o and sh0.prompt_text() == 'score[k7a]> ')
check('its OpenOCD choice is set: own TCL port, a config with the adapter serial', os.environ.get('SCORE_OPENOCD_TCL') == '6666' and 'adapter serial FT9ABCDE' in open(os.environ['SCORE_OPENOCD_CFG']).read())
o = do(sh0, b0_, 'card add k7b kintex_xc7k480t serial=FT9ZZZZZ'); check('the second target gets the next TCL port and does not take over', '6667' in o and sh0.prompt_text() == 'score[k7a]> ')
import json as _js; _saved = _js.load(open(_cfgfile)); check('the targets are saved in the config file', sorted(_saved['targets']) == ['k7a', 'k7b'] and _saved['current_target'] == 'k7a')
sh0.card_build = 'hs8s32u32n1i1024'; sh0.set['blocks'] = 8
o = do(sh0, b0_, 'card k7b'); check('card ID switches: prompt, TCL port and adapter follow', sh0.prompt_text() == 'score[k7b]> ' and os.environ['SCORE_OPENOCD_TCL'] == '6667' and 'adapter serial FT9ZZZZZ' in open(os.environ['SCORE_OPENOCD_CFG']).read())
check('the other target starts with no card state of its own', sh0.card_build is None and sh0.build is None)
sh0.card_build = 'hr8s32u32n1i1024'; sh0.set['blocks'] = 4
do(sh0, b0_, 'card k7a'); check('switching back restores the first target\'s card state and settings', sh0.card_build == 'hs8s32u32n1i1024' and sh0.set['blocks'] == 8)
o = do(sh0, b0_, 'card k7b'); check('...and the second one still has its own', sh0.card_build == 'hr8s32u32n1i1024' and sh0.set['blocks'] == 4)
o = do(sh0, b0_, 'card'); check('card lists the targets: current marked, both found on USB, what is on each', '* ' in o and 'k7a' in o and 'k7b' in o and o.count('found') >= 2 and 'on it: hs8s32u32n1i1024' in o and 'on it: hr8s32u32n1i1024' in o)
_sh.rmtree(os.path.join(_sysfs, '1-3.2')); o = do(sh0, b0_, 'card'); check('an unplugged adapter is shown as MISSING', 'MISSING' in o)
o = do(sh0, b0_, 'card nope'); check('card with an unknown id is an error', 'error' in o and 'no target' in o)
o = do(sh0, b0_, 'card add scan kintex_xc7k480t serial=X'); check('a command word cannot be a target id', 'error' in o and 'card command' in o)
o = do(sh0, b0_, 'card add tang1 tang_nano_20k port=/dev/ttyUSB_no_such_9'); check('a serial-port target is accepted', 'tang1' in o and 'error' not in o)
do(sh0, b0_, 'card tang1'); check('its link is the serial device, not jtag', sh0.set['port'] == '/dev/ttyUSB_no_such_9')
check('the card tools are told the serial device (SCORE_LINK_PORT)', os.environ.get('SCORE_LINK_PORT') == '/dev/ttyUSB_no_such_9')
sh0.set['linkcheck'] = True
try: sh0.link_preflight(); _pf = 'no error'
except S.ShellError as e: _pf = str(e)
check('a serial target whose device is missing says so plainly (not a USB-adapter message)', 'serial device /dev/ttyUSB_no_such_9' in _pf and 'not there' in _pf)
os.environ.pop('SCORE_LINK_PORT', None); sh0.set['linkcheck'] = False
o = do(sh0, b0_, 'load hs8s32u32n1i1024'); check('a Kintex build on a Tang target is refused with a plain sentence naming both kinds of card', 'made for the kintex_xc7k480t' in o and 'is a tang_nano_20k' in o and '`card ID` switches' in o)
do(sh0, b0_, 'card k7a'); _got = []
_og = _ST2.get_build; _ol = _ST2.load_bitstream; _of = _ST2.find_loader
_ST2.get_build = lambda store, name: dict(name=name, bit='x.bit'); _ST2.find_loader = lambda cfg=None: 'LOADER'
_ST2.load_bitstream = lambda b, confirm=False, loader=None, runner=None: (_got.append(runner([loader, '-c', 'ft232', b['bit']])), (False, 'stop here'))[1]
sh0.runner = lambda cmd, **kw: types.SimpleNamespace(returncode=0, stdout='', stderr='', cmd=list(cmd))
sh0.set['linkcheck'] = False; do(sh0, b0_, 'load whatever')
check('load on a target with a serial number adds the adapter choice to the loader command', _got and _got[0].cmd == ['LOADER', '-c', 'ft232', '--ftdi-serial', 'FT9ABCDE', 'x.bit'])
_ST2.get_build, _ST2.load_bitstream, _ST2.find_loader = _og, _ol, _of
do(sh0, b0_, 'card tang1')
# the Tang in the catalogue (ledger #1638)
o = do(sh0, b0_, 'builds'); check('on a Tang target builds lists only the Tang builds, with the card named', 'tang_s2c256' in o and '15222' in o and 'hs8s32u32n1i1024' not in o and 'builds for the Tang Nano 20K' in o)
o = do(sh0, b0_, 'builds all'); check('builds all lists the Kintex and the Tang builds', 'tang_s2c256' in o and 'hs8s32u32n1i1024' in o)
do(sh0, b0_, 'card k7b'); o = do(sh0, b0_, 'builds'); check('on a Kintex target builds lists only the Kintex builds', 'hs8s32u32n1i1024' in o and 'tang_s2c256' not in o and 'builds for the Kintex card' in o)
o = do(sh0, b0_, 'builds nonsense'); check('builds takes only all', 'error' in o and 'usage' in o)
do(sh0, b0_, 'card tang1')
o = do(sh0, b0_, 'use tang_s2c256'); check('use of a Tang build on the Tang target sets the host settings (1 block, 2 slices, 256 code words, narrow loads)', 'using' in o and sh0.set['blocks'] == 1 and sh0.set['slices'] == 2 and sh0.set['imem'] == 256 and sh0.set['narrow-loads'] is True and sh0.set['mul-units'] == 0)
check('its timing line carries the accepted-because-it-ran note', 'accepted: ran on the card' in o)
do(sh0, b0_, 'card k7b'); o = do(sh0, b0_, 'use tang_s2c256'); check('use of a Tang build on a Kintex target is refused', 'made for the tang_nano_20k' in o and 'error' in o)
_b = _ST2.get_build(None, 'tang_s2c256'); _cmds = []
_r = lambda cmd, **kw: (_cmds.append(list(cmd)), types.SimpleNamespace(returncode=0, stdout='Load SRAM: [====] 100.00%\nDone\nDONE\n', stderr=''))[1]
_ok, _msg = _ST2.load_bitstream(_b, loader='LOADER', runner=_r)
check('the Tang is loaded with openFPGALoader -b tangnano20k, SRAM only', _ok and _cmds[0][:3] == ['LOADER', '-b', 'tangnano20k'] and _cmds[0][3].endswith('sc_top_tang_v2.fs') and '-f' not in _cmds[0] and '--write-flash' not in _cmds[0])
_ok, _msg = _ST2.load_bitstream(_b, loader='LOADER', runner=lambda cmd, **kw: types.SimpleNamespace(returncode=0, stdout='Load SRAM: [==]\n', stderr=''))
check('a Tang load that never says DONE is not reported as loaded', not _ok)
_ob = dict(_b, bit=None); check('a Tang build whose bitstream file is missing says so', not _ST2.load_bitstream(_ob, loader='LOADER', runner=_r)[0])
check('the loader for the Tang is looked for on PATH before the nix one', _ST2.find_loader_for('tang_nano_20k', {'loader': __file__}) == __file__)
do(sh0, b0_, 'card k7a')
o = do(sh0, b0_, 'card remove k7a'); check('removing the current target makes another one current', 'removed target k7a' in o and sh0.target in ('k7b', 'tang1') and sh0.prompt_text() != 'score[k7a]> ')
sh1, b1_ = fresh(); check('a new shell comes back with the registry and the current target from the config file', sh1.target == _js.load(open(_cfgfile))['current_target'] and sh1.target is not None)
# the Tang's debugger (ledger #1627): recognised by its product text, and its serial devices are offered as the port
_dev('1-6', '0403', '6010', '2025030317'); open(os.path.join(_sysfs, '1-6', 'product'), 'w').write('SIPEED USB Debugger\n')
_tty = os.path.join(_tmp, 'ttyUSB1'); open(_tty, 'w').close(); os.symlink(_tty, os.path.join(_ser, 'usb-SIPEED_USB_Debugger_2025030317-if01-port0'))
sh2, b2_ = fresh(); o = do(sh2, b2_, 'card scan')
check('card scan recognises the Tang adapter and offers its serial device as the port to register', 'card add NAME tang_nano_20k port=' + os.path.realpath(_tty) in o)
_tty0 = os.path.join(_tmp, 'ttyUSB0x'); open(_tty0, 'w').close(); os.symlink(_tty0, os.path.join(_ser, 'usb-SIPEED_USB_Debugger_2025030317-if00-port0'))
sh2, b2_ = fresh(); o = do(sh2, b2_, 'card scan')
check('with two interfaces only the UART one (-if01) is offered as the port', 'card add NAME tang_nano_20k port=' + os.path.realpath(_tty) in o and 'card add NAME tang_nano_20k port=' + os.path.realpath(_tty0) not in o)
# a card with no build record says what it has (ledger #1633)
sh3, b3_ = fresh(); o = do(sh3, b3_, 'register vbyte programs/vbyte.s expect=programs.examples_v7:vbyte_ref out=same'); check('with no build the card is taken to have no byte loads: vbyte is refused', 'byte and halfword loads' in o and 'error' in o)
o = do(sh3, b3_, 'set narrow-loads on'); o = do(sh3, b3_, 'register vbyte programs/vbyte.s expect=programs.examples_v7:vbyte_ref out=same'); check('set narrow-loads on lets the same program register', 'registered vbyte' in o and 'error' not in o)
o = do(sh3, b3_, 'set narrow-loads maybe'); check('narrow-loads takes on or off only', 'error' in o)
# ---- pick (ledger #1643): the Kintex build picker --------------------------------------------------------------------------------------------------------
import score_pick_v6 as PK
shp, bp = fresh()
o = do(shp, bp, 'pick 8 32 32'); check('pick 8 32 32 names the build hs8s32u32n1i1024, says measured 266375 LUTs and that it is over the 80 % target', 'hs8s32u32n1i1024' in o and '266375' in o and 'measured' in o and 'does not fit' in o)
check('pick prints the generator and stage commands with the numbers filled in', 'python3 make_mb_v20.py 8 32 5 1 1024 5' in o and 'sh stage_mb_v17.sh' in o and '-tclargs hs8s32u32n1i1024' in o)
o = do(shp, bp, 'pick 8 16 16'); check('pick 8 16 16 (not built yet): fitted, fits, and says how far to trust it', 'fitted' in o and 'fits' in o and 'does not fit' not in o and 'off by up to' in o)
o = do(shp, bp, 'pick 4 16 2'); check('pick with 2 lanes is refused (no unit files for 2 lanes in the repo)', 'cannot be built' in o and 'lanes 2' in o and 'make_mb_v17' not in o)
o = do(shp, bp, 'pick 8 32 8'); check('pick for a unit width never measured gives no size, not a guess', 'no estimate' in o and 'LUTs =' not in o)
o = do(shp, bp, 'pick 8 32 32 1 1000'); check('code words that are not a power of two are refused', 'power of two' in o)
o = do(shp, bp, 'pick largest 16 32'); check('pick largest 16 32: 12 blocks (v3: the cheaper 32-lane unit; v2 said 11)', 'the most blocks of 16 slices' in o and ': 12 ' in o.replace('\x1b[1m', '').replace('\x1b[0m', ''))
o = do(shp, bp, 'pick 8'); check('pick with too few numbers prints the usage', 'usage: pick' in o)
shp.set['linkcheck'] = False
# the recipe against the REAL generator: all 6 levels x 5 unit widths (and the width the repo cannot build)
import tempfile as _tf
res = PK.check_recipe(_tf.mkdtemp())
check('recipe_sources equals the ADDITIONAL_SOURCES that make_mb_v17.py writes, for all %d level/width combinations' % len(res), all(r[2] for r in res))
check('every file the recipe names exists in s-core/ or s-core/fpga/ (widths 1, 4, 8, 16, 32, all levels)', all(not PK.missing_files(l, w) for l in range(6) for w in PK.UNIT_WIDTHS))
check('width 2 is the one the repo lacks (the reason pick refuses it)', PK.missing_files(0, 2) == ['uc_unitw2', 'uc_unith2'])
# the stage script copies every file the recipe names
import subprocess as _sp, shutil as _sh
_d = _tf.mkdtemp(); os.makedirs(os.path.join(_d, 'rtl'))
for _f in os.listdir(os.path.join(HERE, 'k7')):
    if _f.startswith('stage') and _f.endswith('.sh'): _sh.copy(os.path.join(HERE, 'k7', _f), _d)
_r = _sp.run(['sh', 'stage_mb_v16.sh'], cwd=_d, env=dict(os.environ, S_CORE=HERE), capture_output=True, text=True)
_have = {x[:-3] for x in os.listdir(os.path.join(_d, 'rtl'))}
check('stage_mb_v16.sh runs and stages every recipe file for all levels and widths', _r.returncode == 0 and all(f in _have for l in range(6) for w in PK.UNIT_WIDTHS for f in PK.recipe_sources(l, w)))
# the estimate
refs = PK.measured()
check('a measured build is returned as measured, exactly', PK.estimate(8, 32, 32, 1, 1024, 5)['luts'] == 266375 and PK.estimate(8, 32, 32, 1, 1024, 5)['trust'] == 'measured')
errs = PK.loo_errors()
check('leaving each measured SHAPE out (every build of its blocks x slices x unit) and re-fitting, the shapes the fit covers are within 2.5 %% (2.2 %% worst, hs5s8u32, #1679) (all %d builds: within 7.5 %%, the 8x32 builds being scaled from small shapes: -6.1 to -7.1 %%, was about -2.7 %% before hs3s8u32 and hs5s8u32 were measured) (v3, #1673); the old method missed hs2s16u32 by 11.5 %% (#1672)' % len(errs),
      errs and max(abs(e[3]) for e in errs if e[4] == 'fitted') < 2.5 and max(abs(e[3]) for e in errs) < 7.5)
check('the three small shapes and 4x16 are estimated by the fit, the 8x32 builds by the model / measured figures', {e[0]: e[4] for e in errs}['hs2s8u16n1i1024'] == 'fitted' and {e[0]: e[4] for e in errs}['hp4s16u16n1i1024'] == 'fitted')
check('a shape inside the measured range is estimated by the fit and says so', PK.estimate(6, 16, 16, 1, 1024, 5)['trust'] == 'fitted' and 'fitted on the' in PK.estimate(6, 16, 16, 1, 1024, 5)['how'])
check('a 32-lane shape is now fitted too (width term), and says so', PK.estimate(4, 8, 32, 1, 1024, 5)['trust'] == 'fitted' and '32-lane units' in PK.estimate(4, 8, 32, 1, 1024, 5)['how'])  # 3x8 at 32 lanes was predicted here until #1675 measured it
check('the pick report gives the fit\'s own bound for a fitted shape and says the error is unknown for a scaled one', 'is off by up to' in PK.pick_report(6, 16, 16, 1, 1024, 5) and 'error is not known' in PK.pick_report(16, 32, 16, 1, 1024, 5))
check('a shape far outside the measured range is not taken from the fit (scaled instead)', PK.estimate(16, 32, 16, 1, 1024, 5)['trust'] != 'fitted')

tg = PK.card_limits(); check('the 80 %% target used by the picker equals targets_v1.json (%d LUTs)' % int(tg['luts'] * tg['target_fraction']), int(PK.KINTEX_LUTS * PK.FIT_FRACTION) == int(tg['luts'] * tg['target_fraction']))
# on a Tang target pick is refused with a pointer
shp2, bp2 = fresh(); shp2._board = lambda: 'tang_nano_20k'
o = do(shp2, bp2, 'pick 8 32 32'); check('on a Tang target pick says it makes Kintex builds and how to switch', 'makes Kintex builds' in o and 'card ID' in o)
# ---- build (ledger #1646): the Kintex build runner, with a FAKE vivado --------------------------------------------------------------------------------------
import shutil as _shu
_store = tempfile.mkdtemp(); _fb = tempfile.mkdtemp(); _saved = []
S.ST.save_config = lambda cfg: _saved.append(dict(cfg))
_hdr0 = '    WNS(ns)      TNS(ns)  TNS Failing Endpoints  TNS Total Endpoints      WHS(ns)      THS(ns)  THS Failing Endpoints  THS Total Endpoints'
open(os.path.join(_fb, 'vivado'), 'w').write("#!/bin/sh\nN=$6\nsleep ${FAKE_SLEEP:-0}\nmkdir -p vivado_out_$N\nprintf 'Starting synth_design\\nStarting Routing\\n' > vivado_${N}_v5.log\nprintf '%s\\n%s\\n%s\\n' '" + _hdr0 + "' '    -------' '      0.900        0.000                      0               95811        0.050        0.000                      0               95811' > vivado_out_$N/timing_summary.txt\nprintf '| Slice LUTs*             |  75307 |\\n| Slice Registers         |  54038 |\\n| DSPs                    |     12 |\\n' > vivado_out_$N/utilization_routed.txt\necho bits > vivado_out_$N/$N.bit\n")
os.chmod(os.path.join(_fb, 'vivado'), 0o755)
shb, bb = fresh(); shb.cfg['store'] = _store
_path0 = os.environ['PATH']; os.environ['VIVADO_SETTINGS'] = '/nonexistent/settings64.sh'
o = do(shb, bb, 'build 4 16 16 1 1024 3'); check('build without go: makes the files in the work folder, lists the steps ok, says nothing was started', 'hp4s16u16n1i1024' in o and o.count(' ok ') >= 7 and 'nothing started' in o and os.path.isdir(os.path.join(_store, '_work_hp4s16u16n1i1024')))
check('build without go says Vivado is not found (not on the path here) but still prepares', 'Vivado not found' in o)
o = do(shb, bb, 'build hp4s16u16n1i1024'); check('build NAME is the same as the numbers', 'hp4s16u16n1i1024' in o and 'nothing started' in o)
o = do(shb, bb, 'build 4 16 16 1 1024 3 go'); check('go without Vivado is refused, with what to set', 'error' in o and 'Vivado not found' in o)
os.environ['PATH'] = _fb + os.pathsep + _path0; os.environ['FAKE_SLEEP'] = '3'
o = do(shb, bb, 'build 8 32 32 1 1024 5 go'); check('go for a design over the 80 % target is refused unless `force`', 'error' in o and 'does not fit' in o and 'force' in o and not os.path.exists(os.path.join(_store, '_work_hs8s32u32n1i1024', 'build_job.json')))
o = do(shb, bb, 'build 4 16 2 go'); check('go for 2 lanes is refused (no unit files)', 'cannot be built' in o)
o = do(shb, bb, 'build 4 16 16 1 1024 3 go'); check('go starts it detached and says nothing is loaded onto the card', 'started hp4s16u16n1i1024' in o and 'Nothing is loaded' in o)
o = do(shb, bb, 'build status hp4s16u16n1i1024'); check('build status: running', 'is running' in o)
o = do(shb, bb, 'build 4 16 16 1 1024 3 go'); check('a second go for a running build is refused', 'already running' in o)
o = do(shb, bb, 'build collect hp4s16u16n1i1024'); check('collect while it still runs is refused', 'still running' in o)
for _ in range(40):
    time.sleep(0.5)
    if 'has ended' in do(shb, bb, 'build status hp4s16u16n1i1024'): break
o = do(shb, bb, 'build status hp4s16u16n1i1024'); check('build status: ended, bitstream present', 'has ended' in o and 'present' in o)
_repo_json = os.path.join(HERE, 'builds_measured_v1.json'); _keep = open(_repo_json).read()
o = do(shb, bb, 'build collect hp4s16u16n1i1024'); check('collect: SAFE TO LOAD, figures printed, files copied to the store', 'SAFE TO LOAD' in o and '75307' in o and os.path.isfile(os.path.join(_store, 'vivado_out_hp4s16u16n1i1024', 'hp4s16u16n1i1024.bit')))
open(_repo_json, 'w').write(_keep)       # the test's collect wrote a record into the real file: put it back
o = do(shb, bb, 'build status nosuch'); check('build status with something that is not a build name is an error', 'not a build name' in o)
o = do(shb, bb, 'build'); check('build with no numbers prints the usage', 'usage: build' in o)
shb2, bb2 = fresh(); shb2._board = lambda: 'tang_nano_20k'
o = do(shb2, bb2, 'build 4 16 16'); check('on a Tang target build says it makes Kintex builds', 'makes Kintex builds' in o)
os.environ['PATH'] = _path0; os.environ.pop('FAKE_SLEEP', None); os.environ.pop('VIVADO_SETTINGS', None)
# ---- your own names (ledger #1660): load / use / Tab accept them
import score_names_v1 as _NM, json as _js
_ns = tempfile.mkdtemp(); _n1 = 'hs2s16u16n1i1024'; os.makedirs(os.path.join(_ns, 'vivado_out_' + _n1))
open(os.path.join(_ns, 'vivado_out_%s' % _n1, _n1 + '.bit'), 'wb').write(b'x' * 8)
_js.dump({'build': _n1, 'line': 'hs', 'blocks': 2, 'slices_per_block': 16, 'unit_lanes': 16, 'units_per_block': 1, 'unit_lw': 4, 'imem_words': 1024, 'mul_units': 1, 'narrow_loads': True}, open(os.path.join(_ns, 'sc_k7_%s.manifest.json' % _n1), 'w'))
_NM.set_label(_n1, user_name='29-11-26 Test 1', store=_ns)
_shn, _bpn = fresh(); _shn.cfg['store'] = _ns
_w = S.completions(_shn, 'load ')
check('Tab after load offers the shape name and your own name (quoted when it has spaces)', _n1 in _w and "'29-11-26 Test 1'" in _w)
check('use accepts your own name', _n1 in do(_shn, _bpn, 'use "29-11-26 test 1"'))
check('Tab after build status offers the shape names', _n1 in S.completions(_shn, 'build status '))
# scblocks_v2 (ledger #1684): the shell runs on a block of 24 slices; the old scblocks still refuses it
import scblocks as _B1, scblocks_v2 as _B2
class _T: 
    def __init__(self, lw): self.lw = lw
def _res(M, sl, lw):
    try: M.resolve_auto([_T(lw)], sl, 5, say=lambda *a, **k: None); return 'ok'
    except Exception as e: return str(e)
check('the old scblocks refuses 24 slices per block (power of two), scblocks_v2 does not', 'power of two' in _res(_B1, 24, 4) and _res(_B2, 24, 4) == 'ok' and 'power of two' in _res(_B1, 12, 2) and _res(_B2, 12, 3) == 'ok')
check('scblocks_v2: lw 4 fits 24 slices (a group of 16), lw 5 is still refused (needs 32)', _res(_B2, 24, 4) == 'ok' and 'needs 32 slices but a block has 24' in _res(_B2, 24, 5))
check('scblocks_v2: 16 and 32 slices behave as before (lw 4 and 5)', _res(_B2, 16, 4) == _res(_B1, 16, 4) == 'ok' and _res(_B2, 32, 5) == _res(_B1, 32, 5) == 'ok' and 'needs 32' in _res(_B2, 16, 5) and 'needs 32' in _res(_B1, 16, 5))
check('the shell imports scblocks_v9', 'import scblocks_v9 as scblocks' in open(os.path.join(HERE, 'score_shell_v49.py')).read() and 'import scblocks_v3 as scblocks' not in open(os.path.join(HERE, 'score_shell_v49.py')).read())
# ---- level 6 (ledger #1691): ht = sc_sys_v30, a job may ask for a width wider than the block --------------------------------------------------------------
import scblocks_v3 as _B3
def _res3(sl, lw, wide, ulw=5):
    _B3.WIDE_OK = wide
    try: _B3.resolve_auto([_T(lw)], sl, ulw, say=lambda *a, **k: None); return 'ok'
    except Exception as e: return str(e)
    finally: _B3.WIDE_OK = False
check('scblocks_v3 with WIDE_OK off is scblocks_v2 (lw 5 refused on 8 slices, fine on 32; lw 4 on 24 ok)', 'needs 32 slices but a block has 8' in _res3(8, 5, False) and _res3(32, 5, False) == 'ok' and _res3(24, 4, False) == 'ok' and 'needs 32 slices but a block has 24' in _res3(24, 5, False))
check('scblocks_v3 with WIDE_OK on lets lw 5 ask for the 32-lane unit on 8 slices, still refuses lw 6 and a unit narrower than the job', _res3(8, 5, True) == 'ok' and _res3(8, 0, True) == 'ok' and 'needs a unit of 64 lanes' in _res3(8, 6, True) and 'needs a unit of 16 lanes but this build has 8' in _res3(8, 4, True, 3))
check('the flag is off by default and a level 5 shell run does not turn it on', _B3.WIDE_OK is False)
shw, bw = fresh()
check('shell: no build in use -> not wide; hs build -> not wide; ht build -> wide', (shw.build is None and not shw._wide_ok()) and not (setattr(shw, 'build', {'name': 'hs2s24u32n1i1024'}) or shw._wide_ok()) and (setattr(shw, 'build', {'name': 'ht1s8u32n1i1024'}) or shw._wide_ok()))
o = PK.pick_report(1, 8, 32, 1, 1024, 6)
check('pick report for ht1s8u32n1i1024: names the build and files, gives a fitted estimate (v31), gives make_mb_v18 and stage_mb_v17 commands', 'ht1s8u32n1i1024' in o and 'sc_sys_v30' in o and 'no estimate' not in o and '(fitted)' in o and 'python3 make_mb_v18.py 1 8 5 1 1024 6' in o and 'sh stage_mb_v17.sh' in o and 'largest power of two' in o and 'Run on the card' in o)
check('pick report warns when the unit is wider than a block can use below level 6, and not at 32 slices or at level 6', 'warning: the 32-lane unit is wider than a block of 8 slices' in PK.pick_report(2, 8, 32, 1, 1024, 5) and 'warning' not in PK.pick_report(2, 32, 32, 1, 1024, 5) and 'warning: the 32-lane' not in PK.pick_report(1, 8, 32, 1, 1024, 6))
check('picker v4 recipe agrees with the real generator for levels 0 to 6 at every width', all(c[2] for c in PK.check_recipe(tempfile.mkdtemp())))
check('the stale sentence about the older method is gone', '7 to 11 %' not in open(os.path.join(HERE, 'score_pick_v4.py')).read())

# ---- v25 (ledger #1696): a single job may carry lw 5 ----------------------------------------------------------------------------------------------------
shj, bj = fresh()
o = do(shj, bj, 'add vsum 1 2 3 4 lw=5'); check('add ... lw=5 is accepted (v24 said "lw must be 0..4")', 'added job 0' in o and 'lw must be' not in o)
o = do(shj, bj, 'add vsum 1 2 3 4 lw=6'); check('add ... lw=6 is still refused', 'lw must be' in o)
o = do(shj, bj, 'add vsum 1 2 3 4 lw=4'); check('add ... lw=4 and lw=auto still work', 'added job 1' in o and 'added job 2' in do(shj, bj, 'add vsum 1 2 3 4 lw=auto'))
shj.set['blocks'] = 1; shj.set['slices'] = 8; shj.set['unit-lw'] = 5; shj.set['lw'] = None
shj.build = {'name': 'hs2s8u32n1i1024'}; o = do(shj, bj, 'plan'); check('plan with a level 5 build in use refuses the lw 5 job on 8 slices', 'needs 32 slices but a block has 8' in o)
shj.build = {'name': 'ht2s8u32n1i1024'}; o = do(shj, bj, 'plan'); check('plan with a level 6 build in use accepts it', 'needs 32 slices' not in o and 'error' not in o.lower())
import ladder_show_v2 as _LS, tempfile as _tf2
_jf = os.path.join(_tf2.mkdtemp(), 'j.json'); json.dump({'jobs': [{'kind': 'vsum', 'inputs': [1, 2, 3], 'lw': 5}, {'kind': 'vsum', 'inputs': [4, 5], 'lw': 0}]}, open(_jf, 'w'))
_b = io.StringIO()
with _cx.redirect_stdout(_b): _rc = _LS.main([_jf])
check('ladder_show_v2 shows a job file that has an lw 5 job (the per-job comparison after a run)', _rc == 0 and 'job 0' in _b.getvalue() and 'job 1' in _b.getvalue())
check('the shell compares through ladder_show_v3 (v34; v32 and older used ladder_show_v2)', 'import ladder_show_v3 as ladder_show' in open(os.path.join(HERE, 'score_shell_v49.py')).read() and 'import ladder_show_v2 as ladder_show' not in open(os.path.join(HERE, 'score_shell_v49.py')).read())
# ---- v26 (ledger #1701): a batch of only fused jobs never holds more of them than the block has fusion units ------------------------------------------------
import jobcomp_v4 as _JC4, jobcomp_v3 as _JC3, scblocks_v5 as _B5
def _fz(n, lw=3, unfused=0):
    return [_JC3.Task('vsum', [1, 2, 3, 4 + i], lw=lw) for i in range(n)] + [_JC3.Task('vsum', [9, 8, 7], lw=0) for _ in range(unfused)]
_p = _JC4.compile(_fz(4), imem=1024, dsh=256)
check('jobcomp_v4 with max_fused None is jobcomp_v2: 4 fused jobs stay in one batch, empty note', len(_p.batches) == 1 and len(_p.batches[0]) == 4 and _p.split_note == '')
_p = _JC4.compile(_fz(4), imem=1024, dsh=256, max_fused=1)
check('max_fused 1: 4 fused jobs -> 4 batches of one, all four jobs kept, note says 1 -> 4', [len(b) for b in _p.batches] == [1, 1, 1, 1] and sorted(sum(_p.batches, [])) == [0, 1, 2, 3] and 'batches cut 1 -> 4' in _p.split_note)
_p = _JC4.compile(_fz(4), imem=1024, dsh=256, max_fused=2)
check('max_fused 2: 4 fused jobs -> 2 batches of two', [len(b) for b in _p.batches] == [2, 2])
_p = _JC4.compile(_fz(2, unfused=1), imem=1024, dsh=256, max_fused=1)
check('a batch that also holds an unfused job is not cut (the unfused job is the slow one)', len(_p.batches) == 1 and len(_p.batches[0]) == 3 and _p.split_note == '')
_p = _JC4.compile(_fz(3, lw=0), imem=1024, dsh=256, max_fused=1)
check('unfused jobs only: not cut', len(_p.batches) == 1)
_p = _JC4.compile(_fz(1), imem=1024, dsh=256, max_fused=1)
check('one fused job with one unit: not cut', len(_p.batches) == 1 and _p.split_note == '')
try: _JC4.compile(_fz(2), imem=1024, dsh=256, max_fused=0); _ok0 = False
except _JC4.JobCompError: _ok0 = True
check('max_fused 0 is refused', _ok0)
import jobcomp_v2 as _JC2
check('jobcomp_v2.pack is put back after a split compile', _JC2.pack.__name__ == 'pack')
_B5.MAX_FUSED = None; _B5.WIDE_OK = True
_pl = _B5.plan_blocks(_fz(4), 2, imem=1024, dsh=256, slices=24, unit_lw=5, say=lambda *x, **k: None)
check('scblocks_v5 plan_blocks with MAX_FUSED None: each of 2 blocks holds its 2 fused jobs in one batch (as v4)', [len(bp.plan.batches) for bp in _pl] == [1, 1])
_say = []; _B5.MAX_FUSED = 1
_pl = _B5.plan_blocks(_fz(4), 2, imem=1024, dsh=256, slices=24, unit_lw=5, say=lambda *x, **k: _say.append(' '.join(str(y) for y in x)))
check('scblocks_v5 plan_blocks with MAX_FUSED 1: each block gets 2 batches of one fused job, and says so', [len(bp.plan.batches) for bp in _pl] == [2, 2] and len(_say) == 2 and 'block 0:' in _say[0] and 'block 1:' in _say[1])
_B5.MAX_FUSED = None; _B5.WIDE_OK = False
shf, bf = fresh()
check('shell: no build -> no split; ht n1 build -> 1; n2 build -> 2; set fused-split off -> none',
      shf._max_fused() is None and (setattr(shf, 'build', {'name': 'ht2s24u32n1i1024'}) or shf._max_fused() == 1) and (setattr(shf, 'build', {'name': 'ht2s24u32n2i1024'}) or shf._max_fused() == 2) and ('fused-split' in do(shf, bf, 'set fused-split off') or shf._max_fused() is None))
do(shf, bf, 'set fused-split on')
shf.set['blocks'] = 2; shf.set['slices'] = 24; shf.set['unit-lw'] = 5; shf.set['lw'] = None; shf.set['imem'] = 1024
shf.build = {'name': 'ht2s24u32n1i1024'}
for _i in range(4): do(shf, bf, 'add vsum 1 2 3 %d lw=3' % (4 + _i))
o = do(shf, bf, 'plan'); check('shell plan on ht2s24u32n1i1024 with 4 lw 3 jobs: says the batches were cut, 4 batches of one job listed', 'batches cut 1 -> 2' in o and o.count('batch 1:') == 2)
do(shf, bf, 'set fused-split off'); o = do(shf, bf, 'plan'); check('same plan with fused-split off: no cut note, one batch per block', 'batches cut' not in o and 'batch 1:' not in o)
check('the shell imports scblocks_v5 and sets MAX_FUSED', 'scblocks.MAX_FUSED = self._max_fused()' in open(os.path.join(HERE, 'score_shell_v49.py')).read())
# ---- v27 (ledger #1705): a mixed batch is cut when every unfused job costs less than the extra fused job -------------------------------------------------------
import jobcomp_v5 as _JC5, scblocks_v6 as _B6
def _mix(nu, nf, uw, fw=16):
    """nf fused vsum jobs of fw words (lw 3) and nu unfused vsum jobs of uw words"""
    return [_JC3.Task('vsum', list(range(fw)), lw=3) for _ in range(nf)] + [_JC3.Task('vsum', list(range(uw)), lw=0) for _ in range(nu)]
_p = _JC5.compile(_mix(1, 2, 16), imem=1024, dsh=256, max_fused=1)
check('v5: unfused job as costly as the fused ones (16 and 16 words): batch not cut (M1 of #1704)', len(_p.batches) == 1 and _p.split_note == '')
_p = _JC5.compile(_mix(1, 2, 2), imem=1024, dsh=256, max_fused=1)
check('v5: unfused job of 2 words beside two fused of 16: cut into 2 batches, the unfused job with the first fused one (M2 of #1704)', [len(b) for b in _p.batches] == [2, 1] and 'batches cut 1 -> 2' in _p.split_note and 2 in _p.batches[0])
_p = _JC5.compile(_mix(1, 2, 20), imem=1024, dsh=256, max_fused=1)
check('v5: unfused job costlier than the fused ones: not cut', len(_p.batches) == 1)
_p = _JC5.compile(_mix(2, 3, 4), imem=1024, dsh=256, max_fused=1)
check('v5: 2 short unfused + 3 fused with one unit: 3 batches (unfused + 1 fused, 1 fused, 1 fused), every job kept once', [len(b) for b in _p.batches] == [3, 1, 1] and sorted(sum(_p.batches, [])) == [0, 1, 2, 3, 4])
_p = _JC5.compile(_mix(1, 2, 2), imem=1024, dsh=256, max_fused=2)
check('v5: 2 fused with 2 units and a short unfused job: nothing to cut', len(_p.batches) == 1)
_p = _JC5.compile(_fz(4), imem=1024, dsh=256, max_fused=1)
check('v5: a batch of only fused jobs is cut as in v4 (4 batches of one)', [len(b) for b in _p.batches] == [1, 1, 1, 1])
_p = _JC5.compile(_mix(1, 2, 2), imem=1024, dsh=256)
check('v5: max_fused None is v2: one batch, empty note', len(_p.batches) == 1 and _p.split_note == '')
_pkw = _JC5.compile(_mix(1, 2, 8), imem=1024, dsh=256, max_fused=1, cost=lambda t: t.window_words * (3.0 if t.lw == 0 else 1.0))
check('v5: the cost function is used (an unfused job weighted x3: 8 words cost 24 > 16: not cut)', len(_pkw.batches) == 1)
import jobcomp_v2 as _JC2b
check('v5: jobcomp_v2.pack is put back', _JC2b.pack.__name__ == 'pack')
_B6.MAX_FUSED = 1; _B6.WIDE_OK = True; _say6 = []
_pl = _B6.plan_blocks(_mix(1, 2, 2), 1, imem=1024, dsh=256, slices=24, unit_lw=5, say=lambda *x, **k: _say6.append(' '.join(str(y) for y in x)))
check('scblocks_v6 plan_blocks (MAX_FUSED 1): short unfused + 2 fused -> 2 batches and a note', [len(bp.plan.batches) for bp in _pl] == [2] and len(_say6) == 1)
_pl = _B6.plan_blocks(_mix(1, 2, 16), 1, imem=1024, dsh=256, slices=24, unit_lw=5, say=lambda *x, **k: None)
check('scblocks_v6 plan_blocks (MAX_FUSED 1): unfused as costly as the fused -> one batch', [len(bp.plan.batches) for bp in _pl] == [1])
_B6.MAX_FUSED = None; _B6.WIDE_OK = False
shm, bm = fresh(); shm.set['blocks'] = 1; shm.set['slices'] = 24; shm.set['unit-lw'] = 5; shm.set['lw'] = None; shm.set['imem'] = 1024; shm.build = {'name': 'ht2s24u32n1i1024'}
do(shm, bm, 'add vsum 1 2 lw=0'); do(shm, bm, 'add vsum 1 2 3 4 5 6 7 8 9 10 11 12 13 14 15 16 lw=3'); do(shm, bm, 'add vsum 1 2 3 4 5 6 7 8 9 10 11 12 13 14 15 17 lw=3')
o = do(shm, bm, 'plan'); check('shell v27 plan: short unfused + 2 fused on an n1 build says the batches were cut, 2 batches listed', 'batches cut 1 -> 2' in o and 'batch 1:' in o)
do(shm, bm, 'set fused-split off'); o = do(shm, bm, 'plan'); check('same with fused-split off: one batch, no note', 'batches cut' not in o and 'batch 1:' not in o)
# ---- v28 (ledger #1710): the level 6 notice of `use` is true --------------------------------------------------------------------------------------------------
_src28 = open(os.path.join(HERE, 'score_shell_v49.py')).read()
check('v28: the stale sentences are gone from the shell ("the card has not run it", "reserved whole")', 'the card has not run it' not in _src28 and 'reserved whole' not in _src28 and 'Simulation-tested only' not in _src28)
check('v28: the notice names the lanes, the units per block and says it has run on the card (checked in the source text)', '%d fusion unit(s) per block' in _src28 and 'Run on the card' in _src28 and '16 of 24 slices' in _src28)
# ---- v29 (#1715): a program is checked against the code store the shell is set to
def _fresh29():
    b = io.StringIO(); s = S.Shell(out=b); s.set['linkcheck'] = False; return s, b
import glob as _glob
_big = os.path.join(HERE, 'programs', 'made', 'v29_big7.s')
_had = os.path.exists(_big)
_sh, _b = _fresh29()
try:
    _sh.run_lines('make v29_big7 mul arg mul arg mul arg mul arg mul arg mul arg mul arg then sum')
except Exception as _e: pass
check('v29: make of the 132-word kind at the default 128-word store is refused with the sizes', 'code needs 132 words, the store has 128' in _b.getvalue())
for _f in _glob.glob(os.path.join(HERE, 'programs', 'made', 'v29_big7.*')): os.remove(_f)
_sh, _b = _fresh29(); _sh.set['imem'] = 256
_sh.run_lines('make v29_big7 mul arg mul arg mul arg mul arg mul arg mul arg mul arg then sum; add v29_big7 seq 1 8 1 arg=3; plan')
_o = _b.getvalue()
check('v29: after `set imem 256` the same kind is made and planned (no size error)', 'does not assemble' not in _o and 'error' not in _o.lower() and 'v29_big7' in _o)
for _f in _glob.glob(os.path.join(HERE, 'programs', 'made', 'v29_big7.*')): os.remove(_f)
# ---- v30 (#1717): the level 6 note of the picker
_pk = open(os.path.join(HERE, 'score_pick_v6.py')).read()
check('v30: the level 6 note no longer says "simulation only so far" or "the whole block"', 'simulation only so far' not in _pk and 'reserves the whole block' not in _pk and 'Run on the card: 8 and 24 slice blocks' in _pk)
_sh30 = open(os.path.join(HERE, 'score_shell_v49.py')).read()
check('v30 (v34, v39: now pick v9 and build v7): the shell imports score_pick_v10 and score_build_v9', 'import score_pick_v10 as PK, score_build_v9 as BD' in _sh30)
_TG.scan, _TG.scan_usb, _TG.find_adapter = _o_scan, _o_usb, _o_find
for _k in ('SCORE_OPENOCD_CFG', 'SCORE_OPENOCD_TCL', 'SCORE_SHELL_CONFIG'): os.environ.pop(_k, None)
# ---- v31 (#1723): picker v6: a size estimate for level 6 shapes, the second unit, the lw limit in the note
import score_pick_v5 as _PK5
# v32 (#1740): the two 4 x 8 builds were measured after v31 (#1728, #1731), so the v31 checks that used them as 'not built' now use 3 x 8, which is still not built; the 4 x 8 builds are checked as measured
_e = PK.estimate(3, 8, 32, 1, 1024, 6)
check('v31 (3 x 8 now): ht3s8u32n1i1024 (not built) has a fitted estimate near 36,900 LUTs (v5 had none)', _e['trust'] == 'fitted' and 36000 < _e['luts'] < 37800 and _PK5.estimate(3, 8, 32, 1, 1024, 6)['luts'] is None)
check('v32: the two 4 x 8 builds are measured: 48,409 and 57,113 LUTs', PK.estimate(4, 8, 32, 1, 1024, 6)['trust'] == 'measured' and PK.estimate(4, 8, 32, 1, 1024, 6)['luts'] == 48409 and PK.estimate(4, 8, 32, 2, 1024, 6)['trust'] == 'measured' and PK.estimate(4, 8, 32, 2, 1024, 6)['luts'] == 57113)
_e2 = PK.estimate(3, 8, 32, 2, 1024, 6)
check('v31 (3 x 8 now): a second 32-lane unit adds 3 x (1,146 + 95 x 8) = about 5,715 LUTs on 3 x 8, and the report says it is an exact line through two pairs', abs((_e2['luts'] - _e['luts']) - 3 * (PK.UNIT2_A + PK.UNIT2_B * 8)) < 2 and 'exact line' in _e2['how'] and _e2['trust'] == 'scaled')
check('v31: the measured ht builds are still returned exactly', all(PK.estimate(*a)['trust'] == 'measured' for a in [(2, 8, 32, 1, 1024, 6), (2, 8, 32, 2, 1024, 6), (2, 24, 32, 1, 1024, 6), (2, 24, 32, 2, 1024, 6)]) and PK.estimate(2, 24, 32, 2, 1024, 6)['luts'] == 59678)
check('v31: the unit line passes through the two measured pairs per block (1,905 at 8 slices, 3,422.5 at 24)', abs(PK.UNIT2_A + PK.UNIT2_B * 8 - 1905) < 0.01 and abs(PK.UNIT2_A + PK.UNIT2_B * 24 - 3422.5) < 0.01)
_worst = max(abs(x[3]) for x in PK.loo_errors() if x[4] == 'fitted')
check('v31: the fitted leave-one-out error is still under 3 % (v5: 2.2 %)', _worst < 3.0)
_diff = max(abs(PK.estimate(*a)['luts'] - _PK5.estimate(*a)['luts']) / float(_PK5.estimate(*a)['luts']) for a in [(6, 16, 16, 1, 1024, 5), (4, 8, 32, 1, 1024, 5), (8, 16, 16, 1, 1024, 5), (12, 32, 32, 1, 1024, 5), (6, 24, 32, 1, 1024, 3), (5, 16, 32, 1, 1024, 5)])
check('v31: estimates of the levels below 6 move by under 0.5 % against v5 (the ht builds only enter the shape fit)', _diff < 0.005)
_t = PK.pick_report(2, 8, 32, 2, 1024, 6)
check('v31: the level 6 note says lw up to 5 is accepted on 8 slices (v5 said 3)', 'lw up to 5 is accepted' in _t and 'lw up to 3 is accepted' not in _t and 'lw up to 3 is accepted' in _PK5.pick_report(2, 8, 32, 2, 1024, 6))
check('v31: other levels and the 16-lane level 6 shapes are not given a second unit term', PK.estimate(4, 8, 16, 2, 1024, 5)['luts'] == _PK5.estimate(4, 8, 16, 2, 1024, 5)['luts'])
# ---- v32 (ledger #1740): the `version` command and the tidier help list
shv, bufv = fresh()
o = do(shv, bufv, 'version')
check('v32: `version` says which shell this is', 'S-Core shell v49' in o and 'score_shell_v49.py' in o and S.VERSION == 'v49')
oh = do(shv, bufv, 'help')
check('v32: the help list starts with the version and lists `version`', oh.startswith('S-Core shell v49') and '  version ' in oh and 'show which version' in oh)
_lines = oh.split('\n')
_names = ('list', 'show', 'remove', 'clear', 'new', 'code', 'settings', 'plan', 'run', 'usage')
_short = [l for l in _lines if any(l.startswith('  ' + n + ' ') for n in _names)]
_cols = set(len(l) - len(l[2:].split('  ', 1)[1].lstrip(' ')) if '  ' in l[2:] else -1 for l in _short)
check('v32: every short command is followed by its explanation at the same column (4 + 24), not pushed out by the longest usage line', len(_short) >= 8 and len(_cols) == 1 and _cols == {28})
check('v32: no explanation starts further right than that column', all((len(l) - len(l.lstrip(' '))) <= 28 for l in _lines if l.strip() and not l.startswith('  ' + ' ' * 0 + 'S-Core')))
check('v32: a long usage line is shown whole on its own line, with the explanation under it', any(l == '  ' + S.COMMANDS['add'][1] for l in _lines) and _lines[_lines.index('  ' + S.COMMANDS['add'][1]) + 1].startswith(' ' * 28 + 'add a job'))
check('v32: `help COMMAND` is as before', S.COMMANDS['plan'][1] in do(shv, bufv, 'help plan'))
_r = subprocess.run([sys.executable, os.path.join(HERE, 'score_shell_v49.py'), '--version'], capture_output=True, text=True, cwd=HERE)
check('v32: `--version` prints it and leaves', _r.returncode == 0 and 'S-Core shell v49' in _r.stdout)
_r = subprocess.run([sys.executable, os.path.join(HERE, 'score_shell_v49.py'), '--plain', '-q', '-c', 'version'], capture_output=True, text=True, cwd=HERE)
check('v32: `-c version` works from the command line', _r.returncode == 0 and 'S-Core shell v49' in _r.stdout)
# ---- v34 (ledger #1744): link check tries again, `pause`, and the comparison after a run on a build with more than 128 code words
import types as _T
def _fake(rcs, calls):
    def run(cmd, **kw):
        calls.append(cmd); rc = rcs[min(len(calls) - 1, len(rcs) - 1)]
        return _T.SimpleNamespace(returncode=rc, stdout='' if rc == 0 else 'PING FAILED: LinkError: the JTAG link answered with a wrong marker (0xf)', stderr='')
    return run
shl, bufl = fresh(); shl.set['linkcheck'] = True; shl.watch = _T.SimpleNamespace(check=lambda: ('ok', '')); calls = []
shl.runner = _fake([1, 1, 0], calls); shl.link_preflight(ping=True)
check('v34 (still): a link check that fails twice and then answers goes on (3 tries) and says it is trying again', len(calls) == 3 and 'trying again' in bufl.getvalue())
calls2 = []; shl.runner = _fake([1], calls2)
try: shl.link_preflight(ping=True); _raised = False
except S.ShellError as e: _raised = 'failed its check' in str(e)
check('v34 (still): a link that never answers is an error after LINK_TRIES (4) tries, with the same plain sentence as before', _raised and len(calls2) == S.LINK_TRIES == 4)
calls3 = []; shl.runner = _fake([0], calls3); shl.link_preflight(ping=True)
check('v34 (still): a link that answers at once is asked once', len(calls3) == 1)
o = do(shl, bufl, 'pause 0')
check('v34 (still): `pause 0` is accepted, `pause x` and `pause 99` are refused, and it is in the help list', 'error' not in o and 'usage: pause' in do(shl, bufl, 'pause x') and 'usage: pause' in do(shl, bufl, 'pause 99') and '  pause ' in do(shl, bufl, 'help'))
import glob as _g
shb, bufb = fresh(); shb.set['linkcheck'] = False
o = do(shb, bufb, 'set imem 1024; make t33big pair mul mul arg mul arg mul arg mul arg mul arg mul arg mul arg mul arg then sum; add t33big seq 3 24 1 arg=3')
try:
    _t = shb.tasks()[0]; _res = os.path.join(HERE, 'score_shell_t33_results.json')
    json.dump([{'job': 0, 'result': _t.expected()}], open(_res, 'w'))
    o = do(shb, bufb, 'check ' + _res)
    check('v34 (still): after a run on a 1,024-word build the comparison works for a program of more than 128 words (v32: "the store has 128")', 'MATCH' in o and 'JobCompError' not in o and 'error' not in o.lower())
    _v32 = S.__name__
finally:
    for f in _g.glob(os.path.join(HERE, 'programs', 'made', 't33big.*')) + [os.path.join(HERE, 'score_shell_t33_results.json')]:
        if os.path.exists(f): os.remove(f)
# ---- v34 (#1749): picker v7, second-unit term on three pairs; the help texts
import score_pick_v7 as _P7, score_pick_v6 as _PK6
check('v34 (still): the unit term reproduces the three measured pairs per block: 1,905 (2 x 8), 3,422.5 (2 x 24), 2,176 (4 x 8)', all(abs(_P7.UNIT2_A + _P7.UNIT2_B * s + _P7.UNIT2_C * nb - w) < 0.01 for nb, s, w in [(2, 8, 1905), (2, 24, 3422.5), (4, 8, 2176)]))
check('v34 (still): the measured ht builds are still returned exactly by v7', all(_P7.estimate(*a)['trust'] == 'measured' for a in [(2, 8, 32, 1, 1024, 6), (2, 8, 32, 2, 1024, 6), (2, 24, 32, 2, 1024, 6), (4, 8, 32, 1, 1024, 6), (4, 8, 32, 2, 1024, 6)]))
_e8 = _P7.estimate(8, 8, 32, 2, 1024, 6)
check('v34 (still): an 8-block shape says it is beyond the 4 measured blocks (an extrapolation); a 3-block one does not', 'extrapolation' in _e8['how'] and 'extrapolation' not in _P7.estimate(3, 8, 32, 2, 1024, 6)['how'])
check('v34 (still): levels below 6 are the same in v7 as in v6', all(_P7.estimate(*a)['luts'] == _PK6.estimate(*a)['luts'] for a in [(4, 8, 32, 1, 1024, 5), (6, 16, 16, 1, 1024, 5), (3, 8, 32, 1, 1024, 6)]))
o = do(sh, buf, 'help make'); o2 = do(sh, buf, 'help set'); o3 = do(sh, buf, 'help pick')
check('v34 (still): `make` help lists sra rol ror min max gt lt eq ne mul diff prefix and pair; `set` says lw 0..5; `pick` says LEVEL 0 to 6', all(x in o for x in ('sra', 'rol', 'ror', 'gt lt eq ne', 'diff prefix', 'pair OP')) and '0..5' in o2 and 'LEVEL 0 to 6' in o3)
# ---- v35 (#1755): the `loop` command (looprun_v2.py)
import looprun_v2 as _LR, random as _rnd
o = do(sh, buf, 'loop vgain 1000 77 5 1 arg=128 until=same max=50 dry')
check('v36: loop dry, the settling example of scope 8.3: stops at round 11 with [0, 0, 0, 0]', 'loop done after 11 rounds' in o and 'round 10: [1, 0, 0, 0]' in o and 'last answer: [0, 0, 0, 0]' in o and sh.loop_answers[0] == [500, 38, 2, 0] and sh.loop_answers[2] == [125, 9, 0, 0] and len(sh.loop_answers) == 11)
o = do(sh, buf, 'loop vgain 4096 1000 256 arg=192 rounds=4 max=10 dry')
check('v36: loop dry, the fixed-count example: 4 rounds, answers [3072, 750, 192] ... [1296, 315, 81]', 'loop done after 4 rounds' in o and sh.loop_answers == [[3072, 750, 192], [2304, 562, 144], [1728, 421, 108], [1296, 315, 81]])
o = do(sh, buf, 'loop vmax 17 4 99 42 8 rounds=1 max=1 dry')
check('v36: loop dry, the one-pass example: one round, [99]', 'loop done after 1 round:' in o and sh.loop_answers == [[99]])
o = do(sh, buf, 'loop vgain 1000 77 5 1 arg=128 until=same max=5 dry')
check('v36: a loop that does not settle within max says so in red words and still ends', 'did NOT settle' in o and 'maximum of 5 rounds' in o and len(sh.loop_answers) == 5)
n_err = sh.errors
for cmd, want in [('loop vgain 1 2 3 arg=128 max=5 dry', 'say when to stop'), ('loop vgain 1 2 3 arg=128 until=same dry', 'max=N is required'), ('loop vsum 1 2 3 rounds=3 max=5 dry', 'one word'), ('loop vgain 1 2 3 rounds=9 max=5 dry', 'more than the maximum'), ('loop vgain 1 2 3 rounds=2 max=5000 dry', 'maximum rounds'), ('loop vgain 1 2 3 from=0 rounds=2 max=3 dry', 'takes its inputs from the answers'), ('loop', 'usage')]:
    try: o = do(sh, buf, cmd)
    except Exception as e: o = str(e)
    check('v36: `%s` is refused in plain words (%s)' % (cmd, want), want in o)
# the reference table against what the shell itself predicts, on random data
_ok = True
sh.ensure_kind('vprefix'); sh.ensure_kind('vcount')
for kind in ('vgain', 'vmax', 'vsum', 'vprefix', 'vcount'):
    for _ in range(6):
        d = [_rnd.randint(0, 2 ** 32 - 1) if _ % 2 else _rnd.randint(0, 5000) for _ in range(_rnd.randint(1, 12))]; arg = _rnd.randint(0, 300)
        t = sh.validate([{'kind': kind, 'inputs': d, 'arg': arg}], dict(sh.programs))[0]
        _ok = _ok and [int(v) for v in t.expected()] == _LR.reference_step(kind, arg)(d)
check('v36: looprun_v2.REFERENCE agrees with the shell\'s own expected answer for vgain vmax vsum vprefix vcount on random data', _ok)
# the card path with a fake card: the shell's `run` replaced by one that writes the results file from the expected answer
_calls = []
def _fake_run(a, lie=False):
    j = sh.jobs; _calls.append(len(j)); t = sh.validate(j, dict(sh.programs))[0]
    ans = [int(v) for v in t.expected()]
    if lie: ans = [ans[0] + 1] + ans[1:]
    json.dump([{'job': 0, 'result': ans}], open(sh.set['out'], 'w'))
_keep = sh.do_run
sh.do_run = _fake_run; sh.jobs = []
o = do(sh, buf, 'loop vgain 4096 1000 256 arg=192 rounds=4 max=10')
check('v36: loop on the (fake) card: one run per round (4), one job each, the answers read back and the job list left as it was (empty)', _calls == [1, 1, 1, 1] and 'loop done after 4 rounds' in o and sh.loop_answers[-1] == [1296, 315, 81] and sh.jobs == [] and 'card MATCH' in o)
sh.jobs = [{'kind': 'vsum', 'inputs': [1, 2]}]; _calls[:] = []
o = do(sh, buf, 'loop vgain 4096 1000 256 arg=192 rounds=2 max=10')
check('v36: a job list already in the shell is untouched by a loop', sh.jobs == [{'kind': 'vsum', 'inputs': [1, 2]}] and _calls == [1, 1])
sh.jobs = []
sh.do_run = lambda a: _fake_run(a, lie=True); _calls[:] = []
o = do(sh, buf, 'loop vgain 4096 1000 256 arg=192 rounds=4 max=10')
check('v36: a card answer that differs from the expected one stops the loop at round 1 and says both answers', _calls == [1] and 'loop stopped' in o and 'differs' in o and 'card [4097' in o.replace('3073', '4097') or ('card [3073' in o and 'expected [3072' in o))
sh.do_run = _keep
for f in (sh.set['out'],):
    if os.path.exists(f) and f.endswith('shell_results.json'): pass
check('v36: `loop` is a command and is listed by `help`', 'loop' in sh.cmds and '  loop ' in do(sh, buf, 'help'))
sh.do_run = _fake_run; sh.jobs = []
o = do(sh, buf, 'loop vgain 4096 1000 256 arg=192 rounds=4 max=10')
check('v36: a card loop prints the seconds of every round and a total with the average and the slowest round', len(__import__('re').findall(r'card MATCH   \d+\.\d\d s', o)) == 4 and ' s in all for 4 rounds' in o and 'a round on average' in o and len(sh.loop_seconds) == 4)
o = do(sh, buf, 'loop vgain 4096 1000 256 arg=192 rounds=4 max=10 dry')
check('v36: a dry loop prints no times (they would mean nothing)', ' s in all' not in o and 'card MATCH' not in o)
o = do(sh, buf, 'loop vmax 17 4 99 rounds=1 max=1 dry')
check('v36: one round says "1 round" and "at most 1 round"', 'loop: vmax x 3 word(s), 1 round, at most 1 round' in o and 'the 1 round asked for is done' in o and '1 rounds' not in o)
sh.do_run = _keep
# ---- v37 (#1759): where the time went, and `quick`
import time as _time
_cnt = {'link': 0, 'card': 0, 'scb': 0, 'chk': 0}
def _lp(*a, **k): _cnt['link'] += 1; _time.sleep(0.03)
def _cc(*a, **k): _cnt['card'] += 1; _time.sleep(0.02)
def _scb(*a, **k): _cnt['scb'] += 1; _time.sleep(0.05); return 0, ''
def _dc(*a, **k): _cnt['chk'] += 1
sh.link_preflight, sh.check_card, sh._call_scblocks, sh.do_check = _lp, _cc, _scb, _dc
def _run3(a):
    sh.link_preflight(ping=True); sh.check_card(); j = sh.jobs; t = sh.validate(j, dict(sh.programs))[0]
    sh._call_scblocks([]); sh.do_check([sh.set['out']])
    json.dump([{'job': 0, 'result': [int(v) for v in t.expected()]}], open(sh.set['out'], 'w'))
sh.do_run = _run3; sh.jobs = []
o = do(sh, buf, 'loop vgain 4096 1000 256 arg=192 rounds=4 max=10')
check('v37: a loop prints where the time went: link check 4x, card check 4x, scblocks 4x, answer check 4x, and "everything else"', all(x in o for x in ('where the time went', 'link check', '(4x)', 'card check', 'build, load, run and read (scblocks)', 'answer check', 'everything else')) and _cnt == {'link': 4, 'card': 4, 'scb': 4, 'chk': 4} and 0.1 < sh.loop_phases['link check'] < 1.0)
check('v37: after the loop the shell\'s own methods are back (the patched stand-ins, not the timing wrappers)', sh.link_preflight is _lp and sh.check_card is _cc and sh._call_scblocks is _scb and sh.do_check is _dc)
for k in _cnt: _cnt[k] = 0
o = do(sh, buf, 'loop vgain 4096 1000 256 arg=192 rounds=4 max=10 quick')
check('v37: `quick` does the link check and the card check once (round 1) and still runs scblocks and the answer check every round', _cnt == {'link': 1, 'card': 1, 'scb': 4, 'chk': 4} and 'loop done after 4 rounds' in o and 'quick: link check and card check in round 1 only' in o and sh.link_preflight is _lp)
sh.do_run = lambda a: _run3(a) or (_ for _ in ()).throw(S.ShellError('the link dropped'))
for k in _cnt: _cnt[k] = 0
try: o = do(sh, buf, 'loop vgain 4096 1000 256 arg=192 rounds=4 max=10 quick')
except Exception as e: o = 'EXC ' + str(e)
check('v37: a round that fails under `quick` is an error that stops the loop at round 1 and the methods are restored', ('link dropped' in o or 'EXC' in o) and sh.link_preflight is _lp and sh.check_card is _cc)
o = do(sh, buf, 'loop vgain 4096 1000 256 arg=192 rounds=2 max=10 dry')
check('v37: a dry loop prints no phase line', 'where the time went' not in o)
sh.do_run = _keep

# ---------------- v38 (ledger #1785): load closes the OpenOCD links that earlier runs left open
S.RELEASE_WAIT = 0
events = []
class FakeLink:
    def __init__(self, name, boom=False): self.name = name; self.boom = boom
    def close(self):
        events.append('close ' + self.name)
        if self.boom: raise OSError('already gone')
S.OPEN_LINKS[:] = [FakeLink('a'), FakeLink('b', boom=True), FakeLink('c')]
_rr = fake_runner
def _ordered(cmd, **kw): events.append('runner ' + os.path.basename(str(cmd[0]))); return _rr(cmd, **kw)
sh7.runner = _ordered; card['S'] = 4; card['healthy'] = True; card['imem_words'] = 128
o = do(sh7, buf7, 'load ' + good)
check('v38: load closes every link the runs left open (one that fails to close does not stop the others) before the loader is called', events[:3] == ['close a', 'close b', 'close c'] and any(e.startswith('runner') for e in events[3:]) and S.OPEN_LINKS == [])
check('v38: load says how many links it closed, and still loads normally', 'closed 3 OpenOCD link(s) left open by earlier runs' in o and 'loaded %s' % good in o)
events.clear(); o = do(sh7, buf7, 'load ' + good)
check('v38: with no link open load says nothing about links and closes nothing', 'OpenOCD link' not in o and not any(e.startswith('close') for e in events) and 'loaded %s' % good in o)
sh7.runner = _rr
S.OPEN_LINKS[:] = [FakeLink('x'), FakeLink('y')]; events.clear(); o = do(sh7, buf7, 'release')
check('v38: `release` closes the links by hand and says how many', events == ['close x', 'close y'] and 'closed 2 OpenOCD link(s)' in o and S.OPEN_LINKS == [])
o = do(sh7, buf7, 'release'); check('v38: `release` with nothing open says so', 'no OpenOCD link of this shell was open' in o)
o = do(sh7, buf7, 'release now'); check('v38: `release` with an argument is a usage error', 'usage: release' in o)
check('v38: release is in the command table, in the help groups and in SHELL_v49.md', 'release' in S.COMMANDS and any('release' in g for _, g in S.GROUPS) and '### `release`' in open(os.path.join(HERE, 'SHELL_v49.md')).read())
# the watcher: a fake jtagport module whose scanner opens nothing real
class _FakeScanner:
    def __init__(self, *a, **k): self.opened = True
_fake = types.ModuleType('jtagport'); _fake.OpenOcdScanner = _FakeScanner
_real = sys.modules.get('jtagport'); sys.modules['jtagport'] = _fake; S.OPEN_LINKS.clear()
try:
    ok1 = S.watch_links(); s1 = _FakeScanner(); ok2 = S.watch_links(); s2 = _FakeScanner()
finally:
    if _real is not None: sys.modules['jtagport'] = _real
    else: sys.modules.pop('jtagport', None)
check('v38: the watcher records every scanner opened, and calling it again does not record twice or lose any', ok1 and ok2 and S.OPEN_LINKS == [s1, s2])
S.OPEN_LINKS.clear()
check('v38: the version is v38 and --version says so', S.VERSION == 'v49')

# ---- v39 (ledger #1795): the shared RAM size in pick, build and use
o = do(shp, bp, 'pick 4 8 32 2 1024 6 dsh=4096')
check('v39: pick ... dsh=4096 names ht4s8u32n2i1024d4096, calls make_mb_v20.py with the size, and says the block RAM it adds is arithmetic and the LUT effect unknown', 'ht4s8u32n2i1024d4096' in o and 'python3 make_mb_v20.py 4 8 5 2 1024 6 4096' in o and '-tclargs ht4s8u32n2i1024d4096' in o and 'block RAM: about +14.0 tiles' in o and 'NOT known' in o)
o = do(shp, bp, 'pick 4 8 32 2 1024 6 dsh=100'); check('v39: pick with a shared RAM that is not a power of two from 32 to 4096 is refused', 'cannot be built' in o and 'power of two' in o)
o = do(shp, bp, 'pick 4 8 32 2 1024 6 dsh=8192'); check('v43: pick ... dsh=8192 at level 6 names ht4s8u32n2i1024d8192, calls make_mb_v20.py with 8192, and is not refused', 'ht4s8u32n2i1024d8192' in o and 'python3 make_mb_v20.py 4 8 5 2 1024 6 8192' in o and 'cannot be built' not in o)
o = do(shp, bp, 'pick 4 8 32 2 1024 6 dsh=8192'); check('v43: the dsh=8192 report names sc_sys_v31 / sc_block_v12 / sc_top_k7_v24 in its files line and stages with stage_mb_v18.sh (not v17)', 'dispatcher sc_sys_v31, block sc_block_v12, top sc_top_k7_v24' in o and 'sh stage_mb_v18.sh' in o and 'stage_mb_v17' not in o)
o = do(shp, bp, 'pick 4 8 32 2 1024 6 dsh=4096'); check('v43: the dsh=4096 report still names the v30 / v11 / v23 files and stage_mb_v17.sh (proven builds unchanged)', 'dispatcher sc_sys_v30, block sc_block_v11, top sc_top_k7_v23' in o and 'sh stage_mb_v17.sh' in o)
o = do(shp, bp, 'pick 4 8 32 2 1024 5 dsh=8192'); check('v43: dsh=8192 below level 6 is refused and says why', 'cannot be built' in o and 'needs level 6' in o)
o = do(shp, bp, 'pick 4 8 32 2 1024 6 dsh=16384'); check('v43: dsh=16384 is refused (a power of two from 32 to 8192)', 'cannot be built' in o and '8192' in o)
o = do(shp, bp, 'pick 8 32 32'); check('v39: pick without dsh is as before (256 words, no d suffix, make_mb_v20.py with no size)', 'hs8s32u32n1i1024' in o and 'make_mb_v20.py 8 32 5 1 1024 5\n' in o + '\n' and 'ht' not in o.split('\n')[0])
o = do(shp, bp, 'pick largest 8 32 dsh=4096'); check('v39: pick largest accepts dsh=', 'cannot be built' not in o)
shb, bb = fresh(); shb.cfg['store'] = _store
o = do(shb, bb, 'build 4 8 32 2 1024 6 dsh=4096')
check('v39: build ... dsh=4096 without go: the files are made under the d4096 name, every step ok, nothing started', 'ht4s8u32n2i1024d4096' in o and o.count(' ok ') >= 7 and 'nothing started' in o and os.path.isdir(os.path.join(_store, '_work_ht4s8u32n2i1024d4096')))
o = do(shb, bb, 'build ht4s8u32n2i1024d4096'); check('v39: build NAME with the d suffix is the same as the numbers with dsh=', 'ht4s8u32n2i1024d4096' in o and 'nothing started' in o and 'error' not in o)
import make_manifest_v7 as _MM7
_m = _MM7.manifest(4, 8, 5, 2, 1024, 6); _m['build'] += 'd4096'; _m['dsh_words'] = 4096
json.dump(_m, open(os.path.join(_store, 'sc_k7_ht4s8u32n2i1024d4096.manifest.json'), 'w'))
o = do(shb, bb, 'use ht4s8u32n2i1024d4096')
check('v39: use of a d4096 build sets the shell\'s dsh to 4096 and says so', 'shared RAM 4096 words' in o and shb.set['dsh'] == 4096)
o = do(shb, bb, 'use ht4s8u32n2i1024'); check('v39: the short name without the d suffix takes the 256-word build (not the d4096 one) and the shell\'s dsh goes back to none', 'using ht4s8u32n2i1024:' in o and 'd4096' not in o.split('\n')[0] and shb.set['dsh'] is None)
o = do(shb, bb, 'use ht4s8u32n2i1024d4096')
o = do(shb, bb, 'clear; add vsum seq 1 3000 1; plan'); check('v39: with dsh 4096 a 3,000-word vsum plans in one batch (it needs about 3,009 shared words)', 'error' not in o and 'shared 30' in o and '/4096' in o)
# ---- v48 (ledger #1902): the `import` command (a recipe over a file or folder; a batch file over one series of a data file)
import numpy as np, import_engine_v1 as _E
dd = tempfile.mkdtemp()
def wr(name, text):
    p = os.path.join(dd, name); open(p, 'w').write(text); return p
csv = wr('readings.csv', 'alpha,beta,gamma\n1,10,100\n2,20,200\n3,30,300\n4,40,400\n')
nohead = wr('plain.txt', '5 6\n7 8\n9 10\n')
rowsf = wr('rows.csv', 'x,1,2,3\ny,4,5,6\n')
bat = wr('sums.score', '# sum of the series\nadd vsum {data}\nadd vmax {data}\n')
sh, buf = fresh()
o = do(sh, buf, 'import %s %s column beta dry' % (bat, csv)); check('v48 import batch dry: column by heading, the {data} filled with 10 20 30 40, nothing run', 'column beta: 4 numbers' in o and 'add vsum 10 20 30 40' in o and 'nothing is run' in o and len(sh.jobs) == 0)
o = do(sh, buf, 'import %s %s column 3' % (bat, csv)); check('v48 import batch: column 3 by number is gamma; the two commands run in the shell: vsum 1000, vmax 400', 'column gamma: 4 numbers' in o and '[1000]' in o and '[400]' in o and len(sh.jobs) == 2 and 'BATCH END' in o)
o = do(sh, buf, 'clear; import %s %s column 1 headings no' % (bat, nohead)); check('v48 import batch: a file without headings, first column 5 7 9 (headings found by the first value), vsum 21', 'column C1: 3 numbers' in o and '[21]' in o)
o = do(sh, buf, 'clear; import %s %s row y dry' % (bat, rowsf)); check('v48 import batch: row y of a rows file: 4 5 6', 'row y: 3 numbers' in o and 'add vsum 4 5 6' in o)
tx = wr('text.dat', 'abcd'); o = do(sh, buf, 'import %s %s bytes dry' % (bat, tx)); check('v48 import batch: bytes of a text file become 32-bit words, least significant byte first (abcd = 1684234849)', '1 numbers' in o and 'add vsum 1684234849' in o)
o = do(sh, buf, 'import %s %s column nosuch dry' % (bat, csv)); check('v48 import batch: an unknown column is an error naming the columns', 'not in the file' in o and 'alpha, beta, gamma' in o)
fl = wr('floats.csv', 'a\n1.5\n2\n'); o = do(sh, buf, 'import %s %s column a dry' % (bat, fl)); check('v48 import batch: a number that is not whole is an error naming the value and the way out', 'value 1 is 1.5' in o and 'to_words' in o)
nb = wr('nodata.score', 'add vsum 1 2\n'); o = do(sh, buf, 'import %s %s column 1 dry' % (nb, csv)); check('v48 import batch: a batch with no {data} is refused', 'no {data}' in o)
o = do(sh, buf, 'import %s %s dry' % (bat, csv)); check('v48 import batch: no column / row / bytes is an error', 'which series' in o)
o = do(sh, buf, 'import'); check('v48 import with nothing: usage', 'usage: import' in o)
o = do(sh, buf, 'import /nonexistent.score %s column 1' % csv); check('v48 import: a missing batch file is an error, not a crash', 'cannot read' in o)
# a recipe with a commands output: one `add vsum` line per row of the file
rc = {'format': 'import_recipe_v1', 'name': 'sumrows_t', 'input': {'layout': 'columns', 'headings': True}, 'actions': {'Same': {'do': [['fadd', 0]]}},
      'steps': [{'from': ['alpha'], 'action': 'Same', 'result': ['x']}, {'from': ['beta'], 'action': 'Same', 'result': ['y']}],
      'output': {'kind': 'commands', 'columns': ['x', 'y'], 'template': 'add vsum {x:.0f} {y:.0f}'}}
rp = wr('sumrows_t.json', json.dumps(rc))
o = do(sh, buf, 'clear; import %s %s' % (rp, csv)); check('v48 import recipe, commands output: a listing of 4 lines, nothing run', '4 command lines' in o and 'add vsum 1 10' in o and 'nothing is run' in o and len(sh.jobs) == 0)
sv = os.path.join(dd, 'out.score'); o = do(sh, buf, 'import %s %s save %s' % (rp, csv, sv)); check('v48 import recipe: save writes the listing as a batch file', os.path.exists(sv) and open(sv).read().split('\n')[0] == 'add vsum 1 10' and 'saved' in o)
o = do(sh, buf, 'import %s %s run' % (rp, csv)); check('v48 import recipe: run runs the listing as a batch, 4 jobs added, answers 11 22 33 44', len(sh.jobs) == 4 and '[44]' in o and 'BATCH END' in o)
o = do(sh, buf, 'import %s %s bogus' % (rp, csv)); check('v48 import recipe: an unknown option is an error', 'unknown option' in o)
o = do(sh, buf, 'import nosuch_recipe.json %s' % csv); check('v48 import recipe: a missing recipe is an error saying where it looked', 'no recipe' in o and 'recipes/' in o)
# a saved recipe by its name in recipes/, on a folder of generated scans: the PXRD recipe gives mixtures
sd2 = os.path.join(dd, 'scans'); os.makedirs(sd2)
x = np.linspace(4.0, 21.52, 2201)
for k in range(3):
    y = 400 + 3000 * np.exp(-((x - 8 - k) / 0.3) ** 2) + 500 * np.exp(-((x - 15) / 0.2) ** 2)
    open(os.path.join(sd2, 'S%d.xy' % k), 'w').write('\n'.join('%.5f %.1f' % (a, b) for a, b in zip(x, y)) + '\n')
open(os.path.join(sd2, 'short.xy'), 'w').write('\n'.join('%.5f %.1f' % (a, 400.0) for a in np.linspace(4.0, 9.0, 600)) + '\n')
o = do(sh, buf, 'import pxrd_4_21_v1 %s preview save %s' % (sd2, os.path.join(dd, 'mix.npz'))); z = np.load(os.path.join(dd, 'mix.npz')) if os.path.exists(os.path.join(dd, 'mix.npz')) else None
check('v48 import recipe by its name in recipes/: 3 scans read, the short one left out and named, 3 mixtures of 64 points, saved', '3 files read, 1 left out' in o and 'short.xy' in o and '3 mixtures of 64 points' in o and z is not None and z['pos'].shape == (3, 64))
o = do(sh, buf, 'import pxrd_4_21_v1 %s run' % sd2); check('v48 import recipe: `run` on a mixture output is refused', 'output is commands' in o or 'is for a recipe whose output is commands' in o)
o = do(sh, buf, 'help import'); check('v48 help import shows both forms', 'import RECIPE SOURCE' in o and 'BATCH.score' in o and '{data}' in o)
o = do(sh, buf, 'version'); check('v49 version says v49', 'v49' in o)
check('v48 Tab completion offers import and its options', 'import' in S.completions(sh, '') and 'column' in S.completions(sh, 'import a b '))

# ---- v49 (ledger #1908): the wrong-window hint, the user's SCORE_JTAG_K kept, auto with waves, import naming a missing file
import re as _re
check('v49 window_hint: "not an S-Core build" gets the j<N> hint', 'j<N>' in S.window_hint("AssertionError: not an S-Core build: b'\\x0f\\x00'") and 'SCORE_JTAG_K' in S.window_hint('x'.join(['window of 128 bytes (more than 32)'])))
check('v49 window_hint: an unrelated error gets none', S.window_hint('no device found') == '' and S.window_hint('') == '')
_old = os.environ.get('SCORE_JTAG_K'); S._JK_OWN[0] = False
os.environ['SCORE_JTAG_K'] = '128'; S._window_env(None)
check('v49: no build chosen: a SCORE_JTAG_K the user set stays (v48 removed it)', os.environ.get('SCORE_JTAG_K') == '128')
S._window_env({'name': 'ht4s8u32n2i1024'}); check('v49: a build with the default window removes it again', 'SCORE_JTAG_K' not in os.environ)
S._window_env({'name': 'ht4s8u32n2i1024d8192j128'}); check('v49: a j128 build sets it to 128', os.environ.get('SCORE_JTAG_K') == '128' and S._JK_OWN[0])
S._window_env(None); check('v49: after the shell set it itself, no build removes it (as before)', 'SCORE_JTAG_K' not in os.environ)
if _old is None: os.environ.pop('SCORE_JTAG_K', None)
else: os.environ['SCORE_JTAG_K'] = _old
S._JK_OWN[0] = False
shw, bw = fresh(); shw._card_err = "AssertionError: not an S-Core build: b'\\x0f\\x00\\x00\\\\'"
check('v49: a failed card read with the wrong-window shape says what to do', 'use BUILD' in shw._unread_reason() and 'j<N>' in shw._unread_reason())
check('v49 wave_text: lw auto is explained, any other message stays', 'explicit width' in S.wave_text('job 0 does not fit on the loaded build even on its own (a job has lw "auto": resolve it first)') and S.wave_text('some other') == 'some other')
sha, ba = fresh()
o = do(sha, ba, 'set blocks 1; set imem 128; set dsh 256; set unit-lw 3; set slices 8; addbig vsum seq 1 900 1 lw=auto; waves')
check('v49: a design that needs waves with lw=auto jobs says so and how to go on (v48 said it did not fit)', 'cannot choose a width' in o and 'does not fit on the loaded build' not in o)
shi, bi = fresh()
o = do(shi, bi, 'import batches/import_sum_v1.score /nonexistent_data.csv column v dry'); check('v49 import: a missing data file is named', 'cannot read /nonexistent_data.csv: no such file or folder' in o and 'Errno' not in o)

print('FAILED %d' % bad if bad else 'ALL PASSED'); sys.exit(1 if bad else 0)
