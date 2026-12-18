#!/usr/bin/env python3
"""wffork_cli_v8.py (ledger #2070): wffork_cli_v7.py (left as is) with gen_grid_v24 --ebufreg (REGISTERED group copies of the engine address wires, one clock later, +5 to +6 header clocks), build_wfgrid_v12.sh, default name wfflagr5x4 (folder wfflagr5x4_DATE), manifest key ebufreg true.
wffork_cli_v7.py (ledger #2065): wffork_cli_v6.py (left as is) with gen_grid_v23 --ids2 (the second sink by ID; manifest key ids2 true), default name wfflagr5x4 (folder wfflagr5x4_DATE). Was wffork_cli_v6.py (ledger #2063): wffork_cli_v5.py (left as is) with the group copies of the engine address wires (gen_grid_v22 --ebuf, build_wfgrid_v12.sh, rtl/wf_ebuf_v1.v); default name wfflagr5x4 (folder wfflagr5x4_DATE). Was wffork_cli_v5.py (ledger #2062): wffork_cli_v4.py (left as is) with the CORNER-AWARE defaults of `build flag`: cells 0 and 19 (two neighbours) are source/sink-only cells (kind I, no core), the fork hardware sits on cells with six neighbours (7,12,6,13,8), new option kinds=STRING (20 characters of F W I C S K) and default name wfflagr5x4; the face rule behind this is ledger #2061. Was wffork_cli_v4.py (ledger #2059): wffork_cli_v3.py (left as is; `build slice`, `build fork`, `build branch`, `test` are passed on to it) plus `build flag [seed=N] [name=wfflag5x4] [forkcells=14,9,4,19,5] [slicein=all|CELLS]`: the 5 x 4 grid with the HEADER FLAG and several command groups per frame (gen_grid_v21 --flag2 --framed --fork --slicein --sliceout, cell wf_mut2_v19, core wf_func_v11, build_wfgrid_v12.sh); programs with the statement `flagged` (wfprog_v10) are loaded and run on it with wfload_cli_v6.py.
wffork_cli_v3.py (ledger #2054): wffork_cli_v2.py (left as is; `build fork`, `build branch`, `test` are passed on to it) plus `build slice [framed] [seed=N] [name=wfslice5x4] [forkcells=14,9,4] [slicein=all|CELLS]`: the 5 x 4 grid with fork hardware, SLICE stages (gen_grid_v19 --slicein CELLS --sliceout: compute on the way in at the listed source cells and on the way out at the sinks, the operation carried in the header word) and, with `framed`, the framed streams (3-bit command forwarded by the cores; every core of a framed program must sit on a fork cell, so the default fork cells are then 14,9,4,19,5). Manifest fields: fork, forkcore (8, or 9 when framed), slicein, sliceout, framed. Load and run programs with wfload_cli_v5.py.
wffork_cli_v2.py (ledger #2046): wffork_cli_v1.py (left as is) plus `build branch [seed=N] [name=wfslice5x4] [forkcells=14,9,4]`: the 5 x 4 grid with fork hardware that also works as a BRANCH (cores through their fork output alone: gen_grid_v15 --fork CELLS, cell wf_mut2_v16, core wf_func_v8, build_wfgrid_v9.sh). `build fork` and `test` as in v1. Branch programs are loaded and run with wfload_cli_v4.py.
wffork_cli_v1.py (ledger #2038): the FORK build and card test: a 5 x 4 general grid of full cells with the fork hardware on cell 14 (gen_grid_v13 --anysink --idcell --fork 14, cell wf_mut2_v14, build_wfgrid_v9.sh, suite tang/wffork_card_v1.py). Made from wfid_cli_v2.py (left as is); every wfab v2 command still works through it.
  python3 wffork_cli_v1.py build fork [seed=N] [name=wffork5x4]   the 5 x 4 grid with the fork cell on cell 14 (ledger #2038: about 12,000 LUT4 in yosys before place and route)
  python3 wffork_cli_v1.py test BUILD [sim] [port=/dev/ttyUSBn]    loads the build onto the card (volatile, nothing is written to the card's flash), waits for the serial port and runs the fork suite: the add3 program (a + b + c) with its result sent to a SECOND sink; `sim` runs the same suite on the RTL simulation (no card); the result is recorded in the build
  python3 wffork_cli_v1.py help"""
import os, sys, re, json, time, shutil, datetime, subprocess
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import wfab_cli_v2 as w2, wffork_cli_v1 as f1, wffork_cli_v2 as f2, wffork_cli_v3 as f3
v1 = w2.v1; CliError = v1.CliError; TANG = v1.TANG

