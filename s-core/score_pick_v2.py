#!/usr/bin/env python3
"""score_pick_v2.py (ledger #1665): score_pick_v1.py with a FITTED size estimate for shapes inside the range of measured shapes of the same unit width (see `fitted`); everything else is v1 unchanged.
score_pick_v1.py - the build picker, Kintex side (ledger #1642; PICKER_SCOPE_v1.md stages 1 and 2).  No card and no tools are needed.
Given a card and a size (blocks, slices per block, fusion unit lanes and count, code words per block, multiply LEVEL) it says
  - whether the numbers are legal for the recipe,
  - how many LUTs the design is expected to take and how far to trust that (an estimate scaled from the nearest MEASURED build; the error is measured by leaving each
    measured build out in turn, see `loo_errors`),
  - whether that fits the card's 80 % working target,
  - the exact commands that make it (the recipe is NOT copied: k7/make_mb_v17.py, which wrote every build so far, is what the commands call),
and the inverse: the largest number of blocks (or slices) that still fits.
The size model of make_manifest_v6.predict (1,042 + 3,151 x blocks + 674 x slices, + fusion units) underestimates the later levels and the code store (the hs8 build took 266,375 LUTs,
the model said 238,794), so the estimate adds two measured terms: LEVEL_FACTOR x blocks x (LEVEL_A + LEVEL_B x slices) for the level, and IMEM_PER_WORD_BLOCK per code word per block.
Nothing here is a promise: every number it prints says whether it is measured, scaled or only modelled."""
import os, re, sys, json, math
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import make_manifest_v6 as MM

LEVELS = {0: 'hk', 1: 'hm', 2: 'hq', 3: 'hp', 4: 'hr', 5: 'hs'}
LEVEL_TEXT = {0: 'no multiplier, no byte stores', 1: 'multiply unit (low half)', 2: 'multiply unit with the high half (64-bit product)', 3: 'plus the byte-store unit and byte/halfword loads',
              4: 'plus byte/halfword loads on fused tasks', 5: 'plus misalignment traps (cause 6, 7)'}
NAME_RE = re.compile(r'^h([a-z])(\d+)s(\d+)u(\d+)n(\d+)(?:i(\d+))?$')
LETTER_LEVEL = {v[1]: k for k, v in LEVELS.items()}          # k -> 0, m -> 1, q -> 2, p -> 3, r -> 4, s -> 5
LETTER_LEVEL['j'] = 0                                         # the hj line is the level-0 design of the earlier chain; treated as level 0
# measured level cost (#1598, #1602, #1608): per block, A + B x slices, scaled by the factor of the level (p = 1).  Fitted on hp4s16 (+5,230 over hk) and hp8s32 (+16,222), r and s scaled from hp8s32.
LEVEL_A, LEVEL_B = 587.5, 45.0
LEVEL_FACTOR = {0: 0.0, 1: None, 2: None, 3: 1.0, 4: 265289 - 246006.0, 5: 266375 - 246006.0}      # r and s filled below
LEVEL_FACTOR[4] = (265289 - 246006.0) / (262228 - 246006.0); LEVEL_FACTOR[5] = (266375 - 246006.0) / (262228 - 246006.0)
IMEM_PER_WORD_BLOCK = (69337 - 67840) / (4.0 * (1024 - 128))      # hj4s16u16n1: i1024 against i128 (#1522 line); one pair, so one code-store figure
FIT_FRACTION = 0.8                                                  # the working target of targets_v1.json for the Kintex card
KINTEX_LUTS = 298600

def card_limits():
    t = json.load(open(os.path.join(HERE, 'targets_v1.json')))['kintex_xc7k480t']
    return t

def parse_name(name):
    g = NAME_RE.match(name)
    if not g or g.group(1) not in LETTER_LEVEL: return None
    w = int(g.group(4)); return dict(name=name, level=LETTER_LEVEL[g.group(1)], nb=int(g.group(2)), s=int(g.group(3)), w=w, nu=int(g.group(5)), imem=int(g.group(6) or 128))

