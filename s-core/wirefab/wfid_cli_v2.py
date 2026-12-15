#!/usr/bin/env python3
"""wfid_cli_v2.py (ledger #2035): wfid_cli_v1.py (left as is) for the SCOUT-CARRIED ID: the sinks hold their own IDs (in their table word) and the scout carries the ID (header port 6; gen_grid_v12 --anysink --idcell, cell wf_mut2_v13, build_wfgrid_v6.sh, suite tang/wfid_card_v2.py). Was wfid_cli_v1.py (ledger #2033): wfab v2 plus the ID plugboard (the any-sink route and the sink ID table in the RAM, ledger #2029 to #2032). wfab_cli_v2.py stays untouched; every wfab v2 command (load, id, builds, design, ...) works here too.
  python3 wfid_cli_v2.py build id [seed=N] [name=wfid2_16x4]   the 16 x 4 plugboard (8 sources top row, 8 sinks bottom row) with the any-sink cell wf_mut2_v12 and a 16-entry sink ID table in the RAM (gen_grid_v11, build_wfgrid_v5.sh)
  python3 wfid_cli_v2.py test BUILD [sim] [port=/dev/ttyUSBn]                   loads the build onto the card (volatile, nothing is written to the card's flash), waits for the serial port and runs the ID suite tang/wfid_card_v1.py; `sim` runs the same suite on the RTL simulation (no card); the result is recorded in the build
  python3 wfid_cli_v2.py help"""
import os, sys, re, json, time, shutil, datetime, subprocess
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import wfab_cli_v2 as w2
v1 = w2.v1; CliError = v1.CliError; TANG = v1.TANG

def c_build(a, say):
    pos, kv, fl = v1.parse_args(a)
    if not pos or pos[0] != 'id': return w2.c_build(a, say)
    tg = v1.load_targets(); tk, t = v1.get_target(kv, tg)
    if tk != 'tang_nano_20k': raise CliError('the open flow builds for the Tang Nano 20K only')
    n = 8; h = 4; kinds = w2.plug_word(n, h)
    dname = kv.get('name') or 'wfid2_16x4'
    if not (0 < len(dname) <= 16 and all(32 <= ord(ch) < 127 for ch in dname)): raise CliError('name= is 1 to 16 printable ASCII characters')
    date = kv.get('date') or datetime.date.today().strftime('%Y%m%d')
    if not re.match(r'^20\d{6}$', date): raise CliError('date=YYYYMMDD')
    store = v1.store_dir(kv); full = 'wfid2_16x4_%s' % date; k = 2
    while os.path.exists(os.path.join(store, full)): full = 'wfid2_16x4_%s_%d' % (date, k); k += 1
    miss = v1.tools_missing()
    if miss: raise CliError('missing tools: %s' % ', '.join(miss))
    say('build %s: plugboard 16 x 4 with the any-sink route and sinks that hold their own IDs (the scout carries the ID), design name %r, date %s' % (full, dname, date))
    say('  BUILT IN: the any-sink logic (about 19 LUT4 a sink cell on full cells: +372 on 20 cells in yosys) and the sink-held IDs (about +114 LUT4 and +9 flip-flops a sink cell in yosys on 20 full cells); a build without them is smaller (ledger #2029, #2035). Expect roughly 12,400 LUT4 (the plain 16 x 4 plugboard placed at 12,007; the RAM-table version placed at 12,501).')
    d = os.path.join(store, full); os.makedirs(d)
    cmd = [sys.executable, os.path.join(TANG, 'gen_grid_v12.py'), '--out', d, '--w', '16', '--h', '4', '--kinds', kinds, '--watch', '40', '--name', dname, '--date', date, '--anysink', '--idcell']
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode: shutil.rmtree(d); raise CliError('generator failed: ' + (r.stderr.strip().splitlines() or ['?'])[-1])
    say('  generated: %s; building (yosys, nextpnr, gowin_pack; ten minutes or more) ...' % d)
    seed = kv.get('seed', '1'); b = subprocess.run(['sh', os.path.join(TANG, 'build_wfgrid_v6.sh'), d, seed], capture_output=True, text=True)
    open(os.path.join(d, 'build_log.txt'), 'w').write(b.stdout + '\n' + b.stderr)
    usage_path = os.path.join(d, 'wfgrid.usage.txt'); fs = os.path.join(d, 'wfgrid.fs'); use = v1.parse_usage(usage_path) if os.path.exists(usage_path) else {}
    c, dirty = v1.git_state()
    man = {'format': 1, 'build': full, 'design_name': dname, 'note': kv.get('note', ''), 'date': date, 'type': 'general', 'bits': 0, 'cells': 64, 'NB': 0, 'target': tk, 'seed': int(seed), 'preset': None,
           'w': 16, 'h': 4, 'kinds': kinds, 'lockmap': None, 'locks': [1, 1], 'watch': 40, 'killable': False, 'test': 'idcard2', 'anysink': True, 'idcell': True, 'generator': 'tang/gen_grid_v12.py --anysink --idcell', 'boot': None,
           'cell_module': 'wf_mut2_v13 (scout-carried ID cell) + wf_sinkp_v2', 'software_commit': c, 'software_modified': dirty, 'predicted_luts': 0, 'prediction': 'none', 'simulated': None, 'usage': use,
           'bitstream': (full + '.fs') if os.path.exists(fs) else None, 'layout': [], 'headers': [], 'serial': {}, 'card_tests': []}
    if os.path.exists(fs): shutil.move(fs, os.path.join(d, full + '.fs'))
    json.dump(man, open(os.path.join(d, full + '.build.json'), 'w'), indent=1)
    if not man['bitstream']:
        why = [x for x in (b.stdout + b.stderr).splitlines() if 'ERROR' in x or 'failed' in x]
        raise CliError('the build did not produce a bitstream (%s); the log is %s (try another seed=N)' % (why[-1] if why else 'see the log', os.path.join(d, 'build_log.txt')))
    lu = use.get('LUT4', {}); say('  done: %d LUT4 of %d = %d %%, Fmax %.1f MHz (%s at %.0f MHz)' % (lu.get('used', 0), lu.get('of', 0), lu.get('pct', 0), use.get('fmax_mhz', 0), 'PASS' if use.get('timing_met') else 'FAIL', use.get('clock_mhz', 27)))
    say('  `test %s` loads it onto the card and runs the ID suite; `test %s sim` runs the same suite on the simulation first' % (full, full))

