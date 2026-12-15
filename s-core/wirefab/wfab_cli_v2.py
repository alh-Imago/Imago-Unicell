#!/usr/bin/env python3
"""wfab_cli_v2.py (ledger #2016): wfab_cli_v1.py (left as it is, imported) plus the GENERAL grid: a design is a WORD MAP, one letter per cell, optionally with a LOCK MAP, one digit per cell.
  kinds (letters):  W plain wire cell | S wire + source | K wire + sink | I wire + source + sink (no core) | C core only | F full cell (core + source + sink)
  lock map (digits): 1 = the card cell (one lock per bank) | 2 = two lock slots in bank A, one in bank B (2+1) | 3 = 2+2.   `locks=2,1` gives every cell the same.
New commands:  presets (the premade designs) | map (draw a word map, count the kinds, size it) | plan general kinds=... | build general | test (a general build) | design (a general build)
Premade designs (`presets`): mult5x4, mult5x4-2+1 (the multiplier grids of the card runs #2001, #2009), plug16x4, plug16x4-mixed (the plugboards of #2013, #2015), and plugboard pins=N h=H (any size up to 64 cells).
The sizes of `map`/`plan` are SUMS of cell sizes (yosys, before place and route; rtl/rtl_sizes_kinds_v1.txt); the builds so far came out within about 15 % of the sum (a plugboard sum 13,928 against 12,031 built). The generator is tang/gen_grid_v7.py, the build tang/build_wfgrid_v4.sh.
Everything else (target, plan mult, build mult, builds, load, id, selftest of v1) is wfab_cli_v1.py unchanged."""
import os, sys, re, json, time, shlex, shutil, subprocess, datetime, tempfile, glob
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import wfab_cli_v1 as v1
from wfab_cli_v1 import CliError, parse_args, load_targets, get_target, store_dir, budget, verdict, tools_missing, git_state, parse_usage, read_builds, find_build, detect_port
TANG = v1.TANG; HELP_FILE = os.path.join(HERE, 'wfab_help_v2.txt')
MAX_CELLS = 64                         # the grid top's RAM map (script 0x00-0x3F, tables 0x40+cell, sources 0x80+cell, config 0xC0) and the generator
KINDS = {'W': 'plain wire cell', 'S': 'wire + source', 'K': 'wire + sink', 'I': 'wire + source + sink (no core)', 'C': 'core only', 'F': 'full cell (core + source + sink)'}
LOCKS = {'1': (1, 1), '2': (2, 1), '3': (2, 2)}
SIZE = {'1': {'W': 177, 'S': 346, 'K': 333, 'I': 424, 'C': 451, 'F': 665},       # LUT4 per cell, yosys synth_gowin before place and route
        '2': {'W': 271, 'S': 400, 'K': 389, 'I': 468, 'C': 512, 'F': 738},
        '3': {'W': 332, 'S': 457, 'K': 455, 'I': 544, 'F': 806}}                   # 2+2: core-only not measured (counted as 2+1)

def plug_word(n, h):
    """plugboard: n sources on the top row (cells 0, 2 .. 2n-2), n sinks on the bottom row (cells (h-1)*2n+1, +3 ..), plain wire cells between"""
    W = 2 * n; ins = {2 * i for i in range(n)}; outs = {(h - 1) * W + 2 * j + 1 for j in range(n)}
    return ''.join('S' if c in ins else 'K' if c in outs else 'W' for c in range(W * h))

M24 = '1112222222222211111112121212121111111111112111111111222221221111'
PRESETS = {
    'mult5x4': dict(w=5, h=4, kinds='W' + 'F' * 18 + 'W', watch=40, killable=True, locks=(1, 1), lockmap=None, test='mult', name='wfgrid5x4kw',
                    desc='5 x 4 grid for the 8-bit multiplier with the data watch and the kill hardware (dead-cell tests), the card cell', measured='12,125 LUT4 (58 %), 72 MHz; card #2001 (selftest and --preload)'),
    'mult5x4-2+1': dict(w=5, h=4, kinds='W' + 'F' * 18 + 'W', watch=40, killable=True, locks=(2, 1), lockmap=None, test='mult', name='wfgrid5x4kwL21',
                        desc='the same with 2+1 lock slots in every cell', measured='13,797 LUT4 (66 %), 79 MHz; card #2009 (selftest 307 products PASS)'),
    'plug16x4': dict(w=16, h=4, kinds=plug_word(8, 4), watch=40, killable=False, locks=(1, 1), lockmap=None, test='plug', name='wfplug16x4',
                     desc='plugboard 16 x 4: 8 source-only cells on the top row, 8 sink-only cells on the bottom row, 48 plain wire cells, the card cell', measured='12,031 LUT4 (58 %), 100 to 112 MHz; card #2013 (64 of 64 routes, 8 at once 6 of 10)'),
    'plug16x4-mixed': dict(w=16, h=4, kinds=plug_word(8, 4), watch=40, killable=False, locks=(1, 1), lockmap=M24, test='plug', name='wfplug16x4M24',
                           desc='the same plugboard with 2+1 lock slots in the 24 busiest cells (lock map from the heat map, wfplug_heat_v1.py)', measured='14,502 LUT4 (69 %), 98 to 101 MHz; card #2015 (8 at once 8 of 10)'),
}

