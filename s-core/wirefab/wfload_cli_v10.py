#!/usr/bin/env python3
"""wfload_cli_v10.py (ledger #2072): wfload_cli_v9.py (left as is) with FAN-OUT BY COPIES (wfprog_v12, wfplace_v10): a source or core used more often than it has outputs is copied; `run` names only the original sources (a=5), the copies get the same words. Works on every flagged build, no new build needed.
wfload_cli_v9.py (ledger #2070): wfload_cli_v8.py (left as is); builds with ebufreg true (registered group copies) are simulated with wfgrid_sim_v22 (ebufreg=True), so the expected header clocks include the extra clock.
wfload_cli_v8.py (ledger #2065): wfload_cli_v7.py (left as is) for SINKS BY ID (wfprog_v11: `sink y id N`, `sink2 x id M`; wfplace_v8; builds made with wffork_cli_v7.py, gen_grid_v23 --ids2): refuses an ID program on a build without ids2, checks in `run` that the cell the card reports for each sink is the placed sink cell, simulation v21 for ids2 builds. Was wfload_cli_v7.py (ledger #2061): wfload_cli_v6.py (left as is) with the placer wfplace_v7 (face rule). Was wfload_cli_v6.py (ledger #2059): wfload_cli_v5.py (left as is) for FLAGGED programs (wfprog_v10 `flagged`, wfplace_v6): builds made with wffork_cli_v4.py `build flag` (gen_grid_v21 --flag2, manifest flag2) are simulated with wfgrid_sim_v19; a flagged program is refused on any other build, and an older framed program (`framed`) is refused on a flag build (the flag build sends no command bit without the flag).
wfload_cli_v5.py (ledger #2054): wfload_cli_v4.py (left as is) for programs with SLICES (`slice OP` on a source or sink: the operation travels in the header word) and FRAMED programs (`framed`, `source a cmd OP`: a 3-bit command in the stream, forwarded by the cores) on builds made with `wffork_cli_v3.py build slice` (manifest: slicein, sliceout, framed). wfprog_v9, wfplace_v5. Use as: python3 wfload_cli_v5.py preload|run|program ...
wfload_cli_v4.py (ledger #2046): wfload_cli_v3.py (left as is) for BRANCH programs (wfprog_v6, wfplace_v4): a core may feed two places, `core z = not x` beside `core y = add x c`, with `sink2 z` taking z's result out through its fork output; every core that uses its fork output goes on a fork cell of the build; a program where a core works through its fork output alone needs a build made with `wffork_cli_v2.py build branch` (core wf_func_v8). Use as: python3 wfload_cli_v4.py preload|run|program ...
wfload_cli_v3.py (ledger #2045): wfload_cli_v2.py (left as is) with the second sink on ANY core (wfprog_v5, wfplace_v3): `sink2 X` copies the output of core X (after compute 1, after compute 2 or the result) to a second sink; the second word is checked against the word of THAT core, not the result. Use as: python3 wfload_cli_v3.py preload|run|program ...
wfload_cli_v2.py (ledger #2041): wfload_cli_v1.py (left as is) for programs with a SECOND SINK (the fork, `sink2 X`, wfprog_v4 / wfplace_v2): `preload` puts the result core on a fork cell of the build (a build made with wffork_cli_v1.py `build fork`) and picks a second sink cell; `run` runs it on the card (reads the second word with S) or with `sim`. Programs without sink2 behave as in v1. Use as: python3 wfload_cli_v2.py preload|run|program ...
wfload_cli_v1.py (ledger #2024): wfab_cli_v2.py (all its commands, unchanged) plus the preloader and loader for GENERAL PROGRAMS (CLI_TODO 7, step 1: program, preload, run).
  program FILE [a=0x5a b=0x33]      read a program file (text format in tang/wfprog_v3.py), show its nodes, header order and the expected sink word for the given source words
  preload FILE BUILD [name=PLAN] [tries=12] [inputs=6] [keep=3] [force]
                                    place the program on the cells of a general-grid BUILD of the store, trying seeds in the RTL simulation of that build (same cells, kinds and lock slots); the first placement that gives the right word in every run is kept as a plan next to the build
  run PLAN [a=0x5a ...] [sim] [dead=3,7] [kill=CELL[@CLOCKS]] [clear=1]   write the plan's words to the card on the serial port (the build must be the one loaded: the card's id is checked), start it, read the sink, compare with the expected word; `sim` does the same in the RTL simulation (no card). A card run is written into the plan's record.
Examples:  python3 wfload_cli_v1.py preload programs/add3.wfp mixed_build name=add3     then     python3 wfload_cli_v1.py run add3 a=5 b=9 c=100"""
import os, sys, re, json, time, shlex, datetime
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); sys.path.insert(0, os.path.join(HERE, 'tang'))
import wfab_cli_v2 as w2
from wfab_cli_v2 import CliError, parse_args, find_build, store_dir, read_plans, save_plan, build_program, detect_port
import wfprog_v12 as wfprog_v3, wfplace_v10 as wfplace_v1
from wfprog_v12 import PlacedProgram
for _ in ('wfab_cli_v2.py',): pass