def c_test(a, say):
    pos, kv, fl = v1.parse_args(a)
    if not pos: return w2.c_test(a, say)
    d, m = v1.find_build(pos[0], kv)
    if m.get('test') != 'idcard2': return w2.c_test(a, say)
    if 'sim' in a:
        say('ID suite on the RTL simulation of this grid (no card; it takes about 15 minutes) ...'); r = subprocess.run([sys.executable, os.path.join(TANG, 'wfid_card_v2.py'), '--sim'], capture_output=True, text=True, cwd=TANG); say((r.stdout + r.stderr).strip()); return
    v1.c_load(a, say); time.sleep(6); port = v1.detect_port(kv)
    if not port: raise CliError('no serial port found (give port=/dev/ttyUSBn)')
    def go(p): return subprocess.run([sys.executable, os.path.join(TANG, 'wfid_card_v2.py'), p], capture_output=True, text=True, cwd=TANG)
    r = go(port); out = r.stdout + r.stderr
    if 'does not answer' in out or ('Traceback' in out and 'AssertionError' in out):
        say('the card did not answer the first time (serial port not ready?); waiting 8 s and trying once more ...'); time.sleep(8); port = v1.detect_port(kv); r = go(port); out = r.stdout + r.stderr
    if 'does not answer' in out or ('Traceback' in out and 'AssertionError' in out):
        say(out.strip()); raise CliError('the card does not answer (not recorded as a test result). Check the port (port=/dev/ttyUSBn: the Tang shows two, the second is the UART) and try `id`')
    say('serial port %s' % port); say(out.strip())
    res = 'PASS' if 'ID TEST RESULT PASS' in out else 'FAIL'
    n = len(m['card_tests']) + 1; m['card_tests'].append({'date': datetime.date.today().strftime('%Y%m%d'), 'time': time.strftime('%H:%M'), 'result': res, 'port': port})
    open(os.path.join(d, 'card_test_%s_%d.txt' % (m['card_tests'][-1]['date'], n)), 'w').write(out); json.dump(m, open(os.path.join(d, m['build'] + '.build.json'), 'w'), indent=1); say('recorded: %s on the card' % res)

ID_HELP = __doc__
def run_command(words, say=print):
    if not words: return
    if words[0] == 'build': return c_build(words[1:], say)
    if words[0] == 'test': return c_test(words[1:], say)
    if words[0] in ('help', '?') and len(words) == 1: say(ID_HELP); say('\nand every wfab v2 command:\n'); return w2.run_command(words, say)
    return w2.run_command(words, say)
def main():
    av = sys.argv[1:]
    try: r = run_command(av)
    except CliError as e: print('error: %s' % e); sys.exit(1)
    sys.exit(0 if r is not False else 1)
if __name__ == '__main__': main()