def spec_from(pos, kv, fl):
    """resolve preset= / kinds= / lockmap= / locks= / w= / h= / watch= / killable into one spec dict"""
    p = {}
    pn = kv.get('preset') or next((x for x in pos if x in PRESETS or x == 'plugboard'), None)
    if pn == 'plugboard':
        n = int(kv.get('pins', 8)); h = int(kv.get('h', 4))
        if not 2 <= n <= 16 or h < 2 or 2 * n * h > MAX_CELLS: raise CliError('plugboard pins=N h=H: N from 2 to 16, H at least 2, at most %d cells (2 x N x H)' % MAX_CELLS)
        p = dict(w=2 * n, h=h, kinds=plug_word(n, h), watch=40, killable=False, locks=(1, 1), lockmap=None, test='plug', name='wfplug%dx%d' % (2 * n, h), desc='plugboard %d x %d, %d in and %d out' % (2 * n, h, n, n), measured=None)
    elif pn:
        if pn not in PRESETS: raise CliError('no preset %r (presets lists them)' % pn)
        p = dict(PRESETS[pn])
    p['preset'] = pn
    for k in ('w', 'h', 'watch'):
        if k in kv: p[k] = int(kv[k])
    if 'kinds' in kv: p['kinds'] = kv['kinds'].upper(); p['test'] = None; p['measured'] = None
    if 'locks' in kv:
        m = re.match(r'^([123]),([123])$', kv['locks'])
        if not m: raise CliError('locks=A,B with A and B from 1 to 3 (slots in the bank A and bank B unit)')
        p['locks'] = (int(m.group(1)), int(m.group(2))); p['lockmap'] = None; p['measured'] = None
    if 'lockmap' in kv: p['lockmap'] = kv['lockmap']; p['measured'] = None
    if 'killable' in pos or 'killable' in kv: p['killable'] = True
    if 'kinds' not in p: raise CliError('give a word map kinds=LETTERS (w= h= to size it) or preset=NAME (presets lists them)')
    p.setdefault('w', None); p.setdefault('h', None); p.setdefault('watch', 40); p.setdefault('killable', False); p.setdefault('locks', (1, 1)); p.setdefault('lockmap', None); p.setdefault('test', None); p.setdefault('measured', None)
    n = len(p['kinds'])
    if p['w'] is None and p['h'] is None: raise CliError('give w= and h= with kinds= (the word has %d letters)' % n)
    if p['w'] is None: p['w'] = n // p['h']
    if p['h'] is None: p['h'] = n // p['w']
    validate(p); return p

def validate(p):
    n = p['w'] * p['h']
    if p['w'] < 1 or p['h'] < 1 or n > MAX_CELLS: raise CliError('the grid is %d x %d = %d cells; 1 to %d cells (the RAM map of the grid top)' % (p['w'], p['h'], n, MAX_CELLS))
    if len(p['kinds']) != n: raise CliError('the word has %d letters but %d x %d = %d cells' % (len(p['kinds']), p['w'], p['h'], n))
    bad = sorted(set(p['kinds']) - set(KINDS))
    if bad: raise CliError('unknown kind letter(s) %s (kinds: %s)' % (''.join(bad), ' '.join('%s = %s' % (k, v) for k, v in KINDS.items())))
    if p['lockmap'] is not None:
        if len(p['lockmap']) != n or set(p['lockmap']) - set(LOCKS): raise CliError('lockmap: one digit 1, 2 or 3 per cell (%d digits)' % n)
    if p['killable'] and p['w'] * p['h'] > 32: raise CliError('killable (the dead-cell hardware) is for grids up to 32 cells')
    if not 'S' in p['kinds'] + 'F' + 'I' and False: pass

def lock_digit(p, c):
    if p['lockmap']: return p['lockmap'][c]
    return {(1, 1): '1', (2, 1): '2', (2, 2): '3'}.get(tuple(p['locks']), None) or '?'

def estimate(p):
    tot = 0; guess = set(); cnt = {}
    for c, k in enumerate(p['kinds']):
        d = lock_digit(p, c)
        if d == '?': raise CliError('locks=%d,%d has no size table (use 1,1  2,1  2,2 or a lockmap)' % tuple(p['locks']))
        if k not in SIZE[d]: guess.add('%s at %s' % (k, {'1': '1+1', '2': '2+1', '3': '2+2'}[d])); d = '2'
        tot += SIZE[d][k]; cnt[k] = cnt.get(k, 0) + 1
    return tot, cnt, guess

def draw(p, say):
    W, H = p['w'], p['h']; k = p['kinds']
    say('  word map (row 0 at the top, each row shifted half a cell to the right of the one above, the hex layout):')
    for r in range(H): say('    ' + ' ' * r + ' '.join(k[r * W:(r + 1) * W]))
    if p['lockmap'] and set(p['lockmap']) != {'1'}:
        say('  lock map (1 = card cell, 2 = 2+1, 3 = 2+2):')
        for r in range(H): say('    ' + ' ' * r + ' '.join(p['lockmap'][r * W:(r + 1) * W]))

def describe(p, say, t=None, tk=None):
    tg = load_targets(); tk, t = get_target({}, tg); l, cnt, guess = estimate(p); W, H = p['w'], p['h']
    ls = 'lock map %s' % ('(mixed)' if p['lockmap'] and len(set(p['lockmap'])) > 1 else '(all %s)' % {'1': '1+1', '2': '2+1', '3': '2+2'}[lock_digit(p, 0)]) if p['lockmap'] else 'lock slots %d+%d in every cell' % tuple(p['locks'])
    say('%d x %d = %d cells: %s; %s; data watch %d%s' % (W, H, W * H, ', '.join('%d %s' % (v, k) for k, v in sorted(cnt.items())), ls, p['watch'], ', dead-cell (kill) hardware' if p['killable'] else ''))
    draw(p, say)
    say('  about %d %s = %.1f %% of the %s [sum of cell sizes, NOT built; the builds so far were within about 15 %% of the sum]' % (l, t['lut_kind'], 100.0 * l / t['luts'], t['name'])); say('  ' + verdict(l, t) + ('; routing gets hard above about 70 %' if l > 0.70 * t['luts'] else ''))
    if p.get('killable'): say('  BUILT IN, a test feature: the dead-cell (kill) hardware, serial commands K and Z: about %d LUT4 (%.0f %%) on 20 full cells, roughly 38 LUT4 a cell (tang/feature_sizes_results_v1.txt). It is in the measured (placed) sizes of builds made with `killable`, not in the sum of cell sizes above; a later build without it will be smaller.' % (38 * W * H, 100.0 * 38 * W * H / t['luts']))
    if p['watch']: say('  BUILT IN: the data watch (stall detector, %d clocks): about 0 LUT4 and 11 FF, so it costs next to nothing; removing it would not change the size.' % p['watch'])
    if guess: say('  no size measured for %s: counted at the 2+1 size' % ', '.join(sorted(guess)))
    if p.get('measured'): say('  measured: ' + p['measured'])
    return l

