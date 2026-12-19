#!/usr/bin/env python3
"""wffeat_cli_v10.py (ledger #2119): wffeat_cli_v9.py (left as is) plus the CARD COMMANDS status, lists, kill, revive, failmap, rebuild (tang/wfcardcmd_v1.py; they talk to a loaded 16 x 4 build and need its features: status/revive need cellstate=on, kill needs kill=on, failmap needs failmap=on, lists needs cells=on). Was wffeat_cli_v9.py (ledger #2118): wffeat_cli_v8.py (left as is) plus the suites 'one-retry rule' (wfretry_card_v1.py, with cellstate=on) and 'trimmed rebuild' (wfreseq_card_v2.py, with kill=on). Was wffeat_cli_v8.py (ledger #2116): wffeat_cli_v7.py (left as is) plus the suite 'rebuild from table' (wfreseq_card_v1.py, runs with kill=on; no new hardware). Was wffeat_cli_v7.py (ledger #2111): wffeat_cli_v6.py (left as is) plus cellstate=on (gen_grid_v36 --cellstate: the version number (epoch) of the retired-cell mask, serial M reads mask and epoch, L revives chosen cells; the cell states ok / suspect / dead are kept by the host, wfcellstate_v1.py; suite wfcellstate_card_v1.py; needs kill=on, failmap=on, cells=on). Was wffeat_cli_v6.py (ledger #2109): wffeat_cli_v5.py (left as is) plus failmap=on (the FAILURE MAP, gen_grid_v35 --failmap: when a header fails the card keeps where the scout wave got to; serial byte 0x58; suite wffailmap_card_v1.py runs when kill=on is built too). Was wffeat_cli_v5.py (ledger #2105): wffeat_cli_v4.py (left as is) plus kill=on (the card kill command, gen_grid_v34 --killable: serial K mask(8 bytes) delay(2) arms a kill of those cells at the first clock of the next run, Z revives every cell; needed for the fail-over test, suite wffail_card_v1.py). Was wffeat_cli_v4.py (ledger #2103): wffeat_cli_v3.py (left as is) plus cells=offsets (the route record as OFFSETS, 3 bits a hop, gen_grid_v34 --celloffs, cells wf_mut2_v24/v25, build_wfgrid_v18.sh; same serial byte 0x80+n, reply decoded by wfcellso_card_v1.py). cells=on is the lock bitmap of v3. Was wffeat_cli_v3.py (ledger #2101): wffeat_cli_v2.py (left as is) plus cells=on (the CELL LIST of each route, gen_grid_v33 --cells: after a route is set up, serial byte 0x80+n returns the cells that route locked; needs the route table; off unless asked). Was wffeat_cli_v4.py (ledger #2097): wffeat_cli_v1.py (left as is) plus buffer=shared (ONE serial-buffer RAM instead of two, gen_grid_v32 --sharedbuf: the received words overwrite the uploaded frames; saves 16 block RAMs and their select logic; needs the serial buffer on). Was wffeat_cli_v1.py (ledger #2095): wfstream_cli_v1.py (left as is) with the three optional features switchable per build, so a build that does not need them does not contain them (smaller, easier to place). Held routes are always in.
  python3 wffeat_cli_v10.py build hold [routes=off] [tol=off] [stream=off] [buffer=shared] [cells=on|offsets] [seed=N] [name=wffeat_16x4]
        routes=off  no ROUTE TABLE (serial command T; needed by the two below);  tol=off  no TIME-OUT of held routes (needs routes);  stream=off  no SERIAL BUFFER (commands U P Y; needs routes). All three are on unless switched off.
  python3 wffeat_cli_v10.py test BUILD [sim] [port=/dev/ttyUSBn]    loads the build onto the card (volatile, nothing is written to the card's flash) and runs the card suites of the features that build has: held routes always, then route table, serial buffer, time-out (time-out last: it switches the time-out on)
  python3 wffeat_cli_v10.py status | lists | failmap | rebuild [port=/dev/ttyUSBn]     read or act on the card that is loaded now
  python3 wffeat_cli_v10.py kill CELLS | revive CELLS|all [port=...]                    retire or bring back cells (CELLS: 39,40,54-56)
  python3 wffeat_cli_v10.py help"""
import os, sys, re, json, time, shutil, datetime, subprocess
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import wfab_cli_v2 as w2
v1 = w2.v1; CliError = v1.CliError; TANG = v1.TANG

