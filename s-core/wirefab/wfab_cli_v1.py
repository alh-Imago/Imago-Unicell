#!/usr/bin/env python3
"""wfab_cli_v1.py (ledger #1988): command line for the wirefab builds: choose a TARGET card, a TYPE (pure multiplier or general), for the general type the RATIO of
compute cells to wire cells, and the number of CELLS; it sizes the design against the card (80 % working target of s-core/targets_v1.json), makes a build NAME and DATE, puts
both INTO the design (the card answers the serial command 'I' with them) and keeps everything about the build in a folder in the store. It is the same shape as the S-Core shell
(target / plan(pick) / build / builds / card), so the preloader and the loader, which will be the next CLI, read the same store.

What it can do today:
  pure multiplier  (type mult)    : plan, build (generate, optional simulation, yosys + nextpnr + gowin_pack), load, test on the card, read the id back.  Tang Nano 20K, 2 to 16 bits.
  general          (type general) : plan only (size of a grid of a given ratio and cell count against the card). NO build: there is no general grid top for the Tang yet (it needs
                                    the preloader and loader, which this CLI is the front of); `build general` says so and stops.
Nothing in the sizes is measured for the general type: they are sums of cell sizes (compute cell 550 LUT4, wire cell 177 LUT4 on the Gowin; yosys sizes of the cells, before place and route).
The pure multiplier sizes are measured (8 x 8 = 4,611 LUT4, 16 x 16 = 8,991 LUT4, placed and routed) and extended in a straight line for other sizes (marked "estimate").

The id in the design: 24 bytes = name (16 characters), date (YYYYMMDD, 4 bytes), type (1 = pure multiplier), bits, cells, NB.  The NAME is the key: a loader that reads the id from a card looks the
name (and date) up in the store and gets the full record, `<build>.build.json`: layout (every cell's position and roles), the header sequence, the cell module, the serial protocol, the sizes
and the tool versions.  `design NAME [--json]` prints it (the --json form is what a program reads).

Usage:   python3 wfab_cli_v1.py            interactive (type help)
         python3 wfab_cli_v1.py COMMAND ...  one command and exit
Commands: target | plan | build | builds | design | load | test | id | selftest | help | quit
Store: ~/wfab_builds (or the environment variable WFAB_STORE, or store=DIR on any command)."""
import os, sys, re, json, time, shlex, shutil, subprocess, glob, datetime, tempfile

HERE = os.path.dirname(os.path.abspath(__file__)); TANG = os.path.join(HERE, 'tang'); TARGETS = os.path.join(HERE, '..', 'targets_v1.json')
DEFAULT_STORE = os.path.expanduser('~/wfab_builds')
COST = {'tang_nano_20k': {'compute': 550, 'wire': 177, 'kind': 'LUT4', 'flow': True}, 'kintex_xc7k480t': {'compute': 500, 'wire': 174, 'kind': 'LUT6', 'flow': False}}
MULT_MEASURED = {6: 2758, 10: 4611, 18: 8991}       # cells -> LUT4, placed and routed on the Tang, seed 1 (4 x 4: built by this CLI, ledger #1988; 8 x 8: #1985; 16 x 16: #1986); sizes between or beyond the points are a straight line through the nearest two
MULT_MAX_BITS = 16                                  # gen_tang_v2.py (frames sized for 16 bits; 24 bits needs a wider reply frame)

class CliError(Exception): pass

def load_targets():
    t = json.load(open(TARGETS)); return {k: v for k, v in t.items() if not k.startswith('_')}

def budget(t): return int(t['luts'] * t['target_fraction'])

def mult_luts(cells):
    if cells in MULT_MEASURED: return MULT_MEASURED[cells], 'measured'
    pts = sorted(MULT_MEASURED.items())
    if cells <= pts[0][0]: (c0, l0), (c1, l1) = pts[0], pts[1]
    elif cells >= pts[-1][0]: (c0, l0), (c1, l1) = pts[-2], pts[-1]
    else: (c0, l0), (c1, l1) = [(p, q) for p, q in zip(pts, pts[1:]) if p[0] < cells < q[0]][0]
    return int(round(l0 + (l1 - l0) / float(c1 - c0) * (cells - c0))), 'estimate (straight line through the measured builds of %d and %d cells)' % (c0, c1)