_build_program_v1 = w2.build_program
def build_program_v4(kind, params, w, h, kinds):
    """wfab_cli_v2.build_program for program plans with a second sink (wfprog_v4); other kinds as before"""
    if kind != 'program': return _build_program_v1(kind, params, w, h, kinds)
    prog = wfprog_v3.Program(params['text']); bad = wfplace_v1.fits(prog, params['place'], params['sink_cell'], kinds); s2 = params.get('sink2_cell')
    if not bad and s2 is not None:
        if not 0 <= s2 < len(kinds) or 'k' not in wfplace_v1.CAPS[kinds[s2]]: bad = 'cell %s cannot host the second sink' % s2
        elif s2 == params['sink_cell']: bad = 'the second sink is the first sink cell'
    if bad: raise CliError('the plan does not fit the word map: %s' % bad)
    return PlacedProgram(prog, params['place'], params['sink_cell'], w, h, params['inputs'], sink2_cell=s2)
w2.build_program = build_program_v4; build_program = build_program_v4

def read_program(path):
    if not os.path.exists(path): raise CliError('no file %s' % path)
    text = open(path).read()
    try: return wfprog_v3.Program(text), text
    except wfprog_v3.ProgramError as e: raise CliError('%s: %s' % (path, e))

def words_from(prog, kv, base=None):
    out = dict(base or {})
    for nm in prog.free_sources:
        if nm in kv: out[nm] = int(kv[nm], 0)
    bad = [k for k in kv if k in prog.nodes and k not in prog.free_sources]
    if bad: raise CliError('%s is not a source' % ', '.join(bad))
    for nm in prog.free_sources:
        if nm not in out: out[nm] = prog.nodes[nm]['word'] if prog.nodes[nm]['word'] is not None else 0
    for c, o in getattr(prog, 'copyof', {}).items():       # v10: a copy of a source carries the word of its original
        if prog.nodes[c]['kind'] == 'source': out[c] = out[o]
    return out

def c_program(a, say):
    pos, kv, fl = parse_args(a)
    if not pos: raise CliError('usage: program FILE [a=0x5a b=0x33 ...]')
    prog, text = read_program(pos[0]); words = words_from(prog, kv)
    say('program %s: stream width %d bits; %d sources (%s), %d cores, sink %s' % (prog.name, prog.width, len(prog.free_sources), ' '.join(prog.free_sources), len(prog.cores), prog.sink))
    for nm in prog.cores:
        n = prog.nodes[nm]; say('  core %s = %s %s   (tables %02x %02x)' % (nm, n['op'], ' '.join(i for i in n['ins'] if not i.startswith('_z_')), n['tto'], n['ttn']))
    say('  header order (source > destination port): ' + '  '.join('%s>%s.%s' % (h_[0], h_[1] or ('SINK2' if len(h_) > 3 else 'SINK'), {2: 'k', 3: 'a', 4: 'b'}[h_[2]]) for h_ in prog.headers()))
    say('  cells needed: %d sources (%d of them hidden constant-0 inputs of one-input cores), %d cores, 1 sink; a source and a core may share an F cell' % (len(prog.sources), len(prog.sources) - len(prog.free_sources), len(prog.cores)))
    say('  for %s the sink word is 0x%x' % (' '.join('%s=0x%x' % kv_ for kv_ in words.items()), prog.evaluate(words)))