def c_build(a, say):
    pos, kv, fl = v1.parse_args(a)
    if not pos or pos[0] != 'hold': return w2.c_build(a, say)
    feat = feat_args(kv)
    shared = str(kv.get('buffer', 'two')).lower() == 'shared'
    if shared and not feat['stream']: raise CliError('buffer=shared needs the serial buffer (stream=on)')
    feat['sharedbuf'] = shared
    cv = str(kv.get('cells', 'off')).lower(); cl = cv in ('on', '1', 'yes'); co = cv == 'offsets'
    if (cl or co) and not feat['routes']: raise CliError('cells=%s needs the route table (routes=on)' % cv)
    feat['cells'] = cl; feat['celloffs'] = co
    kl = str(kv.get('kill', 'off')).lower() in ('on', '1', 'yes'); feat['killable'] = kl
    fm = str(kv.get('failmap', 'off')).lower() in ('on', '1', 'yes'); feat['failmap'] = fm
    if fm and not feat['routes']: raise CliError('failmap=on needs the route table (routes=on)')
    cst = str(kv.get('cellstate', 'off')).lower() in ('on', '1', 'yes'); feat['cellstate'] = cst
    if cst and not (kl and fm and cl): raise CliError('cellstate=on needs kill=on, failmap=on and cells=on')
    if kl and not cl: raise CliError('kill=on (fail-over) needs the cell lists (cells=on)')
    tg = v1.load_targets(); tk, t = v1.get_target(kv, tg)
    if tk != 'tang_nano_20k': raise CliError('the open flow builds for the Tang Nano 20K only')
    n = 8; h = 4; kinds = w2.plug_word(n, h)
    dname = kv.get('name') or 'wffeat_16x4'
    if not (0 < len(dname) <= 16 and all(32 <= ord(ch) < 127 for ch in dname)): raise CliError('name= is 1 to 16 printable ASCII characters')
    date = kv.get('date') or datetime.date.today().strftime('%Y%m%d')
    if not re.match(r'^20\d{6}$', date): raise CliError('date=YYYYMMDD')
    store = v1.store_dir(kv); full = 'wffeat_16x4_%s' % date; k = 2
    while os.path.exists(os.path.join(store, full)): full = 'wffeat_16x4_%s_%d' % (date, k); k += 1
    miss = v1.tools_missing()
    if miss: raise CliError('missing tools: %s' % ', '.join(miss))
    say('build %s: plugboard 16 x 4 with held routes%s, design name %r, date %s' % (full, ''.join(', ' + n for n, f in (('a ROUTE TABLE', 'routes'), ('a TIME-OUT', 'tol'), ('a SERIAL BUFFER', 'stream'), ('ONE shared buffer RAM', 'sharedbuf'), ('the CELL LIST of each route', 'cells'), ('the ROUTE RECORD as offsets', 'celloffs'), ('the KILL command', 'killable'), ('the FAILURE MAP', 'failmap'), ('the CELL STATE version', 'cellstate')) if feat[f]) or ' only (no route table, no time-out, no serial buffer)', dname, date))
    say('  placed sizes measured so far on this plugboard (ledger #2085-#2092): held routes 12,797 LUT4; with route table 13,349; with route table and time-out 14,373; with route table, time-out and serial buffer 15,896. Other combinations are not measured; the result of this build is printed below.')
    d = os.path.join(store, full); os.makedirs(d)
    cmd = [sys.executable, os.path.join(TANG, 'gen_grid_v36.py'), '--out', d, '--w', '16', '--h', '4', '--kinds', kinds, '--watch', '40', '--name', dname, '--date', date, '--anysink', '--idcell', '--srcid', '--hold'] + ['--' + f for f in ('routes', 'tol', 'stream', 'sharedbuf', 'cells', 'celloffs', 'killable', 'failmap', 'cellstate') if feat[f]]
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode: shutil.rmtree(d); raise CliError('generator failed: ' + (r.stderr.strip().splitlines() or ['?'])[-1])
    say('  generated: %s; building (yosys, nextpnr, gowin_pack; ten minutes or more) ...' % d)
    seed = kv.get('seed', '1'); b = subprocess.run(['sh', os.path.join(TANG, 'build_wfgrid_v18.sh'), d, seed], capture_output=True, text=True)
    open(os.path.join(d, 'build_log.txt'), 'w').write(b.stdout + '\n' + b.stderr)
    usage_path = os.path.join(d, 'wfgrid.usage.txt'); fs = os.path.join(d, 'wfgrid.fs'); use = v1.parse_usage(usage_path) if os.path.exists(usage_path) else {}
    c, dirty = v1.git_state()
    man = {'format': 1, 'build': full, 'design_name': dname, 'note': kv.get('note', ''), 'date': date, 'type': 'general', 'bits': 0, 'cells': 64, 'NB': 0, 'target': tk, 'seed': int(seed), 'preset': None,
           'w': 16, 'h': 4, 'kinds': kinds, 'lockmap': None, 'locks': [1, 1], 'watch': 40, 'killable': bool(feat.get('killable')), 'test': 'featcard', 'features': feat, 'anysink': True, 'idcell': True, 'generator': 'tang/gen_grid_v36.py --anysink --idcell --srcid --hold' + ''.join(' --' + f for f in ('routes', 'tol', 'stream', 'sharedbuf', 'cells', 'celloffs', 'killable', 'failmap', 'cellstate') if feat[f]), 'boot': None,
           'cell_module': 'wf_mut2_v20 (held routes: wf_cell_v9, wf_srcp_v2, wf_sinkp_v4), ID from the source stream', 'software_commit': c, 'software_modified': dirty, 'predicted_luts': 0, 'prediction': 'none', 'simulated': None, 'usage': use,
           'bitstream': (full + '.fs') if os.path.exists(fs) else None, 'layout': [], 'headers': [], 'serial': {}, 'card_tests': []}
    if os.path.exists(fs): shutil.move(fs, os.path.join(d, full + '.fs'))
    json.dump(man, open(os.path.join(d, full + '.build.json'), 'w'), indent=1)
    if not man['bitstream']:
        why = [x for x in (b.stdout + b.stderr).splitlines() if 'ERROR' in x or 'failed' in x]
        raise CliError('the build did not produce a bitstream (%s); the log is %s (try another seed=N)' % (why[-1] if why else 'see the log', os.path.join(d, 'build_log.txt')))
    lu = use.get('LUT4', {}); say('  done: %d LUT4 of %d = %d %%, Fmax %.1f MHz (%s at %.0f MHz)' % (lu.get('used', 0), lu.get('of', 0), lu.get('pct', 0), use.get('fmax_mhz', 0), 'PASS' if use.get('timing_met') else 'FAIL', use.get('clock_mhz', 27)))
    say('  `test %s` loads it onto the card and runs the card suites of its features; `test %s sim` runs them on the simulation first' % (full, full))