def c_presets(a, say):
    say('premade designs (name: what it is; measured size; the card runs that tested it):')
    for k, p in PRESETS.items(): say('  %-16s %d x %d  %s' % (k, p['w'], p['h'], p['desc'])); say('  %-16s %s' % ('', p['measured']))
    say('  %-16s any plugboard: preset=plugboard pins=N h=H (N inputs on the top row, N outputs on the bottom row, 2N x H cells, at most %d); e.g. `map plugboard pins=4 h=6`' % ('plugboard', MAX_CELLS))
    say('use:  map NAME | plan general NAME | build general NAME [seed=N] [name=..]   -   or your own word map:  build general kinds=LETTERS w=W h=H [lockmap=DIGITS | locks=2,1] [watch=40] [killable]')
    say('kinds: ' + '; '.join('%s = %s' % kv for kv in KINDS.items()))

def c_map(a, say):
    pos, kv, fl = parse_args(a)
    if not pos and 'kinds' not in kv: raise CliError('usage: map NAME   |   map kinds=LETTERS w=W h=H [lockmap=DIGITS | locks=2,1]     (presets lists the premade designs)')
    describe(spec_from([x for x in pos if x != 'map'], kv, fl), say)

def c_plan(a, say):
    pos, kv, fl = parse_args(a)
    if pos and pos[0] == 'general' and ('kinds' in kv or 'preset' in kv or any(x in PRESETS or x == 'plugboard' for x in pos[1:])): return describe(spec_from(pos[1:], kv, fl), say)
    return v1.c_plan(a, say)

def c_build(a, say):
    pos, kv, fl = parse_args(a)
    if pos and pos[0] == 'ram': return c_build_ram(pos, kv, fl, say)
    if not pos or pos[0] != 'general': return v1.c_build(a, say)
    p = spec_from(pos[1:], kv, fl); tg = load_targets(); tk, t = get_target(kv, tg)
    if tk != 'tang_nano_20k': raise CliError('the open flow builds for the Tang Nano 20K only')
    dname = kv.get('name') or p.get('name') or 'wfgrid%dx%d' % (p['w'], p['h'])
    if not (0 < len(dname) <= 16 and all(32 <= ord(ch) < 127 for ch in dname)): raise CliError('name= is 1 to 16 printable ASCII characters (it is stored in the design)')
    date = kv.get('date') or datetime.date.today().strftime('%Y%m%d')
    if not re.match(r'^20\d{6}$', date): raise CliError('date=YYYYMMDD')
    boot = None
    if kv.get('boot'):
        cand = [(pth, mm) for pth, mm in read_plans(store_dir(kv)) if mm['name'] == kv['boot'] and mm['kind'] == 'program' and (mm['w'], mm['h'], mm['kinds']) == (p['w'], p['h'], p['kinds'])]
        if not cand: raise CliError('boot=%s: no program plan of that name made on a grid with this word map (preload it on a build with the same w, h and kinds first)' % kv['boot'])
        pth, mm = cand[0]; dm = [b for b in (find_build(mm['build'], kv),)][0][1]
        if (list(dm['locks']), dm.get('lockmap')) != (list(p['locks']), p['lockmap']): raise CliError('boot=%s was checked on a grid with other lock slots; preload it on one with the same locks/lockmap' % kv['boot'])
        pp = build_program('program', mm['params'], mm['w'], mm['h'], mm['kinds']); boot = {'words': plan_words('program', pp), 'expect': pp.expect(0, 0), 'plan': mm['name']}
        say('  BUILT IN for this build: the boot logic (a ROM of the plan words and a start-up state machine), about 70 LUT4 plus a few for each RAM word (+102 LUT4 for the 11 words of add3 on 4 x 3); a design without it is smaller.')
        say('  boot plan %s: %d RAM words are written at power-up, the run starts by itself, LED3 lights when the sink word is 0x%x' % (mm['name'], len(boot['words']), boot['expect']))
    store = store_dir(kv); shape = 'wfg%dx%d' % (p['w'], p['h']) if not p['preset'] else p['preset'].replace('+', 'p'); full = '%s_%s' % (shape, date); k = 2
    while os.path.exists(os.path.join(store, full)): full = '%s_%s_%d' % (shape, date, k); k += 1
    miss = tools_missing()
    say('build %s: general grid %d x %d, design name %r, date %s, target %s' % (full, p['w'], p['h'], dname, date, t['name']))
    l = describe(p, say)
    if miss: raise CliError('missing tools: %s (the open flow needs yosys, nextpnr-himbaechel-gowin and gowin_pack from apycula)' % ', '.join(miss))
    if l > budget(t) and 'force' not in fl: raise CliError('the sum of cell sizes is over the working target; add `force` to build it anyway (the sum overshoots the builds so far by up to 15 %%, so a design just over may still fit; a full 2+1 plugboard, 19,320 by the sum, was 18,740 built and would not place)')
    d = os.path.join(store, full); os.makedirs(d)
    if boot: json.dump(boot, open(os.path.join(d, 'boot.json'), 'w'))
    cmd = [sys.executable, os.path.join(TANG, 'gen_grid_v8.py' if boot else 'gen_grid_v7.py'), '--out', d, '--w', str(p['w']), '--h', str(p['h']), '--kinds', p['kinds'], '--watch', str(p['watch']), '--name', dname, '--date', date]
    if p['killable']: cmd.append('--killable')
    if boot: cmd += ['--boot', os.path.join(d, 'boot.json')]
    if p['lockmap']: cmd += ['--lockmap', p['lockmap']]
    elif tuple(p['locks']) != (1, 1): cmd += ['--locks', '%d,%d' % tuple(p['locks'])]
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode: shutil.rmtree(d); raise CliError('generator failed: ' + (r.stderr.strip().splitlines() or ['?'])[-1])
    say('  generated: %s' % d); sim = None
    if 'sim' in fl:
        if not shutil.which('iverilog'): shutil.rmtree(d); raise CliError('`sim` needs iverilog')
        say('  simulating (RTL, single routes from every source to its nearest and farthest sink, at most 8 sources; about 4 seconds for 12 cells, 2 minutes for 64) ...')
        sc = [sys.executable, os.path.join(TANG, 'wfgrid_smoke_v1.py'), '--kinds', p['kinds'], '--w', str(p['w']), '--h', str(p['h']), '--watch', str(p['watch'])] + (['--lockmap', p['lockmap']] if p['lockmap'] else ['--locks', '%d,%d' % tuple(p['locks'])])
        sr = subprocess.run(sc, capture_output=True, text=True, cwd=TANG); out = sr.stdout + sr.stderr; open(os.path.join(d, 'sim_smoke.txt'), 'w').write(out)
        m_ = re.search(r'SMOKE RESULT (PASS|FAIL|SKIP)(?: runs=(\d+) bad=(\d+))?', out); sim = {'result': m_.group(1) if m_ else 'NO RESULT', 'runs': int(m_.group(2) or 0) if m_ else 0, 'bad': int(m_.group(3) or 0) if m_ else None}
        say('  simulation: %s%s' % (sim['result'], (' (%d routes, %d wrong)' % (sim['runs'], sim['bad'])) if sim['runs'] else ' (no source or no sink cell in this word map)' if sim['result'] == 'SKIP' else ' (see %s)' % os.path.join(d, 'sim_smoke.txt')))
        if sim['result'] not in ('PASS', 'SKIP'): raise CliError('the simulation did not pass (see %s); nothing built' % os.path.join(d, 'sim_smoke.txt'))
    else: say('  not simulated in this run (add `sim`)')
    say('  building (yosys, nextpnr, gowin_pack; ten minutes or more for a grid of 64 cells) ...')
    seed = kv.get('seed', '1'); b = subprocess.run(['sh', os.path.join(TANG, 'build_wfgrid_v4.sh'), d, seed], capture_output=True, text=True)
    open(os.path.join(d, 'build_log.txt'), 'w').write(b.stdout + '\n' + b.stderr)
    usage_path = os.path.join(d, 'wfgrid.usage.txt'); fs = os.path.join(d, 'wfgrid.fs'); use = parse_usage(usage_path) if os.path.exists(usage_path) else {}
    c, dirty = git_state()
    man = {'format': 1, 'build': full, 'design_name': dname, 'note': kv.get('note', ''), 'date': date, 'type': 'general', 'bits': 0, 'cells': p['w'] * p['h'], 'NB': 0, 'target': tk, 'seed': int(seed), 'preset': p['preset'],
           'w': p['w'], 'h': p['h'], 'kinds': p['kinds'], 'lockmap': p['lockmap'], 'locks': list(p['locks']), 'watch': p['watch'], 'killable': p['killable'], 'test': p['test'], 'generator': 'tang/gen_grid_v8.py' if boot else 'tang/gen_grid_v7.py', 'boot': (kv.get('boot') if boot else None), 'cell_module': 'wf_mut2_v10 / wf_mut2_v11',
           'software_commit': c, 'software_modified': dirty, 'predicted_luts': l, 'prediction': 'sum of cell sizes', 'simulated': sim, 'usage': use, 'bitstream': (full + '.fs') if os.path.exists(fs) else None, 'layout': [], 'headers': [], 'serial': {}, 'card_tests': []}
    if os.path.exists(fs): shutil.move(fs, os.path.join(d, full + '.fs'))
    json.dump(man, open(os.path.join(d, full + '.build.json'), 'w'), indent=1)
    if not man['bitstream']:
        why = [x for x in (b.stdout + b.stderr).splitlines() if 'ERROR' in x or 'failed' in x]
        raise CliError('the build did not produce a bitstream (%s); the log is %s' % (why[-1] if why else 'see the log', os.path.join(d, 'build_log.txt')))
    lu = use.get('LUT4', {}); say('  done: %d LUT4 of %d = %d %% (the sum said %d), Fmax %.1f MHz (%s at %.0f MHz)' % (lu.get('used', 0), lu.get('of', 0), lu.get('pct', 0), l, use.get('fmax_mhz', 0), 'PASS' if use.get('timing_met') else 'FAIL', use.get('clock_mhz', 27)))
    say('  bitstream %s' % os.path.join(d, full + '.fs')); say('  `load %s` puts it on the card, `test %s` loads it and runs the card test (%s)' % (full, full, {'mult': 'the multiplier test', 'plug': 'the plugboard test'}.get(p['test'], 'none for a word map of your own: `id` reads the design name back')))

