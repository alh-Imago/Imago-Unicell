#!/usr/bin/env python3
"""wfload_cli_v1.py (ledger #2024): wfab_cli_v2.py (all its commands, unchanged) plus the preloader and loader for GENERAL PROGRAMS (CLI_TODO 7, step 1: program, preload, run).
  program FILE [a=0x5a b=0x33]      read a program file (text format in tang/wfprog_v3.py), show its nodes, header order and the expected sink word for the given source words
  preload FILE BUILD [name=PLAN] [tries=12] [inputs=6] [force]
                                    place the program on the cells of a general-grid BUILD of the store, trying seeds in the RTL simulation of that build (same cells, kinds and lock slots); the first placement that gives the right word in every run is kept as a plan next to the build
  run PLAN [a=0x5a ...] [sim]       write the plan's words to the card on the serial port (the build must be the one loaded: the card's id is checked), start it, read the sink, compare with the expected word; `sim` does the same in the RTL simulation (no card). A card run is written into the plan's record.
Examples:  python3 wfload_cli_v1.py preload programs/add3.wfp mixed_build name=add3     then     python3 wfload_cli_v1.py run add3 a=5 b=9 c=100"""
import os, sys, re, json, time, shlex, datetime
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); sys.path.insert(0, os.path.join(HERE, 'tang'))
import wfab_cli_v2 as w2
from wfab_cli_v2 import CliError, parse_args, find_build, store_dir, read_plans, save_plan, build_program, detect_port
import wfprog_v3, wfplace_v1
for _ in ('wfab_cli_v2.py',): pass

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
    return out

def c_program(a, say):
    pos, kv, fl = parse_args(a)
    if not pos: raise CliError('usage: program FILE [a=0x5a b=0x33 ...]')
    prog, text = read_program(pos[0]); words = words_from(prog, kv)
    say('program %s: stream width %d bits; %d sources (%s), %d cores, sink %s' % (prog.name, prog.width, len(prog.free_sources), ' '.join(prog.free_sources), len(prog.cores), prog.sink))
    for nm in prog.cores:
        n = prog.nodes[nm]; say('  core %s = %s %s   (tables %02x %02x)' % (nm, n['op'], ' '.join(i for i in n['ins'] if not i.startswith('_z_')), n['tto'], n['ttn']))
    say('  header order (source > destination port): ' + '  '.join('%s>%s.%s' % (s_, d_ or 'SINK', {2: 'k', 3: 'a', 4: 'b'}[p_]) for s_, d_, p_ in prog.headers()))
    say('  cells needed: %d sources (%d of them hidden constant-0 inputs of one-input cores), %d cores, 1 sink; a source and a core may share an F cell' % (len(prog.sources), len(prog.sources) - len(prog.free_sources), len(prog.cores)))
    say('  for %s the sink word is 0x%x' % (' '.join('%s=0x%x' % kv_ for kv_ in words.items()), prog.evaluate(words)))