def c_build(a, say):
    pos, kv, fl = v1.parse_args(a)
    if not pos or pos[0] != 'flag': return f3.c_build(a, say)
    framed = True
    tg = v1.load_targets(); tk, t = v1.get_target(kv, tg)
    if tk != 'tang_nano_20k': raise CliError('the open flow builds for the Tang Nano 20K only')
    kinds = kv.get('kinds') or 'IFFFFFFFFFFFFFFFFFFI'; fcs = [int(x) for x in (kv.get('forkcells') or '7,12,6,13,8').split(',')]; sin = list(range(20)) if (kv.get('slicein') or 'all') == 'all' else [int(x) for x in kv['slicein'].split(',')]
    if not all(0 <= x < 20 for x in fcs) or len(set(fcs)) != len(fcs): raise CliError('forkcells=14,9,4 : distinct cell numbers 0 to 19')
    if len(kinds) != 20 or not set(kinds) <= set('FWICSK'): raise CliError('kinds=: 20 characters of F W I C S K')
    if any('c' not in 'csk' * 0 + {'F': 'csk', 'C': 'c'}.get(kinds[x], '') for x in fcs): raise CliError('forkcells must be F or C cells')
    dname = kv.get('name') or 'wfflagr5x4'
    if not (0 < len(dname) <= 16 and all(32 <= ord(ch) < 127 for ch in dname)): raise CliError('name= is 1 to 16 printable ASCII characters')
    date = kv.get('date') or datetime.date.today().strftime('%Y%m%d')
    if not re.match(r'^20\d{6}$', date): raise CliError('date=YYYYMMDD')
    store = v1.store_dir(kv); full = 'wfflagr5x4_%s' % date; k = 2
    while os.path.exists(os.path.join(store, full)): full = 'wfflagr5x4_%s_%d' % (date, k); k += 1
    miss = v1.tools_missing()
    if miss: raise CliError('missing tools: %s' % ', '.join(miss))
    say('build %s: general grid 5 x 4 of full cells with the HEADER FLAG (a flag bit beside every data bit: command groups in the stream, source slice stages taking their own group, the first group steered to the second sink), the FORK hardware on cells %s, slice stages on cells %s, the any-sink route and sink-held IDs, design name %r, date %s' % (full, fcs, 'all 20' if len(sin) == 20 else sin, dname, date))
    say('  Expect roughly 14,300 LUT4 placed (about 69 %, an estimate from the yosys sizes of ledger #2058; the placed number comes below). The flag is one more wire in every cell: if routing fails, try another seed=N, and look at the failing net in wfgrid.pnr.log (grep "Failed to find").')
    d = os.path.join(store, full); os.makedirs(d)
    cmd = [sys.executable, os.path.join(TANG, 'gen_grid_v24.py'), '--out', d, '--w', '5', '--h', '4', '--kinds', kinds, '--watch', '40', '--name', dname, '--date', date, '--anysink', '--idcell', '--fork', ','.join(map(str, fcs)), '--slicein', ','.join(map(str, sin)), '--sliceout', '--framed', '--flag2', '--cmdw', '3', '--ebufreg', '--ids2']
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode: shutil.rmtree(d); raise CliError('generator failed: ' + (r.stderr.strip().splitlines() or ['?'])[-1])
    say('  generated: %s; building (yosys, nextpnr, gowin_pack; ten minutes or more) ...' % d)
    seed = kv.get('seed', '1'); b = subprocess.run(['sh', os.path.join(TANG, 'build_wfgrid_v12.sh'), d, seed], capture_output=True, text=True)
    open(os.path.join(d, 'build_log.txt'), 'w').write(b.stdout + '\n' + b.stderr)
    usage_path = os.path.join(d, 'wfgrid.usage.txt'); fs = os.path.join(d, 'wfgrid.fs'); use = v1.parse_usage(usage_path) if os.path.exists(usage_path) else {}
    c, dirty = v1.git_state()
    man = {'format': 1, 'build': full, 'design_name': dname, 'note': kv.get('note', ''), 'date': date, 'type': 'general', 'bits': 0, 'cells': 20, 'NB': 0, 'target': tk, 'seed': int(seed), 'preset': None,
           'w': 5, 'h': 4, 'kinds': kinds, 'lockmap': None, 'locks': [1, 1], 'watch': 40, 'killable': False, 'test': 'slicecard', 'flag2': True, 'ids2': True, 'ebufreg': True, 'cmdw': 3, 'anysink': True, 'idcell': True, 'generator': 'tang/gen_grid_v24.py --anysink --idcell --fork ' + ','.join(map(str, fcs)) + ' --slicein ' + ','.join(map(str, sin)) + ' --sliceout --framed --flag2 --cmdw 3', 'fork': fcs, 'forkcore': 11, 'slicein': sin, 'sliceout': True, 'framed': False, 'boot': None,
           'cell_module': 'wf_mut2_v19 on every cell (core wf_func_v11 on the fork cells %s, wf_func_v5 elsewhere) + wf_sinkp_v3 + wf_cell_v8 + wf_hdr_eng_v2, slice stages in the top, header flag' % fcs, 'software_commit': c, 'software_modified': dirty, 'predicted_luts': 0, 'prediction': 'none', 'simulated': None, 'usage': use,
           'bitstream': (full + '.fs') if os.path.exists(fs) else None, 'layout': [], 'headers': [], 'serial': {}, 'card_tests': []}
    if os.path.exists(fs): shutil.move(fs, os.path.join(d, full + '.fs'))
    json.dump(man, open(os.path.join(d, full + '.build.json'), 'w'), indent=1)
    if not man['bitstream']:
        why = [x for x in (b.stdout + b.stderr).splitlines() if 'ERROR' in x or 'failed' in x]
        raise CliError('the build did not produce a bitstream (%s); the log is %s (try another seed=N)' % (why[-1] if why else 'see the log', os.path.join(d, 'build_log.txt')))
    lu = use.get('LUT4', {}); say('  done: %d LUT4 of %d = %d %%, Fmax %.1f MHz (%s at %.0f MHz)' % (lu.get('used', 0), lu.get('of', 0), lu.get('pct', 0), use.get('fmax_mhz', 0), 'PASS' if use.get('timing_met') else 'FAIL', use.get('clock_mhz', 27)))
    say('  load it with `load %s`; programs with the statement `flagged` are loaded and run with wfload_cli_v9.py (preload PROGRAM %s, run PLAN)' % (full, full))