def c_preload(a, say):
    pos, kv, fl = parse_args(a)
    if len(pos) < 2: raise CliError('usage: preload FILE BUILD [name=PLAN] [tries=12] [inputs=6] [force]')
    prog, text = read_program(pos[0]); d, m = find_build(pos[1], kv)
    if m.get('type') != 'general': raise CliError('%s is not a general grid build' % m['build'])
    if not shutil_which('iverilog'): raise CliError('preload checks in the RTL simulation and needs iverilog')
    name = kv.get('name') or re.sub(r'[^A-Za-z0-9_.-]', '_', prog.name)[:40]; tries = int(kv.get('tries', 12)); ninp = int(kv.get('inputs', 6)); keep = int(kv.get('keep', 3))
    need = {'c': len(prog.cores), 's': len(prog.sources), 'k': 2 if prog.sink2 else 1}
    if prog.sink2 and not m.get('fork'): raise CliError('%s has no fork hardware (the program has `sink2`): make one with wffork_cli_v1.py build fork' % m['build'])
    sl_src = [n for n in prog.sources if prog.nodes[n].get('slice')]; sl_snk = bool(prog.sink_slice or prog.sink2_slice)
    if sl_src and not m.get('slicein'): raise CliError('%s has `slice` on a source (%s): that needs a build with slice cells, made with wffork_cli_v3.py build slice' % (prog.name, ', '.join(sl_src)))
    if sl_snk and not m.get('sliceout'): raise CliError('%s has `slice` on a sink: that needs a build made with wffork_cli_v3.py build slice' % prog.name)
    if (getattr(prog, 'sink_id', None) is not None or getattr(prog, 'sink2_id', None) is not None) and not m.get('ids2'): raise CliError('%s has a sink by ID: that needs a build made with wffork_cli_v7.py build flag (the second sink by ID)' % prog.name)
    if getattr(prog, 'flagged', False) and not m.get('flag2'): raise CliError('%s is flagged: that needs a build made with wffork_cli_v4.py build flag' % prog.name)
    if prog.framed and m.get('flag2'): raise CliError('%s is framed (the older command mode): a flag build does not send its command bits: use `flagged`, or a build made with wffork_cli_v3.py build slice framed' % prog.name)
    if prog.framed and not m.get('framed'): raise CliError('%s is framed: that needs a build made with wffork_cli_v3.py build slice framed' % prog.name)
    if (prog.framed or getattr(prog, 'flagged', False)) and len(prog.cores) > len(m.get('fork') or []): raise CliError('a framed or flagged program needs every core on a fork cell: %d cores, %d fork cells in %s' % (len(prog.cores), len(m.get('fork') or []), m['build']))
    fkn, only = wfplace_v1.fork_nodes(prog)
    if only and m.get('forkcore') not in (8, 9, 11): raise CliError('%s works through its fork output alone (%s): that needs a build made with wffork_cli_v2.py build branch' % (prog.name, ', '.join(only)))
    if len(fkn) > len(m.get('fork') or []): raise CliError('the program sends %d outputs through the fork (%s) but the build %s has fork hardware on %d cell(s)' % (len(fkn), ', '.join(fkn), m['build'], len(m.get('fork') or [])))
    have = {r: sum(1 for k in m['kinds'] if r in wfplace_v1.CAPS[k]) for r in 'csk'}
    for r, nm_ in (('c', 'core'), ('s', 'source'), ('k', 'sink')):
        if have[r] < need[r]: raise CliError('the grid %s has %d cells that can host a %s, the program needs %d' % (m['build'], have[r], nm_, need[r]))
    say('preload %s on %s (%d x %d, word map of %d cells): %d sources, %d cores; trying up to %d placements in the RTL simulation, %d input sets each' % (prog.name, m['build'], m['w'], m['h'], m['w'] * m['h'], len(prog.sources), len(prog.cores), tries, ninp))
    r = wfplace_v1.preload(prog, m['w'], m['h'], m['kinds'], locks=m['locks'], lockmap=m.get('lockmap'), watch=m['watch'], tries=tries, ninputs=ninp, say=say, keep=keep, forkcells=m.get('fork'), sim='v22' if m.get('ebufreg') else 'v21' if m.get('ids2') else 'v19' if m.get('flag2') else 'v17' if (m.get('slicein') or m.get('sliceout') or m.get('framed')) else 'v13' if m.get('forkcore') == 8 else 'v11', slicein=m.get('slicein') or (), sliceout=bool(m.get('sliceout')), framed=bool(m.get('framed')))
    if not r: raise CliError('no placement of %s worked in %d tries (the lines above say what each gave); try tries=N with a larger N, a grid with more cells or a different word map' % (prog.name, tries))
    f0 = r[0]; params = {'text': text, 'place': f0['place'], 'sink_cell': f0['sink_cell'], 'sink2_cell': f0.get('sink2_cell'), 'inputs': f0['inputs'], 'seed': f0['seed'], 'alts': [{'place': f['place'], 'sink_cell': f['sink_cell'], 'sink2_cell': f.get('sink2_cell'), 'seed': f['seed']} for f in r]}
    save_plan(d, m, name, 'program', params, say, 'force' in fl)
    say('  %d placement(s) kept, each right in all %d simulated runs (seeds %s); the first is the plan, the others are used by `run` if a header is refused. `run %s a=.. b=.. sim` repeats it in simulation; `run %s ...` runs it on the card.' % (len(r), f0['runs'], ' '.join(str(f['seed']) for f in r), name, name))
    if len(r) < keep: say('  only %d of the %d wanted placements were found in %d tries (more tries, or more free cells, give more alternatives)' % (len(r), keep, tries))