def general_split(cells, ratio):
    a, b = ratio; comp = max(1, int(round(cells * a / float(a + b)))); return comp, cells - comp

def general_luts(cells, ratio, tkey):
    comp, wire = general_split(cells, ratio); c = COST[tkey]; return comp * c['compute'] + wire * c['wire'], comp, wire

def verdict(luts, t):
    if luts <= budget(t): return 'fits within the %d %% working target' % int(100 * t['target_fraction'])
    if luts <= t['luts']: return 'OVER the %d %% working target (%.0f %% of the card): routing gets hard' % (int(100 * t['target_fraction']), 100.0 * luts / t['luts'])
    return 'does NOT fit (%.0f %% of the card)' % (100.0 * luts / t['luts'])

def parse_args(a):
    pos, kv, flags = [], {}, set()
    for x in a:
        if '=' in x: k, v = x.split('=', 1); kv[k] = v
        elif x in ('sim', 'force', '--json', 'largest'): flags.add(x)
        else: pos.append(x)
    return pos, kv, flags

def parse_ratio(text):
    m = re.match(r'^(\d+):(\d+)$', text or '1:2')
    if not m or int(m.group(1)) < 1 or int(m.group(2)) < 0: raise CliError('ratio is COMPUTE:WIRE, like 1:2 (one compute cell to two wire cells, the 1-in-3 layout)')
    return int(m.group(1)), int(m.group(2))

def get_target(kv, tg):
    k = kv.get('target', 'tang_nano_20k'); k = {'tang': 'tang_nano_20k', 'kintex': 'kintex_xc7k480t', 'k7': 'kintex_xc7k480t'}.get(k, k)
    if k not in tg: raise CliError('unknown target %r (target lists them)' % k)
    return k, tg[k]

def store_dir(kv): return os.path.abspath(os.path.expanduser(kv.get('store') or os.environ.get('WFAB_STORE') or DEFAULT_STORE))

# ---------------------------------------------------------------- commands
def c_target(a, say):
    tg = load_targets()
    for k, t in tg.items():
        say('%s  %s' % (k, t['name']))
        say('    %d %s, %d MHz clock, working target %d %% = %d %s; cell sizes used here: compute %d, wire %d (%s)' % (t['luts'], t['lut_kind'], t['clock_mhz'], int(100 * t['target_fraction']), budget(t), COST[k]['kind'], COST[k]['compute'], COST[k]['wire'], 'yosys sizes of the cells, before place and route'))
        say('    this CLI can %s' % ('plan and BUILD the pure multiplier (2 to %d bits); general: plan only' % MULT_MAX_BITS if COST[k]['flow'] else 'PLAN only (no wirefab build flow for this card yet)'))