def c_design(a, say):
    pos, kv, fl = parse_args(a)
    if pos:
        d, m = find_build(pos[0], kv)
        if m.get('type') == 'general' and '--json' not in fl:
            p = dict(w=m['w'], h=m['h'], kinds=m['kinds'], lockmap=m['lockmap'], locks=m['locks'], watch=m['watch'], killable=m['killable'], measured=None)
            say('%s   design name %r, date %s, general grid, target %s%s' % (m['build'], m['design_name'], m['date'], m['target'], (', preset ' + m['preset']) if m.get('preset') else '')); describe(p, say)
            u = m.get('usage', {}).get('LUT4')
            if u: say('  placed and routed: %d LUT4 (%d %%), Fmax %.1f MHz; software %s%s' % (u['used'], u['pct'], m['usage'].get('fmax_mhz', 0), m['software_commit'], ' + local changes' if m['software_modified'] else ''))
            return
    return v1.c_design(a, say)

def run_general_host(m, port, flags):
    if 'sim' in flags:
        if m.get('test') != 'plug': raise CliError('`sim` (the RTL simulation instead of the card) is for the plugboard designs; the multiplier grids have their own simulation tests (wfgrid_sim_v*.py)')
        n = m['kinds'].count('S'); args = [sys.executable, os.path.join(TANG, 'wfgrid_plug_host_v1.py'), '--sim', '--n', str(n), '--w', str(m['w']), '--h', str(m['h'])]
        args += ['--lockmap', m['lockmap']] if m['lockmap'] else ['--locks', '%d,%d' % tuple(m['locks'])]
        r = subprocess.run(args, capture_output=True, text=True, cwd=TANG); return 'plugboard test on the RTL simulation of this grid (no card)', r.returncode, r.stdout + r.stderr
    if m.get('test') == 'mult':
        args = [sys.executable, os.path.join(TANG, 'wfgrid_host_v3.py'), port] + (['--preload'] if 'preload' in flags else []); what = 'multiplier test (selftest products%s)' % (' and the dead-cell matrix' if 'preload' in flags else '')
    elif m.get('test') == 'plug':
        n = m['kinds'].count('S')
        if m['kinds'] != plug_word(n, m['h']): raise CliError('the plugboard test expects sources on the top row and sinks on the bottom row as `preset=plugboard` makes them')
        args = [sys.executable, os.path.join(TANG, 'wfgrid_plug_host_v1.py'), port, '--n', str(n), '--w', str(m['w']), '--h', str(m['h'])]; what = 'plugboard test (every route alone, then several at once)'
    else: raise CliError('no card test for a word map of your own (`id` reads the design name back); the presets have one')
    r = subprocess.run(args, capture_output=True, text=True, cwd=TANG); return what, r.returncode, r.stdout + r.stderr