def c_test(a, say):
    pos, kv, fl = v1.parse_args(a)
    if not pos: return w2.c_test(a, say)
    d, m = v1.find_build(pos[0], kv)
    if m.get('test') != 'featcard': return w2.c_test(a, say)
    suites = suites_of(m)
    if 'sim' in a:
        for nm, sc, _ in suites:
            say('%s suite on the RTL simulation of this grid (no card; it takes several minutes) ...' % nm); r = subprocess.run([sys.executable, os.path.join(TANG, sc), '--sim'], capture_output=True, text=True, cwd=TANG); say((r.stdout + r.stderr).strip())
        return
    v1.c_load(a, say); time.sleep(6); port = v1.detect_port(kv)
    if not port: raise CliError('no serial port found (give port=/dev/ttyUSBn)')
    def go(sc, p): return subprocess.run([sys.executable, os.path.join(TANG, sc), p], capture_output=True, text=True, cwd=TANG)
    out = ''; res = 'PASS'; say('serial port %s; suites: %s' % (port, ', '.join(x[0] for x in suites)))
    for nm, sc, ok in suites:
        r = go(sc, port); o = r.stdout + r.stderr
        if 'does not answer' in o or ('Traceback' in o and 'AssertionError' in o):
            say('the card did not answer the first time (serial port not ready?); waiting 8 s and trying once more ...'); time.sleep(8); port = v1.detect_port(kv); r = go(sc, port); o = r.stdout + r.stderr
        if 'does not answer' in o or ('Traceback' in o and 'AssertionError' in o):
            say(o.strip()); raise CliError('the card does not answer (not recorded as a test result). Check the port (port=/dev/ttyUSBn: the Tang shows two, the second is the UART) and try `id`')
        say(o.strip()); out += '\n===== %s =====\n' % nm + o
        if ok not in o: res = 'FAIL'; say('%s suite: FAIL; the later suites are still run' % nm)
        else: say('%s suite: PASS' % nm)
    n = len(m['card_tests']) + 1; m['card_tests'].append({'date': datetime.date.today().strftime('%Y%m%d'), 'time': time.strftime('%H:%M'), 'result': res, 'port': port})
    open(os.path.join(d, 'card_test_%s_%d.txt' % (m['card_tests'][-1]['date'], n)), 'w').write(out); json.dump(m, open(os.path.join(d, m['build'] + '.build.json'), 'w'), indent=1); say('recorded: %s on the card' % res)