def c_plan(a, say):
    pos, kv, fl = parse_args(a); tg = load_targets(); tk, t = get_target(kv, tg)
    typ = pos[0] if pos else None
    if typ not in ('mult', 'general'): raise CliError('usage: plan mult bits=N | cells=C   |   plan general cells=C [ratio=1:2]   |   plan largest mult|general [ratio=1:2]   (add target=tang|kintex)')
    if typ == 'mult' and tk != 'tang_nano_20k': raise CliError('the multiplier sizes are measured on the Tang only; the Kintex has no wirefab build')
    if 'largest' in fl or (len(pos) > 1 and pos[1] == 'largest'):
        if typ == 'mult':
            bits = 2
            while mult_luts(bits + 1 + 2)[0] <= budget(t): bits += 1
            say('largest pure multiplier under the %d %% target on the %s: about %d bits (%d cells, %d %s, %s)' % (int(100 * t['target_fraction']), t['name'], bits, bits + 2, mult_luts(bits + 2)[0], t['lut_kind'], mult_luts(bits + 2)[1]))
            if bits > MULT_MAX_BITS: say('  the generator stops at %d bits today (a wider reply frame is needed above that), so %d is the largest that can be built now' % (MULT_MAX_BITS, MULT_MAX_BITS))
        else:
            r = parse_ratio(kv.get('ratio')); c = 2
            while general_luts(c + 1, r, tk)[0] <= budget(t): c += 1
            l, comp, wire = general_luts(c, r, tk)
            say('largest general grid at ratio %d:%d under the %d %% target on the %s: %d cells = %d compute + %d wire, about %d %s (%.0f %%) [sum of cell sizes, NOT built, loader and I/O logic not counted]' % (r[0], r[1], int(100 * t['target_fraction']), t['name'], c, comp, wire, l, t['lut_kind'], 100.0 * l / t['luts']))
        return
    if typ == 'mult':
        if 'bits' in kv: bits = int(kv['bits']); cells = bits + 2
        elif 'cells' in kv: cells = int(kv['cells']); bits = cells - 2
        else: raise CliError('give bits=N or cells=C')
        if bits < 2: raise CliError('at least 2 bits')
        l, how = mult_luts(cells)
        say('pure multiplier %d x %d: %d cells (%d compute cells carrying the adders + sources and sink), about %d %s = %.1f %% of the %s [%s]' % (bits, bits, cells, bits - 1, l, t['lut_kind'], 100.0 * l / t['luts'], t['name'], how))
        say('  ' + verdict(l, t) + ('; the generator builds up to %d bits today' % MULT_MAX_BITS if bits > MULT_MAX_BITS else ''))
    else:
        if 'cells' not in kv: raise CliError('give cells=C (and ratio=COMPUTE:WIRE, default 1:2)')
        r = parse_ratio(kv.get('ratio')); cells = int(kv['cells']); l, comp, wire = general_luts(cells, r, tk)
        say('general grid, ratio %d:%d, %d cells = %d compute + %d wire: about %d %s = %.1f %% of the %s [sum of cell sizes (compute %d, wire %d), NOT built; loader, serial link and I/O logic not counted]' % (r[0], r[1], cells, comp, wire, l, t['lut_kind'], 100.0 * l / t['luts'], t['name'], COST[tk]['compute'], COST[tk]['wire']))
        say('  ' + verdict(l, t)); say('  `build general` is not available yet: there is no general grid top for the Tang (it needs the preloader and loader)')

def tools_missing():
    need = ['yosys', 'gowin_pack']; miss = [x for x in need if not shutil.which(x)]
    if not any(shutil.which(x) for x in ('nextpnr-himbaechel', 'nextpnr-himbaechel-gowin', 'yowasp-nextpnr-himbaechel-gowin')): miss.append('nextpnr-himbaechel-gowin')
    return miss

def git_state():
    try:
        c = subprocess.run(['git', '-C', HERE, 'rev-parse', '--short', 'HEAD'], capture_output=True, text=True).stdout.strip()
        d = bool(subprocess.run(['git', '-C', HERE, 'status', '--porcelain'], capture_output=True, text=True).stdout.strip()); return c, d
    except OSError: return '', False

def parse_usage(path):
    u = {}
    for ln in open(path):
        m = re.search(r'(LUT4|ALU|DFF|IOB):\s+(\d+)/\s*(\d+)\s+(\d+)%', ln)
        if m: u[m.group(1)] = {'used': int(m.group(2)), 'of': int(m.group(3)), 'pct': int(m.group(4))}
        m = re.search(r"Max frequency for clock '\w+': ([\d.]+) MHz \((PASS|FAIL) at ([\d.]+) MHz\)", ln)
        if m: u['fmax_mhz'] = float(m.group(1)); u['timing_met'] = m.group(2) == 'PASS'; u['clock_mhz'] = float(m.group(3))
    return u