def measured():
    """the measured builds of builds_measured_v1.json that parse as Kintex builds, with their LUT counts"""
    out = []
    for k, v in json.load(open(os.path.join(HERE, 'builds_measured_v1.json'))).items():
        if k.startswith('_') or not v.get('luts'): continue
        p = parse_name(k)
        if p: p['luts'] = v['luts']; p['setup_ns'] = v.get('setup_ns'); out.append(p)
    return out

def _ulw(w): return 0 if w == 1 else w.bit_length() - 1

def model(nb, s, w, nu):
    lo, hi, kind = MM.predict(nb, s, _ulw(w), nu)
    return (None if hi is None else (lo + hi) / 2.0), kind

def level_delta(level, nb, s):
    f = LEVEL_FACTOR.get(level)
    return None if f is None else f * nb * (LEVEL_A + LEVEL_B * s)

def imem_term(nb, imem): return IMEM_PER_WORD_BLOCK * nb * (imem - 128)

FIT_MIN_SHAPES = 3           # 3 constants: with exactly 3 shapes the fit is exact (no residual to look at); with more, the residual is shown by loo_errors
def _shape_key(r): return (r['nb'], r['s'])
def fitted(nb, s, w, nu, imem, level, refs):
    """-> (luts, how) from a least-squares fit  a + b x blocks + c x blocks x slices  over the measured SHAPES (blocks, slices) of the same unit width and count, after taking
    away the level and code-store terms of each build (the same two terms as v1); None when there are fewer than FIT_MIN_SHAPES (3) shapes, or the target lies outside half to twice the
    measured range of blocks x slices (then v1's scaling from the nearest build is used instead).  Builds of one shape (hj / hk / hp at 4 x 16) are averaged first, so a shape counts once."""
    ld = level_delta(level, nb, s)
    if ld is None: return None
    ys = {}
    for r in refs:
        if r['w'] != w or r['nu'] != nu or r['name'].startswith('hh'): continue
        l = level_delta(r['level'], r['nb'], r['s'])
        if l is None: continue
        ys.setdefault(_shape_key(r), []).append(r['luts'] - l - imem_term(r['nb'], r['imem']))
    if len(ys) < FIT_MIN_SHAPES: return None
    prod = [k[0] * k[1] for k in ys]
    if not (min(prod) / 2.0 <= nb * s <= max(prod) * 2.0): return None
    ks = sorted(ys); A = [[1.0, k[0], k[0] * k[1]] for k in ks]; b = [sum(ys[k]) / len(ys[k]) for k in ks]
    # normal equations (3 unknowns), solved by Cramer's rule so no package is needed
    AtA = [[sum(A[i][p] * A[i][q] for i in range(len(A))) for q in range(3)] for p in range(3)]; Atb = [sum(A[i][p] * b[i] for i in range(len(A))) for p in range(3)]
    def det(m): return (m[0][0] * (m[1][1] * m[2][2] - m[1][2] * m[2][1]) - m[0][1] * (m[1][0] * m[2][2] - m[1][2] * m[2][0]) + m[0][2] * (m[1][0] * m[2][1] - m[1][1] * m[2][0]))
    D = det(AtA)
    if abs(D) < 1e-9: return None
    c = []
    for j in range(3):
        m = [row[:] for row in AtA]
        for i in range(3): m[i][j] = Atb[i]
        c.append(det(m) / D)
    luts = c[0] + c[1] * nb + c[2] * nb * s + ld + imem_term(nb, imem)
    return luts, 'fitted on the %d measured shapes with %d-lane units (constant %d, per block %d, per block-slice %d LUTs) plus the level and code-store terms' % (len(ks), w, round(c[0]), round(c[1]), round(c[2]))