def boot_check(card, words, say):
    """read back every word a boot build wrote into its RAM and compare with the plan; returns (right, wrong)"""
    bad = [(ad, da, card.r(ad)) for ad, da in words]; bad = [(ad, da, got) for ad, da, got in bad if got != da]
    for ad, da, got in bad[:6]: say('  RAM word %02x: expected %08x, read %08x' % (ad, da, got))
    return len(words) - len(bad), len(bad)

def c_test_boot(pos, kv, fl, a, d, m, say):
    plans = [mm for pth, mm in read_plans(store_dir(kv)) if mm['name'] == m['boot'] and mm['w'] == m['w'] and mm['h'] == m['h'] and mm['kinds'] == m['kinds']]
    if not plans: raise CliError('the plan %s this build boots from is not in the store' % m['boot'])
    pp = build_program('program', plans[0]['params'], m['w'], m['h'], m['kinds']); words = [tuple(x) for x in plan_words('program', pp)]; expect = pp.expect(0, 0)
    v1.c_load(a, say); time.sleep(6); port = detect_port(kv)
    if not port: raise CliError('no serial port found (give port=/dev/ttyUSBn)')
    sys.path.insert(0, TANG); import wfgrid_host_v1 as h1, wfgrid_host_v3 as h3
    card = h3.Card(h1.Port(port)); ident = card.ident()
    if ident is None: raise CliError('the card does not answer the id (not recorded as a test result): check the port and the load')
    good, bad = boot_check(card, words, say)
    say('serial port %s; boot build %s: %d of %d RAM words are as the plan %s says (written by the card itself at power-up, nothing sent from here)' % (port, m['build'], good, len(words), m['boot']))
    say('LOOK AT THE CARD: LED3 lit = the boot run locked, finished and gave the expected sink word 0x%x; LED3 dark = it did not. LED2 lit = an error was seen. LED0 flashing = alive.' % expect)
    res = 'PASS' if bad == 0 else 'FAIL'
    n = len(m['card_tests']) + 1; m['card_tests'].append({'date': datetime.date.today().strftime('%Y%m%d'), 'time': time.strftime('%H:%M'), 'result': res, 'port': port, 'note': 'RAM words read back; the LED3 result is for the person to read'})
    json.dump(m, open(os.path.join(d, m['build'] + '.build.json'), 'w'), indent=1); say('recorded: %s (the RAM words; the LED is yours to read)' % res)

def c_test(a, say):
    pos, kv, fl = parse_args(a)
    if not pos: return v1.c_test(a, say)
    d, m = find_build(pos[0], kv)
    if m.get('type') == 'general' and m.get('boot'): return c_test_boot(pos, kv, fl, a, d, m, say)
    if m.get('type') == 'ram': return c_test_ram(pos, kv, fl, a, d, m, say)
    if m.get('type') != 'general': return v1.c_test(a, say)
    if 'sim' in a:
        what, rc, out = run_general_host(m, None, {'sim'}); say(what); say(out.strip()); return
    v1.c_load(a, say); time.sleep(6); port = detect_port(kv)
    if not port: raise CliError('no serial port found (give port=/dev/ttyUSBn)')
    what, rc, out = run_general_host(m, port, set(pos[1:]) | set(a))
    if 'does not answer' in out or ('Traceback' in out and 'AssertionError' in out):
        say('the card did not answer the first time (serial port not ready?); waiting 8 s and trying once more ...'); time.sleep(8); port = detect_port(kv); what, rc, out = run_general_host(m, port, set(pos[1:]) | set(a))
    if 'does not answer' in out or ('Traceback' in out and 'AssertionError' in out):
        say(out.strip()); raise CliError('the card does not answer (not recorded as a test result). Check the port (port=/dev/ttyUSBn: the Tang shows two, the second is the UART), that the load worked, and try `id`; or run by hand: sh tang/run_wfplug_v1.sh <folder holding wfgrid.fs>')
    say('serial port %s; %s' % (port, what)); say(out.strip())
    if m['test'] == 'mult': res = 'PASS' if 'RESULT: PASS' in out else 'FAIL'
    else:
        ma = re.search(r'^A .*?: (\d+) of (\d+) lock', out, re.M); res = 'PASS' if rc == 0 and ma and ma.group(1) == ma.group(2) else 'FAIL'
    n = len(m['card_tests']) + 1; m['card_tests'].append({'date': datetime.date.today().strftime('%Y%m%d'), 'time': time.strftime('%H:%M'), 'result': res, 'port': port})
    open(os.path.join(d, 'card_test_%s_%d.txt' % (m['card_tests'][-1]['date'], n)), 'w').write(out); json.dump(m, open(os.path.join(d, m['build'] + '.build.json'), 'w'), indent=1); say('recorded: %s on the card' % res)


# ---- plans (item 9, ledger #2021): a PLAN is a program placed on one build's grid, kept in <build folder>/plans/NAME.plan.json ----
def plans_dir(d): return os.path.join(d, 'plans')
def read_plans(store):
    out = []
    for pth in sorted(glob.glob(os.path.join(store, '*', 'plans', '*.plan.json'))):
        try: out.append((pth, json.load(open(pth))))
        except (OSError, ValueError): pass
    return out
def build_program(kind, params, w, h, kinds):
    """a program object (wfgrid_prog_v2 / wfgrid_plug_host_v1) for a plan; raises CliError when it does not fit the grid"""
    sys.path.insert(0, TANG)
    if kind == 'mult':
        import wfgrid_prog_v2 as pv2
        try: return pv2.PlacedMult(params['bits'], w, h, params.get('s', 0), params.get('dq', 0), params.get('dr', 0), kinds, scale=params.get('scale', 1))
        except (ValueError, AssertionError) as e: raise CliError('the multiplier does not fit this grid: %s' % e)
    if kind == 'routes':
        from wfgrid_plug_host_v1 import PlugProg
        rs = params['routes']; srcs = {a for a, b in rs}
        for a, b in rs:
            if not (0 <= a < w * h and 0 <= b < w * h): raise CliError('route %d>%d: no such cell on this %d x %d grid' % (a, b, w, h))
            if kinds[a] not in 'SIF': raise CliError('route %d>%d: cell %d is kind %s, it has no source' % (a, b, a, kinds[a]))
            if kinds[b] not in 'KIF': raise CliError('route %d>%d: cell %d is kind %s, it has no sink' % (a, b, b, kinds[b]))
        return PlugProg(w * h, srcs, [[(a, b) for a, b in rs]])
    if kind == 'program':
        import wfprog_v3, wfplace_v1
        prog = wfprog_v3.Program(params['text']); bad = wfplace_v1.fits(prog, params['place'], params['sink_cell'], kinds)
        if bad: raise CliError('the program does not fit this grid: ' + bad)
        return wfprog_v3.PlacedProgram(prog, params['place'], params['sink_cell'], w, h, params['inputs'])
    raise CliError('plan kind %r (mult, routes or program)' % kind)