def feat_args(kv):
    f = {}
    for n in ('routes', 'tol', 'stream'):
        v = str(kv.get(n, 'on')).lower()
        if v not in ('on', 'off', '1', '0', 'yes', 'no'): raise CliError('%s=on or %s=off' % (n, n))
        f[n] = v in ('on', '1', 'yes')
    if (f['tol'] or f['stream']) and not f['routes']:
        bad = [n for n in ('tol', 'stream') if f[n] and n in kv]
        if bad: raise CliError('%s needs the route table (routes=on)' % ' and '.join(bad))
        f['tol'] = f['stream'] = False
    return f
def suites_of(m):
    f = m.get('features') or {}
    L = [('held routes', 'wfhold_card_v1.py', 'HOLD CARD RESULT PASS')]
    if f.get('routes'): L.append(('route table', 'wfroutes_card_v1.py', 'ROUTES CARD RESULT PASS'))
    if f.get('stream'): L.append(('serial buffer', 'wfstream_card_v1.py', 'STREAM CARD RESULT PASS'))
    if f.get('cells'): L.append(('cell lists', 'wfcells_card_v1.py', 'CELLS CARD RESULT PASS'))
    if f.get('cellstate'): L.append(('cell states', 'wfcellstate_card_v1.py', 'CELLSTATE CARD RESULT PASS')); L.append(('one-retry rule', 'wfretry_card_v1.py', 'RETRY CARD RESULT PASS'))
    if f.get('failmap') and f.get('killable'): L.append(('failure map', 'wffailmap_card_v1.py', 'FAILMAP CARD RESULT PASS'))
    if f.get('killable'): L.append(('fail-over', 'wffail_card_v1.py', 'FAILOVER CARD RESULT PASS')); L.append(('rebuild from table', 'wfreseq_card_v1.py', 'RESEQ CARD RESULT PASS')); L.append(('trimmed rebuild', 'wfreseq_card_v2.py', 'RESEQ TRIM CARD RESULT PASS'))
    if f.get('celloffs'): L.append(('route records (offsets)', 'wfcellso_card_v1.py', 'CELLOFFS CARD RESULT PASS'))
    if f.get('tol'): L.append(('time-out', 'wftol_card_v1.py', 'TOL CARD RESULT PASS'))
    return L

CARD_CMDS = ('status', 'lists', 'kill', 'revive', 'failmap', 'rebuild')
def c_card(cmd, a, say):
    pos, kv, fl = v1.parse_args(a)
    port = v1.detect_port(kv)
    if not port: raise CliError('no serial port found (give port=/dev/ttyUSBn); is a build loaded? (`test BUILD` loads one)')
    sys.path.insert(0, TANG)
    import wfcardcmd_v1 as cc1
    try: cc1.run(cmd, pos, port, say)
    except (ValueError, AssertionError, KeyError) as e: raise CliError(str(e))
ID_HELP = __doc__
def run_command(words, say=print):
    if not words: return
    if words[0] == 'build': return c_build(words[1:], say)
    if words[0] == 'test': return c_test(words[1:], say)
    if words[0] in CARD_CMDS: return c_card(words[0], words[1:], say)
    if words[0] in ('help', '?') and len(words) == 1: say(ID_HELP); say('\nand every wfab v2 command:\n'); return w2.run_command(words, say)
    return w2.run_command(words, say)
def main():
    av = sys.argv[1:]
    try: r = run_command(av)
    except CliError as e: print('error: %s' % e); sys.exit(1)
    sys.exit(0 if r is not False else 1)
if __name__ == '__main__': main()