def shutil_which(x):
    import shutil; return shutil.which(x)

def find_plan(name, kv):
    pl = [(p, m) for p, m in read_plans(store_dir(kv)) if m['name'] == name and ('build' not in kv or m['build'] == kv['build'])]
    if not pl: raise CliError('no plan %r in the store (`plans` lists them)' % name)
    if len(pl) > 1: raise CliError('plan name %r is in %d builds (%s): add build=NAME' % (name, len(pl), ', '.join(m['build'] for _, m in pl)))
    return pl[0]

def c_run(a, say):
    pos, kv, fl = parse_args(a)
    if not pos: raise CliError('usage: run PLAN [a=0x5a b=0x33 ...] [sim] [port=/dev/ttyUSBn]')
    path, m = find_plan(pos[0], kv)
    if m['kind'] != 'program': raise CliError('plan %s is a %s plan; `run` runs program plans' % (m['name'], m['kind']))
    d, b = find_build(m['build'], kv); pr = m['params']; prog = wfprog_v3.Program(pr['text']); words = words_from(prog, kv, pr['inputs'][0] if not any(k in prog.nodes for k in kv) else None)
    expect = prog.evaluate(words); prog._expect2 = prog.evaluate(words, node=prog.sink2, slice_op=prog.sink2_slice) if prog.sink2 else None; alts = pr.get('alts') or [{'place': pr['place'], 'sink_cell': pr['sink_cell'], 'sink2_cell': pr.get('sink2_cell'), 'seed': pr.get('seed')}]
    if kv.get('clear'): m['suspect'] = []
    suspect = set(m.get('suspect', [])); dead = [int(x) for x in kv['dead'].split(',')] if kv.get('dead') else []; mask = sum(1 << c for c in dead)
    say('plan %s (%s) on build %s: sources %s, expected sink word 0x%x%s; %d placement(s)%s%s' % (m['name'], prog.name, m['build'], ' '.join('%s=0x%x' % kv_ for kv_ in words.items() if not kv_[0].startswith('_z_')), expect, (', second sink (copy of core %s) 0x%x' % (prog.sink2, prog._expect2)) if prog.sink2 else '', len(alts), ('; suspect cells %s' % sorted(suspect)) if suspect else '', ('; cells %s dead in this simulation' % dead) if dead else ''))
    sim = 'sim' in fl; card = None
    if sim and (prog.sink2 or b.get('slicein') or b.get('sliceout') or b.get('framed')): simm = __import__('wfgrid_sim_v22' if b.get('ebufreg') else 'wfgrid_sim_v21' if b.get('ids2') else 'wfgrid_sim_v19' if b.get('flag2') else 'wfgrid_sim_v17' if (b.get('slicein') or b.get('sliceout') or b.get('framed')) else 'wfgrid_sim_v13' if b.get('forkcore') == 8 else 'wfgrid_sim_v11'); dsn = simm.Design(m['w'], m['h'], kinds=m['kinds'], watch=b['watch'], anysink=True, idcell=True, fork=list(b['fork']), **(dict(slicein=list(b.get('slicein') or ()), sliceout=bool(b.get('sliceout')), framed=True, flag2=True, **({'ids2': True} if b.get('ids2') else {}), **({'ebufreg': True} if b.get('ebufreg') else {})) if b.get('flag2') else dict(slicein=list(b.get('slicein') or ()), sliceout=bool(b.get('sliceout')), framed=bool(b.get('framed'))) if (b.get('slicein') or b.get('sliceout') or b.get('framed')) else {}))
    elif sim: import wfgrid_sim_v6 as simm; dsn = simm.Design(m['w'], m['h'], kinds=m['kinds'], watch=b['watch'], locks=tuple(b['locks']), lockmap=b.get('lockmap'))
    else:
        if dead: raise CliError('dead= is for `sim` (it makes cells of the simulation never answer)')
        port = detect_port(kv)
        if not port: raise CliError('no serial port found (give port=/dev/ttyUSBn), or add `sim`')
        import wfgrid_host_v1 as v1, wfgrid_host_v3 as v3
        card = v3.Card(v1.Port(port)); ident = card.ident()
        if ident is None: raise CliError('the card does not answer the id: is a grid build loaded? (`load %s`)' % m['build'])
        dt = ident['date'].replace('-', '')
        if ident['name'] != m['design_name'] or dt != m['build_date']: raise CliError('the card carries %r built %s, the plan is for %r built %s: `load %s` first' % (ident['name'], dt, m['design_name'], m['build_date'], m['build']))
    kill = None
    if kv.get('kill'):
        if sim: raise CliError('kill= is for the card (a build with the dead-cell hardware, like mult5x4); in the simulation use dead=CELL')
        km = re.match(r'^(\d+)(?:@(\d+))?$', kv['kill'])
        if not km: raise CliError('kill=CELL or kill=CELL@CLOCKS (clocks after the run starts, default 170)')
        kill = (int(km.group(1)), int(km.group(2) or 170))
        if not card.killable(): raise CliError('this build has no dead-cell hardware: build it with `killable` (the mult5x4 preset has it)')
        card.kill(*kill); say('kill armed: cell %d stops answering %d clocks after the first run starts and stays dead until the end of this command (the card is revived then)' % kill)
    attempts = []; ok = False; res = None
    try: ok, res = _run_attempts(alts, suspect, prog, m, words, expect, sim, dsn if sim else None, card, mask, port if not sim else None, attempts, say)
    finally:
        if kill:
            try: card.revive(); say('card revived (Z): no cell is dead any more')
            except Exception as e: say('could not revive the card (%s): load the build again' % e)
    return _run_finish(ok, res, m, path, suspect, words, attempts, expect, alts, sim, say)