def c_build(a, say):
    pos, kv, fl = parse_args(a); tg = load_targets(); tk, t = get_target(kv, tg)
    typ = pos[0] if pos else None
    if typ == 'general': raise CliError('build general: not available yet. There is no general grid top for the Tang: it needs the preloader (placement of a program onto the grid) and the loader (the header sequence). `plan general` sizes it. The build of the pure multiplier is `build mult bits=N`.')
    if typ != 'mult': raise CliError('usage: build mult bits=N | cells=C [name=NAME] [note=TEXT] [sim] [force] [seed=N] [date=YYYYMMDD] [store=DIR]')
    if tk != 'tang_nano_20k': raise CliError('the open flow builds for the Tang Nano 20K only')
    bits = int(kv['bits']) if 'bits' in kv else (int(kv['cells']) - 2 if 'cells' in kv else None)
    if bits is None: raise CliError('give bits=N or cells=C')
    if not 2 <= bits <= MULT_MAX_BITS: raise CliError('the generator builds 2 to %d bits' % MULT_MAX_BITS)
    cells = bits + 2; l, how = mult_luts(cells); shape = 'wfm%d' % bits
    dname = kv.get('name', shape)
    if not (0 < len(dname) <= 16 and all(32 <= ord(ch) < 127 for ch in dname)): raise CliError('name= is 1 to 16 printable ASCII characters (it is stored in the design)')
    date = kv.get('date') or datetime.date.today().strftime('%Y%m%d')
    if not re.match(r'^20\d{6}$', date): raise CliError('date=YYYYMMDD')
    store = store_dir(kv); full = '%s_%s' % (shape, date); k = 2
    while os.path.exists(os.path.join(store, full)): full = '%s_%s_%d' % (shape, date, k); k += 1
    miss = tools_missing() + ([] if not 'sim' in fl or shutil.which('iverilog') else ['iverilog'])
    say('build %s: pure multiplier %d x %d, %d cells, design name %r, date %s, target %s' % (full, bits, bits, cells, dname, date, t['name']))
    say('  size before the build: about %d %s = %.1f %% [%s]; %s' % (l, t['lut_kind'], 100.0 * l / t['luts'], how, verdict(l, t)))
    if miss: raise CliError('missing tools: %s (the open flow needs yosys, nextpnr-himbaechel-gowin and gowin_pack from apycula; iverilog only for `sim`)' % ', '.join(miss))
    if l > budget(t) and 'force' not in fl: raise CliError('over the working target; add `force` to build it anyway')
    d = os.path.join(store, full); os.makedirs(d)
    r = subprocess.run([sys.executable, os.path.join(TANG, 'gen_tang_v2.py'), str(bits), '--out', d, '--name', dname, '--date', date, '--type', '1'], capture_output=True, text=True)
    if r.returncode: shutil.rmtree(d); raise CliError('generator failed: ' + r.stderr.strip().splitlines()[-1])
    say('  generated: %s' % d); sim = None
    if 'sim' in fl:
        say('  simulating (iverilog, serial level%s) ...' % ('; this takes several minutes for the larger sizes' if bits > 8 else ''))
        R = os.path.join(HERE, 'rtl'); src = [os.path.join(R, f) for f in ('wf_mut2_v7.v', 'wf_func_v5.v', 'wf_cell_v5.v', 'wf_cell_v4.v', 'wf_nodes_v4.v')]
        top = 'wfmult%d' % bits
        c = subprocess.run(['iverilog', '-g2012', '-o', os.path.join(d, 't.vvp'), '-I' + R, '-I' + d, os.path.join(d, 'tb_%s.v' % top), os.path.join(d, 'board_top_%s.v' % top), os.path.join(d, 'board_uart_rx.v'), os.path.join(d, 'board_uart_tx.v')] + src, capture_output=True, text=True)
        if c.returncode: raise CliError('simulation would not compile: ' + c.stderr.strip()[:300])
        out = subprocess.run(['vvp', os.path.join(d, 't.vvp')], capture_output=True, text=True).stdout; open(os.path.join(d, 'sim_%s.txt' % top), 'w').write(out)
        m = re.search(r'RESULT tb_\w+ : (PASS|FAIL)\s+errors=(\d+)', out); sim = {'result': m.group(1) if m else 'NO RESULT', 'errors': int(m.group(2)) if m else None}
        say('  simulation: %s%s' % (sim['result'], (', ' + [x for x in out.splitlines() if x.startswith('I reply')][0]) if 'I reply' in out else ''))
        os.remove(os.path.join(d, 't.vvp'))
        if sim['result'] != 'PASS': raise CliError('the simulation did not pass (see %s); nothing built' % os.path.join(d, 'sim_%s.txt' % top))
    else: say('  not simulated in this run (add `sim`)')
    say('  building (yosys, nextpnr, gowin_pack; a minute or two) ...')
    seed = kv.get('seed', '1'); b = subprocess.run(['sh', os.path.join(TANG, 'build_wfmult_v2.sh'), d, seed], capture_output=True, text=True)
    open(os.path.join(d, 'build_log.txt'), 'w').write(b.stdout + '\n' + b.stderr)
    top = 'wfmult%d' % bits; usage_path = os.path.join(d, top + '.usage.txt'); fs = os.path.join(d, top + '.fs')
    use = parse_usage(usage_path) if os.path.exists(usage_path) else {}
    c, dirty = git_state(); idj = json.load(open(os.path.join(d, 'build_id.json')))
    ver = lambda cmd: (subprocess.run(cmd, capture_output=True, text=True).stdout or subprocess.run(cmd, capture_output=True, text=True).stderr).strip().splitlines()[:1]
    man = {'format': 1, 'build': full, 'design_name': dname, 'note': kv.get('note', ''), 'date': date, 'type': 'mult', 'bits': bits, 'cells': cells, 'NB': 0, 'target': tk, 'seed': int(seed),
           'generator': 'tang/gen_tang_v2.py', 'cell_module': idj['cell_module'], 'software_commit': c, 'software_modified': dirty, 'yosys': ver(['yosys', '-V']), 'predicted_luts': l, 'prediction': how,
           'simulated': sim, 'usage': use, 'bitstream': (full + '.fs') if os.path.exists(fs) else None, 'layout': idj['layout'], 'headers': idj['headers'], 'serial': idj['serial'], 'card_tests': []}
    if os.path.exists(fs): shutil.move(fs, os.path.join(d, full + '.fs'))
    json.dump(man, open(os.path.join(d, full + '.build.json'), 'w'), indent=1)
    if not man['bitstream']: raise CliError('the build did not produce a bitstream; the log is %s' % os.path.join(d, 'build_log.txt'))
    lu = use.get('LUT4', {}); say('  done: %d LUT4 of %d = %d %% (predicted %d), Fmax %.1f MHz (%s at %.0f MHz)' % (lu.get('used', 0), lu.get('of', 0), lu.get('pct', 0), l, use.get('fmax_mhz', 0), 'PASS' if use.get('timing_met') else 'FAIL', use.get('clock_mhz', 27)))
    say('  bitstream %s' % os.path.join(d, full + '.fs')); say('  `load %s` puts it on the card, `test %s` loads and runs the card test; the design says "%s" %s when asked (`id`)' % (full, full, dname, date))