def estimate(nb, s, w, nu, imem, level, refs=None):
    """-> dict(luts, how, trust).  trust: 'measured' (the same build), 'scaled' (from a measured build of the same unit width), 'model' (no usable measured build)"""
    refs = measured() if refs is None else refs
    for r in refs:
        if (r['nb'], r['s'], r['w'], r['nu'], r['imem'], r['level']) == (nb, s, w, nu, imem, level):
            return dict(luts=r['luts'], how='measured: %s' % r['name'], trust='measured')
    ft = fitted(nb, s, w, nu, imem, level, refs)
    if ft: return dict(luts=int(round(ft[0])), how=ft[1], trust='fitted')
    m, kind = model(nb, s, w, nu)
    ld = level_delta(level, nb, s)
    if m is None: return dict(luts=None, how='no estimate: ' + kind, trust='none')
    best = None
    for r in refs:
        if r['w'] != w or r['nu'] != nu or r['name'].startswith('hh'): continue
        mr, _ = model(r['nb'], r['s'], r['w'], r['nu']); ldr = level_delta(r['level'], r['nb'], r['s'])
        if mr is None or ldr is None: continue
        dist = abs(math.log(nb * s) - math.log(r['nb'] * r['s'])) + 0.2 * abs(math.log(nb) - math.log(r['nb']))
        base = r['luts'] - ldr - imem_term(r['nb'], r['imem']) - mr                    # what the model does not know about the level-0 design at this reference
        if best is None or dist < best[0]: best = (dist, r, base)
    if best is None or ld is None:
        if ld is None: return dict(luts=None, how='no estimate: level %d (%s) has no measured build to scale from' % (level, LEVELS[level]), trust='none')
        return dict(luts=int(round(m + ld + imem_term(nb, imem))), how='model only (%s) plus the measured level and code-store terms; no measured build with %d-lane units' % (kind, w), trust='model')
    dist, r, base = best
    return dict(luts=int(round(m + base + ld + imem_term(nb, imem))), how='scaled from the measured %s (%d LUTs): model difference plus the level and code-store terms' % (r['name'], r['luts']), trust='scaled')

def loo_errors():
    """leave each measured build (not hh) out and estimate it from the others -> list of (name, measured, estimated, error %, how)"""
    allm = measured(); out = []
    for r in allm:
        if r['name'].startswith('hh'): continue
        key = lambda x: (x['nb'], x['s'], x['w'], x['nu'])
        rest = [x for x in allm if key(x) != key(r)]      # v2: every build of the same blocks x slices x unit is left out (hj / hk / hp / hs of one shape are not independent tests)
        e = estimate(r['nb'], r['s'], r['w'], r['nu'], r['imem'], r['level'], refs=rest)
        if e['luts'] is not None: out.append((r['name'], r['luts'], e['luts'], 100.0 * (e['luts'] - r['luts']) / r['luts'], e['trust']))
    return out

def fit(nb, s, w, nu, imem, level):
    """-> dict with the estimate and its verdict against the 80 % working target of the Kintex card"""
    e = estimate(nb, s, w, nu, imem, level)
    lim = int(KINTEX_LUTS * FIT_FRACTION)
    if e['luts'] is None: e.update(verdict='unknown', frac=None, limit=lim); return e
    e['frac'] = e['luts'] / float(KINTEX_LUTS); e['limit'] = lim
    e['verdict'] = 'fits' if e['luts'] <= lim else 'does not fit the 80 % target'
    return e

def largest(s, w, nu, imem, level, max_blocks=64):
    """the most blocks of s slices that still fit the 80 % target (the inverse search); None if not even 1 fits or there is no estimate"""
    best = None
    for nb in range(1, max_blocks + 1):
        f = fit(nb, s, w, nu, imem, level)
        if f['luts'] is None: return None
        if f['verdict'] == 'fits': best = (nb, f['luts'])
        else: break
    return best

if __name__ == '__main__':
    for args in [(8, 32, 32, 1, 1024, 5), (8, 32, 32, 1, 1024, 3), (12, 32, 32, 1, 1024, 5), (16, 16, 16, 1, 1024, 5), (8, 16, 16, 1, 1024, 5), (8, 32, 8, 1, 1024, 5)]:
        f = fit(*args); print(args, f['luts'], f['verdict'], f['trust'])
    for s in (16, 32): print('largest blocks at', s, 'slices, 32-lane unit, level 5:', largest(s, 32, 1, 1024, 5))

# ---- recipe (stage 2) -------------------------------------------------------------------------------------------------------------------------------------
def recipe():
    return json.load(open(os.path.join(HERE, 'pick_recipe_v1.json')))

def project_name(level, nb, s, w, nu, imem):
    return 'sc_k7_%s%ds%du%dn%di%d' % (LEVELS[level], nb, s, w, nu, imem)