def _run_attempts(alts, suspect, prog, m, words, expect, sim, dsn, card, mask, port, attempts, say):
    ok = False; res = None
    for k, alt in enumerate(alts):
        cells = wfplace_v1.cells_of(alt['place'], alt['sink_cell'], alt.get('sink2_cell'))
        if suspect & set(cells): say('placement %d (seed %s) uses suspect cells %s: skipped' % (k + 1, alt.get('seed'), sorted(suspect & set(cells)))); attempts.append({'placement': k + 1, 'result': 'skipped'}); continue
        pp = PlacedProgram(prog, alt['place'], alt['sink_cell'], m['w'], m['h'], [words], sink2_cell=alt.get('sink2_cell'))
        if sim: res = dsn.run(pp, [(0, 0)], dead=mask)[0]; where = 'RTL simulation'
        else:
            for ad, da in pp.fixed() + pp.per_run(0, 0): card.w(ad, da)
            res = card.go(0)
            if prog.sink2: r2 = card.ask(b'S', 7); assert r2[0:1] == b'S', r2; res.update(word2=int.from_bytes(r2[1:5], 'big'), sink2=r2[5], fork=bool(r2[6] & 1))
            res['ok'] = (res['status'] == 3 and not res['stalled'] and res['word'] == expect); where = 'card on %s' % port
        if getattr(prog, 'sink_id', None) is not None and res.get('sink') is not None and res['sink'] != alt['sink_cell']: res['ok'] = False; say('  the sink answered in cell %s, placed in cell %s (ID %d)' % (res['sink'], alt['sink_cell'], prog.sink_id))
        if prog.sink2: res['ok'] = bool(res['ok'] and res.get('word2') == prog._expect2 and res.get('fork') and res.get('sink2') == alt.get('sink2_cell'))
        say('placement %d (seed %s, cells %s): %s: status %d%s, sink word 0x%x%s, header phase %d clocks, data phase %d clocks, %d headers%s' % (k + 1, alt.get('seed'), cells, where, res['status'], ' STALLED' if res['stalled'] else '', res['word'], (', second sink (cell %s) word 0x%x' % (alt.get('sink2_cell'), res['word2'] or 0)) if prog.sink2 else '', res['setup'], res['data'], res['headers'], '' if res['status'] & 1 else ' (header %d refused)' % res['fail']))
        attempts.append({'placement': k + 1, 'result': 'PASS' if res['ok'] else 'FAIL', 'status': res['status'], 'fail_header': None if res['status'] & 1 else res['fail']})
        if res['ok']: ok = True; break
        if not res['status'] & 1 and res['fail'] < len(pp.script):      # a refused header: its two cells become suspect for the later placements
            w_ = pp.script[res['fail']]; bad = {w_ & 255, (w_ >> 8) & 255}; suspect |= bad; say('  header %d (cell %d to cell %d) was refused: cells %d and %d marked suspect' % (res['fail'], (w_ >> 8) & 255, w_ & 255, (w_ >> 8) & 255, w_ & 255))
    return ok, res