def plan_words(kind, prog):
    if kind == 'program': return [[a, d] for a, d in prog.fixed()] + [[a, d] for a, d in prog.per_run(0, 0)]
    if kind == 'mult': return [[a, d] for a, d in prog.fixed()]
    return [[a, d] for a, d in prog.fixed()] + [[a, d] for a, d in prog.per_run(0, 0)]
def parse_routes(txt):
    try: return [tuple(int(v) for v in x.split('>')) for x in txt.split(',') if x]
    except ValueError: raise CliError('routes=SRC>SINK,SRC>SINK with cell numbers, like routes=0>49,2>51')

def save_plan(d, m, name, kind, params, say, force=False):
    prog = build_program(kind, params, m['w'], m['h'], m['kinds'])
    if kind == 'mult': summary = '%d x %d multiplier, sym %d shift (%d,%d)' % (params['bits'], params['bits'], prog.sym, prog.shift[0], prog.shift[1])
    elif kind == 'program': summary = 'program %s, %d nodes, seed %s' % (prog.p.name, len(prog.p.nodes), params.get('seed', '?'))
    else: summary = '%d routes %s' % (len(params['routes']), ','.join('%d>%d' % r for r in params['routes'])[:40])
    c, dirty = git_state(); rec = {'format': 1, 'name': name, 'build': m['build'], 'design_name': m['design_name'], 'build_date': m['date'], 'w': m['w'], 'h': m['h'], 'kinds': m['kinds'], 'kind': kind, 'params': params,
           'summary': summary[:90], 'words': plan_words(kind, prog), 'words_note': 'RAM words (address, data) written once; a multiplier also needs per-run words for x and y (tables, sources) that the loader makes', 'created': time.strftime('%Y-%m-%d %H:%M'), 'software_commit': c, 'card_runs': []}
    os.makedirs(plans_dir(d), exist_ok=True); path = os.path.join(plans_dir(d), name + '.plan.json')
    if os.path.exists(path) and not force: raise CliError('plan %s already exists for this build; add `force` to replace it' % name)
    json.dump(rec, open(path, 'w'), indent=1); say('saved plan %s for build %s: %s (%d RAM words)  [%s]' % (name, m['build'], summary, len(rec['words']), path)); return path

def c_plans(a, say):
    pos, kv, fl = parse_args(a); sub = pos[0] if pos else 'list'; store = store_dir(kv)
    if sub == 'list':
        pl = read_plans(store)
        if not pl: return say('no plans in %s (plans save BUILD NAME mult bits=8 | routes=0>49,2>51)' % store)
        say('%-18s %-22s %-8s %-30s %s' % ('plan', 'build', 'kind', 'what', 'card runs'))
        for pth, m in pl: say('%-18s %-22s %-8s %-30s %s' % (m['name'], m['build'], m['kind'], m['summary'], ', '.join(t['result'] for t in m['card_runs']) or 'none'))
        return
    if sub == 'save':
        if len(pos) < 3 or (len(pos) < 4 and 'routes' not in kv): raise CliError('usage: plans save BUILD NAME mult bits=N [s=0..11 dq= dr= scale=]   |   plans save BUILD NAME routes=SRC>SINK,SRC>SINK ...')
        d, m = find_build(pos[1], kv)
        if m.get('type') != 'general': raise CliError('plans belong to a general grid build (this one is %s)' % m.get('type'))
        name = pos[2]
        if not re.match(r'^[A-Za-z0-9_.-]{1,40}$', name): raise CliError('plan name: letters, digits, _ . - (1 to 40)')
        kind = pos[3] if len(pos) > 3 else 'routes'
        if kind == 'mult':
            if 'bits' not in kv: raise CliError('give bits=N')
            params = {'bits': int(kv['bits'])}
            for k_ in ('s', 'dq', 'dr', 'scale'):
                if k_ in kv: params[k_] = int(kv[k_])
        elif kind == 'routes' or kind.startswith('routes='): params = {'routes': parse_routes(kv['routes'] if 'routes' in kv else kind.split('=', 1)[1])}; kind = 'routes'
        else: raise CliError('plan kind: mult or routes')
        return save_plan(d, m, name, kind, params, say, 'force' in fl)
    pl = read_plans(store)
    if len(pos) < 2: raise CliError('usage: plans [list] | plans save ... | plans show NAME | plans check NAME [BUILD]')
    hit = [(pth, m) for pth, m in pl if m['name'] == pos[1] and (len(pos) < 3 or sub == 'check' or m['build'] == pos[2])]
    if not hit: raise CliError('no plan %r in %s (`plans` lists them)' % (pos[1], store))
    if len(hit) > 1: raise CliError('plan name %r is in %d builds (%s); `plans show` takes build=NAME to pick' % (pos[1], len(hit), ', '.join(m['build'] for _, m in hit)))
    pth, m = hit[0]
    if sub == 'show':
        if '--json' in fl: return say(json.dumps(m, indent=1))
        say('plan %s for build %s (design %r, built %s), %d x %d grid, made %s with software %s' % (m['name'], m['build'], m['design_name'], m['build_date'], m['w'], m['h'], m['created'], m['software_commit']))
        say('  %s: %s' % (m['kind'], m['summary'])); say('  %d RAM words: %s%s' % (len(m['words']), ' '.join('%02x:%08x' % (x, y) for x, y in m['words'][:6]), ' ...' if len(m['words']) > 6 else '')); say('  card runs: ' + (', '.join('%s %s' % (t['date'], t['result']) for t in m['card_runs']) or 'none')); return
    if sub == 'check':      # does this plan fit another build's grid (or its own)?
        tgt = pos[2] if len(pos) > 2 else m['build']; d2, m2 = find_build(tgt, kv)
        if m2.get('type') != 'general': raise CliError('%s is not a general grid build' % tgt)
        if (m2['w'], m2['h']) != (m['w'], m['h']): say('note: that grid is %d x %d, the plan was made on %d x %d (the cell numbers of a routes plan would mean other cells)' % (m2['w'], m2['h'], m['w'], m['h']))
        try: build_program(m['kind'], m['params'], m2['w'], m2['h'], m2['kinds']); say('plan %s fits build %s' % (m['name'], m2['build']))
        except CliError as e: say('plan %s does NOT fit build %s: %s' % (m['name'], m2['build'], e)); return False
        return
    raise CliError('plans list | save | show | check')