def c_preload(a, say):
    pos, kv, fl = parse_args(a)
    if len(pos) < 2: raise CliError('usage: preload FILE BUILD [name=PLAN] [tries=12] [inputs=6] [force]')
    prog, text = read_program(pos[0]); d, m = find_build(pos[1], kv)
    if m.get('type') != 'general': raise CliError('%s is not a general grid build' % m['build'])
    if not shutil_which('iverilog'): raise CliError('preload checks in the RTL simulation and needs iverilog')
    name = kv.get('name') or re.sub(r'[^A-Za-z0-9_.-]', '_', prog.name)[:40]; tries = int(kv.get('tries', 12)); ninp = int(kv.get('inputs', 6))
    need = {'c': len(prog.cores), 's': len(prog.sources), 'k': 1}
    have = {r: sum(1 for k in m['kinds'] if r in wfplace_v1.CAPS[k]) for r in 'csk'}
    for r, nm_ in (('c', 'core'), ('s', 'source'), ('k', 'sink')):
        if have[r] < need[r]: raise CliError('the grid %s has %d cells that can host a %s, the program needs %d' % (m['build'], have[r], nm_, need[r]))
    say('preload %s on %s (%d x %d, word map of %d cells): %d sources, %d cores; trying up to %d placements in the RTL simulation, %d input sets each' % (prog.name, m['build'], m['w'], m['h'], m['w'] * m['h'], len(prog.sources), len(prog.cores), tries, ninp))
    r = wfplace_v1.preload(prog, m['w'], m['h'], m['kinds'], locks=m['locks'], lockmap=m.get('lockmap'), watch=m['watch'], tries=tries, ninputs=ninp, say=say)
    if not r: raise CliError('no placement of %s worked in %d tries (the lines above say what each gave); try tries=N with a larger N, a grid with more cells or a different word map' % (prog.name, tries))
    params = {'text': text, 'place': r['place'], 'sink_cell': r['sink_cell'], 'inputs': r['inputs'], 'seed': r['seed']}
    save_plan(d, m, name, 'program', params, say, 'force' in fl); say('  placed on try %d: right in all %d simulated runs. `run %s a=.. b=.. sim` repeats it; `run %s ...` runs it on the card.' % (r['tries'], r['runs'], name, name))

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
    pp = build_program('program', pr, m['w'], m['h'], m['kinds']); pp.inputs = [words]; expect = prog.evaluate(words)
    say('plan %s (%s) on build %s: sources %s, expected sink word 0x%x' % (m['name'], prog.name, m['build'], ' '.join('%s=0x%x' % kv_ for kv_ in words.items() if not kv_[0].startswith('_z_')), expect))
    if 'sim' in fl:
        import wfgrid_sim_v6 as simm
        res = simm.Design(m['w'], m['h'], kinds=m['kinds'], watch=b['watch'], locks=tuple(b['locks']), lockmap=b.get('lockmap')).run(pp, [(0, 0)])[0]; where = 'RTL simulation'
    else:
        port = detect_port(kv)
        if not port: raise CliError('no serial port found (give port=/dev/ttyUSBn), or add `sim`')
        import wfgrid_host_v1 as v1, wfgrid_host_v3 as v3
        card = v3.Card(v1.Port(port)); ident = card.ident()
        if ident is None: raise CliError('the card does not answer the id: is a grid build loaded? (`load %s`)' % m['build'])
        dt = ident['date'].replace('-', '')
        if ident['name'] != m['design_name'] or dt != m['build_date']: raise CliError('the card carries %r built %s, the plan is for %r built %s: `load %s` first' % (ident['name'], dt, m['design_name'], m['build_date'], m['build']))
        for ad, da in pp.fixed() + pp.per_run(0, 0): card.w(ad, da)
        res = card.go(0); res['ok'] = (res['status'] == 3 and not res['stalled'] and res['word'] == expect); where = 'card on %s' % port
    say('%s: status %d%s, sink word 0x%x, header phase %d clocks, data phase %d clocks, %d headers%s' % (where, res['status'], ' STALLED' if res['stalled'] else '', res['word'], res['setup'], res['data'], res['headers'], '' if res['status'] == 3 else ' (header %d failed)' % res['fail']))
    say('RESULT: %s (expected 0x%x)' % ('PASS' if res['ok'] else 'FAIL', expect))
    if 'sim' not in fl:
        m['card_runs'].append({'date': datetime.date.today().strftime('%Y%m%d'), 'time': time.strftime('%H:%M'), 'result': 'PASS' if res['ok'] else 'FAIL', 'words': {k: v for k, v in words.items() if not k.startswith('_z_')}})
        json.dump(m, open(path, 'w'), indent=1); say('recorded in the plan')
    return res['ok']

COMMANDS = dict(w2.COMMANDS); COMMANDS.update({'program': c_program, 'preload': c_preload, 'run': c_run})
w2.COMMANDS.update(COMMANDS)
help_text_v2 = w2.help_text
def help_text(topic=None):
    if topic in (None, 'index'):
        return help_text_v2(topic) + "\n\nProgram loader (wfload_cli_v1.py, same store):\n  program FILE [a=.. b=..]           read a program file, show its header order and the expected word\n  preload FILE BUILD [name=] [tries=]  place it on a build's grid, checked in the RTL simulation, kept as a plan\n  run PLAN [a=.. b=..] [sim]          write the plan to the card, start it, read and check the sink word"
    return help_text_v2(topic)
w2.help_text = help_text

if __name__ == '__main__': w2.main()