def _run_finish(ok, res, m, path, suspect, words, attempts, expect, alts, sim, say):
    if res is None: raise CliError('every placement of this plan uses a suspect cell (`run %s clear=1` forgets them)' % m['name'])
    say('RESULT: %s (expected 0x%x)%s' % ('PASS' if ok else 'FAIL', expect, (' with placement %d of %d' % (len(attempts), len(alts))) if ok and len(attempts) > 1 else ''))
    if not sim:
        m['suspect'] = sorted(suspect); m['card_runs'].append({'date': datetime.date.today().strftime('%Y%m%d'), 'time': time.strftime('%H:%M'), 'result': 'PASS' if ok else 'FAIL', 'words': {k: v for k, v in words.items() if not k.startswith('_z_')}, 'attempts': attempts})
        json.dump(m, open(path, 'w'), indent=1); say('recorded in the plan')
    return ok


COMMANDS = dict(w2.COMMANDS); COMMANDS.update({'program': c_program, 'preload': c_preload, 'run': c_run})
w2.COMMANDS.update(COMMANDS)
help_text_v2 = w2.help_text
def help_text(topic=None):
    if topic in (None, 'index'):
        return help_text_v2(topic) + "\n\nProgram loader (wfload_cli_v1.py, same store):\n  program FILE [a=.. b=..]           read a program file, show its header order and the expected word\n  preload FILE BUILD [name=] [tries=]  place it on a build's grid, checked in the RTL simulation, kept as a plan\n  run PLAN [a=.. b=..] [sim]          write the plan to the card, start it, read and check the sink word"
    return help_text_v2(topic)
w2.help_text = help_text

if __name__ == '__main__': w2.main()