def short_name(level, nb, s, w, nu, imem):
    return '%s%ds%du%dn%di%d' % (LEVELS[level], nb, s, w, nu, imem)

def recipe_sources(level, w):
    """the ADDITIONAL_SOURCES list (without rtl/ and .sv) in the order the generator writes it, from the recipe record"""
    R = recipe(); L = R['levels'][str(level)]
    units = [u.replace('{W}', str(w)) for u in L['unit_files']] if w > 1 else []
    return [L['core'], L['dispatcher'], L['search']] + units + R['common'][:1] + R['common'][1:4] + R['common'][4:] + [L['block'], L['top']]

def generator_sources(level, nb, s, w, nu, imem, workdir):
    """run the REAL generator (a copy in workdir) and read the source list back from the Makefile it wrote; this is the check, not the recipe"""
    import shutil, subprocess
    os.makedirs(os.path.join(workdir, 'k7'), exist_ok=True)
    for f in ('k7/make_mb_v17.py', 'k7/Makefile.v2', 'make_manifest_v6.py', 'targets_v1.json', 'builds_measured_v1.json'):
        shutil.copy(os.path.join(HERE, f), os.path.join(workdir, f))
    ulw = _ulw(w)
    r = subprocess.run([sys.executable, os.path.join(workdir, 'k7', 'make_mb_v17.py'), str(nb), str(s), str(ulw), str(nu), str(imem), str(level)], capture_output=True, text=True, cwd=os.path.join(workdir, 'k7'))
    if r.returncode: raise RuntimeError('make_mb_v17.py failed: ' + r.stderr[-300:])
    mk = os.path.join(workdir, 'k7', 'Makefile.%s%d_s%d_u%d_n%d_i%d' % (LEVELS[level], nb, s, w, max(nu, 1) if w == 1 else nu, imem))
    for line in open(mk):
        if line.startswith('ADDITIONAL_SOURCES'):
            return [x[4:-3] for x in line.split('=', 1)[1].split()]
    raise RuntimeError('no ADDITIONAL_SOURCES in ' + mk)

def check_recipe(workdir):
    """-> list of (level, width, ok, recipe list, generator list) for every level and width"""
    out = []
    for level in range(6):
        for w in (1, 2, 4, 8, 16, 32):
            g = generator_sources(level, 2, 4, w, 1, 128, workdir); rc = recipe_sources(level, w)
            out.append((level, w, g == rc, rc, g))
    return out

def missing_files(level, w):
    """recipe files that do not exist in s-core/ or s-core/fpga/ (none expected)"""
    out = []
    for f in recipe_sources(level, w):
        if not (os.path.exists(os.path.join(HERE, f + '.v')) or os.path.exists(os.path.join(HERE, 'fpga', f + '.v'))): out.append(f)
    return out

# ---- legality and the commands (stage 2) -------------------------------------------------------------------------------------------------------------------
UNIT_WIDTHS = (1, 4, 8, 16, 32)          # 2 lanes: the generator writes a Makefile for it but uc_unit*2 files do not exist in the repo (found by check_recipe, #1642)

def legal(nb, s, w, nu, imem, level):
    """-> list of reasons the numbers cannot be built (empty = legal)"""
    why = []
    if level not in LEVELS: why.append('level %s is not 0 to 5' % level)
    if nb < 1 or nb > 16: why.append('blocks %d: the recipe has been tried with 1 to 16 (12 and 16 were built only on the older line)' % nb)
    if s < 1: why.append('slices per block must be 1 or more')
    if w not in UNIT_WIDTHS: why.append('unit lanes %d: the repo has units for %s lanes only (1 = no unit)' % (w, ', '.join(str(x) for x in UNIT_WIDTHS[1:])))
    if nu < 1: why.append('units per block must be 1 or more (the generator makes a unit-less build with 1)')
    if imem < 16 or imem & (imem - 1): why.append('code words per block %d: use a power of two, 16 or more' % imem)
    return why

