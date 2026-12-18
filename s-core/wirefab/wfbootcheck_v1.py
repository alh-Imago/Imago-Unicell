#!/usr/bin/env python3
"""wfbootcheck_v1.py (ledger #2076): read the results of a MULTI-PLAN BOOT build from the card, after `load BUILD`.
  python3 wfbootcheck_v1.py BUILD [port=/dev/ttyUSBn] [store=DIR] [wait=5]
Waits a few seconds (the card runs its plans by itself at power-up and does not need anything sent), checks that the card carries this build (the id), sends the serial commands B and C (gen_grid_v25) and compares, for every plan of the build manifest, the passed flag, the sink word and the second sink word with what was stored in the ROM. Prints PASS/FAIL per plan and overall (LED3 lit = all passed), and records the result in the build folder. Nothing is written to the card."""
import os, sys, json, time, datetime
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); sys.path.insert(0, os.path.join(HERE, 'tang'))
import wfab_cli_v2 as w2
from wfab_cli_v2 import CliError, parse_args, find_build, detect_port
def main(a, say=print):
    pos, kv, fl = parse_args(a)
    if not pos: raise CliError('usage: wfbootcheck_v1.py BUILD [port=/dev/ttyUSBn] [store=DIR] [wait=5]')
    d, m = find_build(pos[0], kv)
    if not m.get('boot'): raise CliError('%s is not a boot build (no boot plans in its manifest)' % m['build'])
    plans = m['boot']['plans']; n = len(plans); port = detect_port(kv)
    if not port: raise CliError('no serial port found (give port=/dev/ttyUSBn)')
    import wfgrid_host_v1 as v1, wfgrid_host_v3 as v3
    time.sleep(float(kv.get('wait', 5)))
    card = v3.Card(v1.Port(port)); ident = card.ident()
    if ident is None: raise CliError('the card does not answer the id: is the build loaded? (`load %s`)' % m['build'])
    if ident['name'] != m['design_name'] or ident['date'].replace('-', '') != m['date']: raise CliError('the card carries %r built %s, this is %r built %s: `load %s` first' % (ident['name'], ident['date'], m['design_name'], m['date'], m['build']))
    rb = card.ask(b'B', 3 + 4 * n); rc = card.ask(b'C', 1 + 4 * n)
    assert rb[0:1] == b'B' and rc[0:1] == b'C', (rb, rc)
    np_, fl_ = rb[1], rb[2]; w = [int.from_bytes(rb[3 + 4 * i:7 + 4 * i], 'big') for i in range(n)]; w2_ = [int.from_bytes(rc[1 + 4 * i:5 + 4 * i], 'big') for i in range(n)]
    say('card on %s, build %s: %d plan(s) in the card, boot finished: %s' % (port, m['build'], np_, 'yes' if fl_ & 0x80 else 'NO'))
    allok = np_ == n and bool(fl_ & 0x80)
    for i, p in enumerate(plans):
        passed = bool(fl_ >> i & 1); okw = w[i] == p['expect']; ok2 = p['expect2'] is None or w2_[i] == p['expect2']; good = passed and okw and ok2; allok &= good
        say('  plan %d %-14s card says %s, sink word 0x%x (expected 0x%x)%s: %s' % (i + 1, p['name'], 'passed' if passed else 'FAILED', w[i], p['expect'], ('' if p['expect2'] is None else ', second sink 0x%x (expected 0x%x)' % (w2_[i], p['expect2'])), 'PASS' if good else 'FAIL'))
    say('RESULT: %s (all %d plans; LED3 should be lit)' % ('PASS' if allok else 'FAIL', n))
    m.setdefault('card_tests', []).append({'date': datetime.date.today().strftime('%Y%m%d'), 'time': time.strftime('%H:%M'), 'result': 'PASS' if allok else 'FAIL', 'port': port, 'kind': 'bootcheck'})
    json.dump(m, open(os.path.join(d, m['build'] + '.build.json'), 'w'), indent=1); say('recorded in the build manifest')
    return allok
if __name__ == '__main__':
    try: sys.exit(0 if main(sys.argv[1:]) else 1)
    except CliError as e: print('error: %s' % e); sys.exit(1)