def c_selftest(a, say):
    ok = v1.c_selftest(a, say) is not False
    def chk(c, msg):
        nonlocal ok; ok &= bool(c); say(('ok   ' if c else 'FAIL ') + msg)
    pw = plug_word(8, 4); chk(len(pw) == 64 and pw.count('S') == 8 and pw.count('K') == 8 and pw.count('W') == 48 and pw[:16] == 'SWSWSWSWSWSWSWSW' and pw[49] == 'K', 'plugboard word 8 x 4: 8 S top row, 8 K bottom row, 48 W')
    chk(estimate(spec_from(['mult5x4'], {}, set()))[0] == 12324 and estimate(spec_from(['plug16x4'], {}, set()))[0] == 13928, 'sizes by the sum: mult5x4 12,324 and plug16x4 13,928 LUT4')
    chk(estimate(spec_from(['plug16x4'], {'locks': '2,1'}, set()))[0] == 19320, 'plug16x4 with 2+1 in every cell: 19,320 by the sum (it did not place when built, 18,740)')
    for bad, msg in ((dict(kinds='WWX', w='3', h='1'), 'unknown letter'), (dict(kinds='WWW', w='2', h='2'), 'word length'), (dict(kinds='W' * 80, w='10', h='8'), 'more than 64 cells'), (dict(kinds='WWWW', w='2', h='2', lockmap='12'), 'lock map length')):
        try: spec_from([], bad, set()); chk(False, 'refuses ' + msg)
        except CliError: chk(True, 'refuses ' + msg)
    for pn, committed in (('plug16x4', 'wfplug_16x4'), ('plug16x4-mixed', 'wfplug_16x4_M24')):
        top = os.path.join(TANG, committed, 'board_top_wfgrid.v')
        if not os.path.exists(top): say('skip  %s: %s not in this checkout' % (pn, committed)); continue
        p = spec_from([pn], {}, set()); tmp = tempfile.mkdtemp(); cmd = [sys.executable, os.path.join(TANG, 'gen_grid_v7.py'), '--out', tmp, '--w', str(p['w']), '--h', str(p['h']), '--kinds', p['kinds'], '--watch', str(p['watch']), '--name', p['name'], '--date', '20261215'] + (['--lockmap', p['lockmap']] if p['lockmap'] else [])
        r = subprocess.run(cmd, capture_output=True, text=True); same = r.returncode == 0 and open(os.path.join(tmp, 'board_top_wfgrid.v')).read() == open(top).read(); shutil.rmtree(tmp)
        chk(same, 'preset %s generates exactly the committed design %s' % (pn, committed))
    out = []; _h = v1.run_host; v1.run_host = lambda args: (0, 'wfplug16x4  built 2026-12-15  type 2  16 bits  64 cells'); _d = globals()['detect_port']; globals()['detect_port'] = lambda kv: '/dev/null'
    try: c_id([], out.append)
    finally: v1.run_host = _h; globals()['detect_port'] = _d
    chk(out and 'general grid 16 wide x 4 high = 64 cells' in out[0], 'id of a general grid says width x height, not "16 bits"')
    tmp = tempfile.mkdtemp(); os.makedirs(os.path.join(tmp, 'b1')); pp = spec_from(['plug16x4'], {}, set())
    json.dump({'build': 'b1', 'design_name': 'x', 'date': '20261215', 'type': 'general', 'w': 16, 'h': 4, 'kinds': pp['kinds'], 'card_tests': []}, open(os.path.join(tmp, 'b1', 'b1.build.json'), 'w')); lines = []
    c_plans(['save', 'b1', 'p1', 'routes=0>49,2>51', 'store=' + tmp], lines.append); saved = os.path.exists(os.path.join(tmp, 'b1', 'plans', 'p1.plan.json'))
    try: c_plans(['save', 'b1', 'p2', 'routes=1>49', 'store=' + tmp], lines.append); refused = False
    except CliError: refused = True
    chk(saved and refused, 'plans: a routes plan is saved next to the build; a route from a cell without a source is refused')
    shutil.rmtree(tmp)
    say('RESULT v2: ' + ('all passed' if ok else 'FAILED')); return ok