def read_builds(store):
    out = []
    for p in sorted(glob.glob(os.path.join(store, '*', '*.build.json'))):
        try: out.append((os.path.dirname(p), json.load(open(p))))
        except (OSError, ValueError): pass
    return out

def c_builds(a, say):
    pos, kv, fl = parse_args(a); store = store_dir(kv); bl = read_builds(store)
    if not bl: return say('no builds in %s' % store)
    say('%-22s %-16s %-9s %-6s %-8s %-9s %-9s %-4s %s' % ('build', 'design name', 'date', 'cells', 'LUT4', 'Fmax', 'sim', 'bit', 'card tests'))
    for d, m in bl:
        u = m.get('usage', {}).get('LUT4', {}); ct = m.get('card_tests', []); s = (m.get('simulated') or {}).get('result', '-')
        say('%-22s %-16s %-9s %-6d %-8s %-9s %-9s %-4s %s' % (m['build'], m['design_name'], m['date'], m['cells'], ('%d (%d%%)' % (u['used'], u['pct'])) if u else '?', ('%.0f MHz' % m['usage']['fmax_mhz']) if 'fmax_mhz' in m.get('usage', {}) else '?', s, 'yes' if m.get('bitstream') else 'no', ', '.join('%s %s' % (x['date'], x['result']) for x in ct[-2:]) or 'none'))

def find_build(text, kv):
    store = store_dir(kv); bl = read_builds(store)
    for d, m in bl:
        if text in (m['build'], m['design_name']): return d, m
    pre = [(d, m) for d, m in bl if m['build'].startswith(text)]
    if len(pre) == 1: return pre[0]
    raise CliError('no build %r in %s (`builds` lists them)' % (text, store))