def c_test(a, say):
    pos, kv, fl = v1.parse_args(a)
    if not pos: return w2.c_test(a, say)
    d, m = v1.find_build(pos[0], kv)
    if m.get('test') == 'slicecard': raise CliError('a slice or flag build has no suite of its own: use wfload_cli_v6.py preload PROGRAM %s, then run' % m['build'])
    if m.get('test') != 'forkcard': return f3.c_test(a, say) if False else f2.c_test(a, say)
    if 'sim' in a:
        say('Fork suite on the RTL simulation of this grid (no card; it takes about 5 minutes) ...'); r = subprocess.run([sys.executable, os.path.join(TANG, 'wffork_card_v1.py'), '--sim'], capture_output=True, text=True, cwd=TANG); say((r.stdout + r.stderr).strip()); return
    v1.c_load(a, say); time.sleep(6); port = v1.detect_port(kv)
    if not port: raise CliError('no serial port found (give port=/dev/ttyUSBn)')
    def go(p): return subprocess.run([sys.executable, os.path.join(TANG, 'wffork_card_v1.py'), p], capture_output=True, text=True, cwd=TANG)
    r = go(port); out = r.stdout + r.stderr
    if 'does not answer' in out or ('Traceback' in out and 'AssertionError' in out):
        say('the card did not answer the first time (serial port not ready?); waiting 8 s and trying once more ...'); time.sleep(8); port = v1.detect_port(kv); r = go(port); out = r.stdout + r.stderr
    if 'does not answer' in out or ('Traceback' in out and 'AssertionError' in out):
        say(out.strip()); raise CliError('the card does not answer (not recorded as a test result). Check the port (port=/dev/ttyUSBn: the Tang shows two, the second is the UART) and try `id`')
    say('serial port %s' % port); say(out.strip())
    res = 'PASS' if 'FORK TEST RESULT PASS' in out else 'FAIL'
    n = len(m['card_tests']) + 1; m['card_tests'].append({'date': datetime.date.today().strftime('%Y%m%d'), 'time': time.strftime('%H:%M'), 'result': res, 'port': port})
    open(os.path.join(d, 'card_test_%s_%d.txt' % (m['card_tests'][-1]['date'], n)), 'w').write(out); json.dump(m, open(os.path.join(d, m['build'] + '.build.json'), 'w'), indent=1); say('recorded: %s on the card' % res)

FORK_HELP = __doc__
def run_command(words, say=print):
    if not words: return
    if words[0] == 'build': return c_build(words[1:], say)
    if words[0] == 'test': return c_test(words[1:], say)
    if words[0] in ('help', '?') and len(words) == 1: say(FORK_HELP); say('\nand every wfab v2 command:\n'); return w2.run_command(words, say)
    return w2.run_command(words, say)
def main():
    av = sys.argv[1:]
    try: r = run_command(av)
    except CliError as e: print('error: %s' % e); sys.exit(1)
    sys.exit(0 if r is not False else 1)
if __name__ == '__main__': main()