def c_id(a, say):
    pos, kv, fl = parse_args(a); port = detect_port(kv)
    if not port: raise CliError('no serial port found (give port=/dev/ttyUSBn)')
    rc, out = v1.run_host(['--id', port]); line = out.strip().splitlines()[-1] if out.strip() else ''
    m = re.match(r'^(\S.*?)\s{2}built (\S+)\s{2}type 2\s+(\d+) bits\s+(\d+) cells', line)
    if m:      # general grid: the id's second field is the grid WIDTH (the multiplier id calls it bits)
        wd, nc = int(m.group(3)), int(m.group(4)); say('card on %s: %s  built %s  general grid %d wide x %s high = %d cells' % (port, m.group(1), m.group(2), wd, (nc // wd) if wd and nc % wd == 0 else '?', nc))
        nm, dt = m.group(1), m.group(2).replace('-', '')
        hits = [(d, b) for d, b in read_builds(store_dir(kv)) if b['design_name'] == nm and (dt == 'none' or b['date'] == dt)]
        return say(('  matches build %s in the store (`design %s` prints its word map)' % (hits[-1][1]['build'], hits[-1][1]['build'])) if hits else '  no build in the store has this design name and date')
    return v1.c_id(a, say)

# RAM test builds (ledger #1991 files): build ram impl=0|1, test NAME
def c_build_ram(pos, kv, fl, say):
    impl = kv.get('impl', '0')
    if impl not in ('0', '1'): raise CliError('impl=0 (LUT RAM) or impl=1 (block RAM, 8 blocks of 32 x 32)')
    miss = tools_missing()
    if miss: raise CliError('missing tools: %s' % ', '.join(miss))
    date = kv.get('date') or datetime.date.today().strftime('%Y%m%d'); store = store_dir(kv); shape = 'wfram_i%s' % impl; full = '%s_%s' % (shape, date); k = 2
    while os.path.exists(os.path.join(store, full)): full = '%s_%s_%d' % (shape, date, k); k += 1
    say('build %s: RAM card test, %s, date %s (the card answers V with the implementation, there is no design name inside it)' % (full, 'LUT RAM' if impl == '0' else 'block RAM', date)); say('  building (a few minutes) ...')
    seed = kv.get('seed', '1'); b = subprocess.run(['sh', os.path.join(TANG, 'build_wfram_v1.sh'), impl, seed], capture_output=True, text=True)
    W_ = os.path.join(TANG, 'wfram'); fs = os.path.join(W_, 'wfram_i%s.fs' % impl); us = os.path.join(W_, 'wfram_i%s.usage.txt' % impl)
    d = os.path.join(store, full); os.makedirs(d); open(os.path.join(d, 'build_log.txt'), 'w').write(b.stdout + '\n' + b.stderr)
    use = parse_usage(us) if os.path.exists(us) else {}; c, dirty = git_state()
    if os.path.exists(us): shutil.copy(us, d)
    have = os.path.exists(fs)
    if have: shutil.copy(fs, os.path.join(d, full + '.fs'))
    man = {'format': 1, 'build': full, 'design_name': shape, 'note': kv.get('note', ''), 'date': date, 'type': 'ram', 'impl': int(impl), 'bits': 0, 'cells': 0, 'NB': 0, 'target': 'tang_nano_20k', 'seed': int(seed), 'generator': 'tang/wfram/board_top_wfram.v',
           'cell_module': 'wf_ram_v1', 'software_commit': c, 'software_modified': dirty, 'predicted_luts': 0, 'prediction': '-', 'simulated': None, 'usage': use, 'bitstream': (full + '.fs') if have else None, 'layout': [], 'headers': [], 'serial': {}, 'card_tests': []}
    json.dump(man, open(os.path.join(d, full + '.build.json'), 'w'), indent=1)
    if not have: raise CliError('the build did not produce a bitstream; the log is %s' % os.path.join(d, 'build_log.txt'))
    lu = use.get('LUT4', {}); say('  done: %d LUT4, %d %% of the card, Fmax %.1f MHz' % (lu.get('used', 0), lu.get('pct', 0), use.get('fmax_mhz', 0))); say('  `test %s` loads it and runs the RAM test (2,000,000 random operations; `test %s selftest` checks the host program without a card)' % (full, full))

def c_test_ram(pos, kv, fl, a, d, m, say):
    if 'selftest' in a:
        r = subprocess.run([sys.executable, os.path.join(TANG, 'wfram_host_v1.py'), '--selftest'], capture_output=True, text=True, cwd=TANG); say((r.stdout + r.stderr).strip()); return
    v1.c_load(a, say); time.sleep(6); port = detect_port(kv)
    if not port: raise CliError('no serial port found (give port=/dev/ttyUSBn)')
    say('serial port %s; RAM test (2,000,000 operations, about a minute) ...' % port)
    r = subprocess.run([sys.executable, os.path.join(TANG, 'wfram_host_v1.py'), port], capture_output=True, text=True, cwd=TANG); out = r.stdout + r.stderr
    if 'no (complete) answer' in out: say(out.strip()); raise CliError('the card does not answer (not recorded as a test result): check the port and the load')
    say(out.strip()); res = 'PASS' if r.returncode == 0 else 'FAIL'
    n = len(m['card_tests']) + 1; m['card_tests'].append({'date': datetime.date.today().strftime('%Y%m%d'), 'time': time.strftime('%H:%M'), 'result': res, 'port': port})
    open(os.path.join(d, 'card_test_%s_%d.txt' % (m['card_tests'][-1]['date'], n)), 'w').write(out); json.dump(m, open(os.path.join(d, m['build'] + '.build.json'), 'w'), indent=1); say('recorded: %s on the card' % res)

COMMANDS = dict(v1.COMMANDS); COMMANDS.update({'plans': c_plans, 'presets': c_presets, 'map': c_map, 'plan': c_plan, 'pick': c_plan, 'fit': c_plan, 'build': c_build, 'design': c_design, 'test': c_test, 'id': c_id, 'selftest': c_selftest})

def help_text(topic=None):
    try: txt = open(HELP_FILE).read()
    except OSError: return 'the help file %s is missing' % HELP_FILE
    secs = {}; cur = None
    for ln in txt.splitlines():
        m = re.match(r'^== (\S+) ==\s*$', ln)
        if m: cur = m.group(1); secs[cur] = []
        elif cur: secs[cur].append(ln)
    topic = {'pick': 'plan', 'fit': 'plan', 'kinds': 'map', 'presets': 'map'}.get(topic or 'index', topic or 'index')
    if topic not in secs: return 'no help for %r. Topics: %s' % (topic, ', '.join(secs))
    return '\n'.join(secs[topic]).strip('\n')

def run_command(words, say=print):
    if not words: return
    c = words[0]
    if c in ('help', '?'): return say(help_text(words[1] if len(words) > 1 else None))
    if c in ('quit', 'exit'): raise EOFError
    if c not in COMMANDS: raise CliError('unknown command %r (help)' % c)
    return COMMANDS[c](words[1:], say)

def main():
    av = sys.argv[1:]
    if av:
        try: r = run_command(av)
        except CliError as e: print('error: %s' % e); sys.exit(1)
        sys.exit(0 if r is not False else 1)
    print('wfab: wirefab builds. help lists the commands; presets lists the premade designs; the store is %s' % store_dir({}))
    while True:
        try: line = input('wfab> ')
        except (EOFError, KeyboardInterrupt): print(); break
        try: run_command(shlex.split(line))
        except EOFError: break
        except CliError as e: print('error: %s' % e)
        except (ValueError, KeyError) as e: print('error: %s' % e)

if __name__ == '__main__': main()