def commands(nb, s, w, nu, imem, level, repo='~/Imago-Unicell-score', vivado_settings='/media/alan/InternalHDD/Xilinx/2026.2/Vivado/settings64.sh'):
    """the exact commands that make and build the design, in order (they are the ones of K7_BUILDS_AND_LOADING_v1.md section 2, with the numbers filled in)"""
    R = recipe(); name = short_name(level, nb, s, w, nu, imem)
    return ['source %s' % vivado_settings,
            'cd %s && git pull' % repo,
            'cd %s/s-core/k7' % repo,
            'python3 %s %d %d %d %d %d %d' % (os.path.basename(R['generator']), nb, s, _ulw(w), nu, imem, level),
            'S_CORE=%s/s-core sh %s' % (repo, os.path.basename(R['stage_script'])),
            'vivado -mode batch -source %s -tclargs %s 2>&1 | tee vivado_%s_v5.log' % (R['vivado_script'].split('/', 1)[1], name, name)]

def checks(level, nb, s, w, nu, imem):
    name = short_name(level, nb, s, w, nu, imem)
    return ['grep -c "Synth 8-9873" vivado_%s_v5.log      # expect 0' % name,
            'grep -E "WNS|WHS" -A2 vivado_out_%s/timing_summary.txt | head -4      # both slacks positive, 0 failing endpoints' % name,
            'ls -l vivado_out_%s/%s.bit' % (name, name)]

def build_time_text(luts):
    """how long a build of about this size took, from the measured builds (builds_measured_v1.json, field build_minutes); never a promise"""
    d = json.load(open(os.path.join(HERE, 'builds_measured_v1.json')))
    rows = [(v['luts'], v['build_minutes'], k) for k, v in d.items() if not k.startswith('_') and v.get('luts') and v.get('build_minutes')]
    if not rows: return 'no build time has been recorded yet'
    if luts:
        near = [m for (l, m, k) in rows if 0.6 * luts <= l <= 1.6 * luts]
        if near: return ('builds of about this size took %s here (%d measured)' % (('%d to %d minutes' % (min(near), max(near))) if min(near) != max(near) else 'about %d minutes' % near[0], len(near)))
    small = [m for (l, m, k) in rows if l < 100000]; big = [m for (l, m, k) in rows if l >= 100000]
    return 'measured so far: %s%s%s' % (('%d to %d minutes for builds under 100,000 LUTs' % (min(small), max(small))) if small else '', '; ' if small and big else '', ('%d to %d minutes for builds over 100,000' % (min(big), max(big))) if big else '')

def pick_report(nb, s, w, nu, imem, level):
    """-> text for the shell: what it is, what it takes, whether it fits, and the commands"""
    why = legal(nb, s, w, nu, imem, level)
    if why: return 'cannot be built: ' + '; '.join(why)
    R = recipe(); L = R['levels'][str(level)]; f = fit(nb, s, w, nu, imem, level); name = short_name(level, nb, s, w, nu, imem)
    lines = ['%s: %d blocks x %d slices = %d slices, %s lanes per unit, %d unit(s) per block, %d code words, level %d (%s)' % (name, nb, s, nb * s, w if w > 1 else 'no', nu if w > 1 else 0, imem, level, L['text']),
             'files: dispatcher %s, block %s, top %s, core %s%s' % (L['dispatcher'], L['block'], L['top'], L['core'], '' if w == 1 else ', units ' + ' + '.join(u.replace('{W}', str(w)) for u in L['unit_files']))]
    if f['luts'] is None: lines.append('size: %s' % f['how'])
    else: lines.append('size: %d LUTs = %.1f %% of the card (%s): %s; the 80 %% target is %d' % (f['luts'], 100.0 * f['frac'], f['trust'], f['verdict'], f['limit'])); lines.append('       how: ' + f['how'])
    if f['luts'] is not None and f['trust'] != 'measured':
        lines.append('       the same method, run on the builds already measured, is off by up to %.1f %% on shapes like those (see score_pick_v2.loo_errors); further from the measured shapes the error is not known' % max(abs(e[3]) for e in loo_errors()))
    lines.append('commands (a plain terminal on the machine with Vivado; %s):' % build_time_text(f['luts']))
    lines += ['  ' + c for c in commands(nb, s, w, nu, imem, level)]
    lines.append('after it finishes, before loading anything:')
    lines += ['  ' + c for c in checks(level, nb, s, w, nu, imem)]
    return '\n'.join(lines)