def c_design(a, say):
    pos, kv, fl = parse_args(a)
    if not pos: raise CliError('usage: design NAME [--json]   (NAME is the build name, or the name the design carries)')
    d, m = find_build(pos[0], kv)
    if '--json' in fl: return say(json.dumps(m, indent=1))
    say('%s   design name %r, date %s, %s %d x %d, %d cells, NB=%d, cell %s, target %s' % (m['build'], m['design_name'], m['date'], m['type'], m['bits'], m['bits'], m['cells'], m['NB'], m['cell_module'], m['target']))
    for c in m['layout']: say('  cell %2d at (q=%d, r=%d): %s' % (c['cell'], c['q'], c['r'], ', '.join('%s%s' % (x[0], x[1] if len(x) > 1 else '') for x in c['roles'])))
    say('  %d headers (source or core -> core or sink), in the order the loader sends them:' % len(m['headers']))
    say('  ' + '  '.join('%d:%s%d>%s%d%s' % (i, h[0], h[1], h[2], h[3], h[4]) for i, h in enumerate(m['headers'])))
    u = m.get('usage', {}).get('LUT4')
    if u: say('  placed and routed: %d LUT4 (%d %%), Fmax %.1f MHz; software %s%s' % (u['used'], u['pct'], m['usage'].get('fmax_mhz', 0), m['software_commit'], ' + local changes' if m['software_modified'] else ''))
    say('  serial: ' + '; '.join('%s: %s' % kv_ for kv_ in m['serial'].items()))

def detect_port(kv):
    if kv.get('port'): return kv['port']
    p = sorted(glob.glob('/dev/ttyUSB*'), key=lambda s: int(re.sub(r'\D', '', s) or 0)); return p[-1] if p else None

def c_load(a, say):
    pos, kv, fl = parse_args(a)
    if not pos: raise CliError('usage: load NAME')
    d, m = find_build(pos[0], kv)
    if m['target'] != 'tang_nano_20k': raise CliError('this build is for %s' % m['target'])
    if not m.get('bitstream'): raise CliError('this build has no bitstream')
    if not shutil.which('openFPGALoader'): raise CliError('openFPGALoader not found')
    say('loading %s (design "%s", %s) onto the Tang Nano 20K (SRAM) ...' % (m['build'], m['design_name'], m['date']))
    r = subprocess.run(['openFPGALoader', '-b', 'tangnano20k', os.path.join(d, m['bitstream'])], capture_output=True, text=True)
    if r.returncode: raise CliError('load failed: ' + (r.stdout + r.stderr).strip()[-300:])
    say('loaded; wait a few seconds for the serial port, then `id` or `test`')

def run_host(args):
    r = subprocess.run([sys.executable, os.path.join(TANG, 'wfmult_host_v2.py')] + args, capture_output=True, text=True, cwd=TANG); return r.returncode, r.stdout + r.stderr

def c_id(a, say):
    pos, kv, fl = parse_args(a); port = detect_port(kv)
    if not port: raise CliError('no serial port found (give port=/dev/ttyUSBn)')
    rc, out = run_host(['--id', port]); line = out.strip().splitlines()[-1] if out.strip() else ''
    say('card on %s: %s' % (port, line))
    m = re.match(r'^(\S.*?)\s{2}built (\S+)\s{2}', line)
    if not m: return
    nm, dt = m.group(1), m.group(2).replace('-', '')
    hits = [(d, b) for d, b in read_builds(store_dir(kv)) if b['design_name'] == nm and (dt == 'none' or b['date'] == dt)]
    if hits: say('  matches build %s in the store (`design %s` prints its layout and headers)' % (hits[-1][1]['build'], hits[-1][1]['build']))
    else: say('  no build in the store has this design name and date (a build made on another machine, or a v1 build)')

def c_test(a, say):
    pos, kv, fl = parse_args(a)
    if not pos: raise CliError('usage: test NAME   (loads it and runs the host test on the card)')
    c_load(a, say); time.sleep(4); port = detect_port(kv)
    if not port: raise CliError('no serial port found (give port=/dev/ttyUSBn)')
    say('serial port %s; running the card test (about a minute for 8 bits, a few seconds more for 16) ...' % port)
    rc, out = run_host([port] + (['--quick'] if 'quick' in a else [])); say(out.strip())
    d, m = find_build(pos[0], kv); res = 'PASS' if 'RESULT: PASS' in out else 'FAIL'
    m['card_tests'].append({'date': datetime.date.today().strftime('%Y%m%d'), 'time': time.strftime('%H:%M'), 'result': res, 'port': port}); open(os.path.join(d, 'card_test_%s_%s.txt' % (m['card_tests'][-1]['date'], len(m['card_tests'])) ), 'w').write(out)
    json.dump(m, open(os.path.join(d, m['build'] + '.build.json'), 'w'), indent=1); say('recorded: %s on the card' % res)

def c_selftest(a, say):
    tg = load_targets(); t = tg['tang_nano_20k']; ok = True
    def chk(c, msg):
        nonlocal ok; ok &= bool(c); say(('ok   ' if c else 'FAIL ') + msg)
    chk(mult_luts(18) == (8991, 'measured'), '16 x 16 = 18 cells = 8,991 LUT4 measured')
    chk(mult_luts(14)[1].startswith('estimate') and 4611 < mult_luts(14)[0] < 8991, '12 x 12 is an estimate between the 8 x 8 and the 16 x 16 (%d LUT4)' % mult_luts(14)[0])
    chk(budget(t) == 16588, 'Tang 80 %% budget = %d LUT4' % budget(t))
    l, comp, wire = general_luts(54, (1, 2), 'tang_nano_20k'); chk((comp, wire, l) == (18, 36, 16272), 'general 54 cells 1:2 -> 18 compute + 36 wire = %d LUT4' % l)
    chk('fits' in verdict(l, t), 'and that fits the 80 % target')
    chk('OVER' in verdict(general_luts(57, (1, 2), 'tang_nano_20k')[0], t), '57 cells at 1:2 is over the target')
    tmp = tempfile.mkdtemp(); r = subprocess.run([sys.executable, os.path.join(TANG, 'gen_tang_v2.py'), '4', '--out', tmp, '--name', 'selftest', '--date', '20261214'], capture_output=True, text=True)
    j = json.load(open(os.path.join(tmp, 'build_id.json'))); h = bytes.fromhex(j['id_hex'])
    chk(r.returncode == 0 and h[:16].rstrip(b'\0') == b'selftest' and int.from_bytes(h[16:20], 'big') == 20261214 and h[21] == 4 and h[22] == 6, 'the generator puts name, date, bits and cells into the id (%s)' % j['id_hex'])
    chk('8\'h49' in open(os.path.join(tmp, 'board_top_wfmult4.v')).read() and ("192'h" + j['id_hex']) in open(os.path.join(tmp, 'board_top_wfmult4.v')).read(), 'and the Verilog answers the I command with it')
    chk(len(j['layout']) == 6 and len(j['headers']) == 7, 'the record carries the layout (6 cells) and the header sequence (7)')
    shutil.rmtree(tmp); say('RESULT: ' + ('all passed' if ok else 'FAILED')); return ok

COMMANDS = {'target': c_target, 'plan': c_plan, 'pick': c_plan, 'fit': c_plan, 'build': c_build, 'builds': c_builds, 'design': c_design, 'load': c_load, 'test': c_test, 'id': c_id, 'selftest': c_selftest}

HELP_FILE = os.path.join(HERE, 'wfab_help_v1.txt')

def help_text(topic=None):
    """help text from wfab_help_v1.txt: sections start with a line `== name ==`; `help` prints the first section (the index), `help build` the build section"""
    try: txt = open(HELP_FILE).read()
    except OSError: return 'the help file %s is missing; the manual is WFAB_MANUAL_v1.md' % HELP_FILE
    secs = {}; cur = None
    for ln in txt.splitlines():
        m = re.match(r'^== (\S+) ==\s*$', ln)
        if m: cur = m.group(1); secs[cur] = []
        elif cur: secs[cur].append(ln)
    if topic is None: topic = 'index'
    topic = {'pick': 'plan', 'fit': 'plan'}.get(topic, topic)
    if topic not in secs: return 'no help for %r. Topics: %s' % (topic, ', '.join(secs))
    return '\n'.join(secs[topic]).strip('\n')

def run_command(words, say=print):
    if not words: return
    c = words[0]
    if c in ('help', '?'): return say(help_text(words[1] if len(words) > 1 else None))
    if c in ('quit', 'exit'): raise EOFError
    if c not in COMMANDS: raise CliError('unknown command %r (help)' % c)
    r = COMMANDS[c](words[1:], say); return r

def main():
    av = sys.argv[1:]
    if av:
        try: r = run_command(av)
        except CliError as e: print('error: %s' % e); sys.exit(1)
        sys.exit(0 if r is not False else 1)
    print('wfab: wirefab builds. help lists the commands; the store is %s' % store_dir({}))
    while True:
        try: line = input('wfab> ')
        except (EOFError, KeyboardInterrupt): print(); break
        try: run_command(shlex.split(line))
        except EOFError: break
        except CliError as e: print('error: %s' % e)
        except (ValueError, KeyError) as e: print('error: %s' % e)

if __name__ == '__main__': main()
