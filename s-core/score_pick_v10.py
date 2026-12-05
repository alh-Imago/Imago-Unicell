#!/usr/bin/env python3
# score_pick_v9.py (ledger #1814): score_pick_v8.py (left as proven) with the shared RAM limit raised from 4096 to 8192 words (level 6 only above 4096; sc_sys_v31, ledger #1811) and the recipe calling k7/make_mb_v20.py.  The text below is v8's.
"""score_pick_v10.py (ledger #1828): score_pick_v9.py (left as it is) with the JTAG scan WINDOW JK in the build name: names may end in j<JK> after any d<DSH> (ht4s8u32n2i1024d8192j128; no j = 32 bytes, as every build so far); parse_name gives jk; short_name, project_name, legal, recipe_sources, generator_sources, commands, checks, pick_report take jk (default 32); with jk other than 32 the generator is make_mb_v21.py, the stage script stage_mb_v19.sh and the dispatcher, block and top are the v31 / v12 / v25 files.
(Old header of v9:) score_pick_v8.py (ledger #1795): score_pick_v7.py (left as it is) with the SHARED RAM size DSH: build names may end in d<DSH> (ht4s8u32n2i1024d4096; no suffix = 256 words as every build so far), parse_name gives dsh, short_name / legal / commands / checks / pick_report take dsh=256, the commands call k7/make_mb_v20.py (which writes the same files as v18 when DSH is left out), and the report adds a block RAM line (an estimate from 1 RAMB36 per 1,024 shared words, plus the measured figure of the same shape at 256 words when there is one) and says that the LUT effect of a bigger shared RAM is NOT known until a build is measured.  Measured builds with a DSH other than 256 are kept out of the LUT fit (they are a different design; `measured_dsh` lists them).  Everything else is v7 unchanged.
score_pick_v7.py (ledger #1749): score_pick_v6.py (left as it is) with the SECOND-UNIT TERM refitted on three measured n1 / n2 pairs instead of two: 2 blocks x 8 slices (1,905 LUTs per block for the second unit), 2 x 24 (3,422.5) and, new, 4 x 8 (2,176; ht4s8u32n1i1024 48,409 and ht4s8u32n2i1024 57,113, #1728 and #1731). v6 used a line in the slices per block only and was 14 % low per block at 4 x 8 (1.9 % on the whole build); v7 adds a term in the number of blocks: per block per extra unit = UNIT2_A + UNIT2_B x slices + UNIT2_C x blocks. Three parameters through three points: it reproduces all three exactly and nothing tests it; it was not seen above 4 blocks, so the report says so beyond that.  Everything else is v6.  score_pick_v6.py (ledger #1723): score_pick_v5.py (left as it is) with (a) a LEVEL TERM for level 6 (ht), fitted on the two measured one-unit builds ht2s8u32n1i1024 (24,704 LUTs) and ht2s24u32n1i1024 (52,833), so ht shapes now get a fitted estimate instead of none; (b) a SECOND-UNIT TERM for level 6 with 32-lane units (the two measured pairs n1 / n2 at 8 and 24 slices), applied per block for every unit beyond the first; (c) the level 6 note of `pick` corrected: it said "lw up to 3 is accepted" for 8 slices, but a level 6 job may ask for lw up to the unit width (lw 5 for 32 lanes; the card ran lw 0 to 5 on 8 slice blocks, #1693 to #1716).  score_pick_v5.py (ledger #1717): score_pick_v4.py (left as it is) with the level 6 note corrected (v4 called level 6 untested on the card and said the block is taken whole; level 6 has run on the card since #1693, and the group is the largest power of two of slices that fits, #1710).  score_pick_v4.py (ledger #1691): score_pick_v3.py with level 6 = ht (sc_sys_v30; no size estimate until a build is measured), the recipe pick_recipe_v2.json, a warning when the unit is wider than a block can use below level 6, and the stale sentence about the older method corrected.
score_pick_v3.py (ledger #1673): score_pick_v2.py with a WIDTH TERM in the fit (a 32-lane unit costs about 230 LUTs per block more than a 16-lane one in the fit, not the ~2,500 the old model said; #1672), a fit that pools all unit widths with measured shapes, and an honest error bound in the pick report (the fit's own leave-one-shape-out figure only for fitted shapes; for scaled or modelled ones it says the error is not known). v2 and v1 are unchanged.
score_pick_v2.py (ledger #1665): score_pick_v1.py with a FITTED size estimate for shapes inside the range of measured shapes of the same unit width (see `fitted`); everything else is v1 unchanged.
score_pick_v1.py - the build picker, Kintex side (ledger #1642; PICKER_SCOPE_v1.md stages 1 and 2).  No card and no tools are needed.
Given a card and a size (blocks, slices per block, fusion unit lanes and count, code words per block, multiply LEVEL) it says
  - whether the numbers are legal for the recipe,
  - how many LUTs the design is expected to take and how far to trust that (an estimate scaled from the nearest MEASURED build; the error is measured by leaving each
    measured build out in turn, see `loo_errors`),
  - whether that fits the card's 80 % working target,
  - the exact commands that make it (the recipe is NOT copied: k7/make_mb_v18.py, which wrote every build so far, is what the commands call),
and the inverse: the largest number of blocks (or slices) that still fits.
The size model of make_manifest_v7.predict (1,042 + 3,151 x blocks + 674 x slices, + fusion units) underestimates the later levels and the code store (the hs8 build took 266,375 LUTs,
the model said 238,794), so the estimate adds two measured terms: LEVEL_FACTOR x blocks x (LEVEL_A + LEVEL_B x slices) for the level, and IMEM_PER_WORD_BLOCK per code word per block.
Nothing here is a promise: every number it prints says whether it is measured, scaled or only modelled."""
import os, re, sys, json, math
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import make_manifest_v7 as MM

LEVELS = {0: 'hk', 1: 'hm', 2: 'hq', 3: 'hp', 4: 'hr', 5: 'hs', 6: 'ht'}
LEVEL_TEXT = {0: 'no multiplier, no byte stores', 1: 'multiply unit (low half)', 2: 'multiply unit with the high half (64-bit product)', 3: 'plus the byte-store unit and byte/halfword loads',
              4: 'plus byte/halfword loads on fused tasks', 5: 'plus misalignment traps (cause 6, 7)', 6: 'plus fusion wider than the block'}
NAME_RE = re.compile(r'^h([a-z])(\d+)s(\d+)u(\d+)n(\d+)(?:i(\d+))?(?:d(\d+))?(?:j(\d+))?$')
LETTER_LEVEL = {v[1]: k for k, v in LEVELS.items()}          # k -> 0, m -> 1, q -> 2, p -> 3, r -> 4, s -> 5
LETTER_LEVEL['j'] = 0                                         # the hj line is the level-0 design of the earlier chain; treated as level 0
# measured level cost (#1598, #1602, #1608): per block, A + B x slices, scaled by the factor of the level (p = 1).  Fitted on hp4s16 (+5,230 over hk) and hp8s32 (+16,222), r and s scaled from hp8s32.
LEVEL_A, LEVEL_B = 587.5, 45.0
LEVEL_FACTOR = {0: 0.0, 1: None, 2: None, 3: 1.0, 4: 265289 - 246006.0, 5: 266375 - 246006.0}      # r and s filled below
# ht (level 6, v6): fitted on the two measured ONE-UNIT ht builds against the fit of all other builds at level 0: ht2s8u32n1i1024 (24,704 LUTs) sits 1,504 above that fit = 0.793 x nb x (A + B x s),
# ht2s24u32n1i1024 (52,833) sits 3,660 above = 1.097; the factor is their mean, 0.945 (two builds, one constant: the two disagree by about 0.3, which is what the leave-one-out test below shows)
LEVEL_FACTOR[6] = 0.945
# second unit (level 6, 32-lane units, v6): the n2 builds took 3,810 LUTs (8 slices, 2 blocks) and 6,845 (24 slices, 2 blocks) more than the n1 builds of the same shape = 1,905 and 3,422.5 per block;
# the line through those two points is UNIT2_A + UNIT2_B x slices per block per extra unit.  An exact line through two points: it has no residual and nothing tests it.
# v7 (#1749): a third pair, 4 blocks x 8 slices, took 57,113 - 48,409 = 8,704 LUTs = 2,176 per block (v6's line gave 1,905 there, 14 % low per block).  The three pairs are fitted exactly by
# per block per extra unit = UNIT2_A + UNIT2_B x slices + UNIT2_C x blocks: B from the two 2-block pairs, C from the two 8-slice pairs.  Three parameters, three points: no residual, nothing tests it; not seen above 4 blocks.
UNIT2_B = (3422.5 - 1905.0) / (24 - 8); UNIT2_C = (2176.0 - 1905.0) / (4 - 2); UNIT2_A = 1905.0 - 8 * UNIT2_B - 2 * UNIT2_C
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
    w = int(g.group(4)); return dict(name=name, level=LETTER_LEVEL[g.group(1)], nb=int(g.group(2)), s=int(g.group(3)), w=w, nu=int(g.group(5)), imem=int(g.group(6) or 128), dsh=int(g.group(7) or 256), jk=int(g.group(8) or 32))

def measured():
    """the measured builds of builds_measured_v1.json that parse as Kintex builds, with their LUT counts"""
    out = []
    for k, v in json.load(open(os.path.join(HERE, 'builds_measured_v1.json'))).items():
        if k.startswith('_') or not v.get('luts'): continue
        p = parse_name(k)
        if p and p['dsh'] == 256 and p['jk'] == 32: p['luts'] = v['luts']; p['setup_ns'] = v.get('setup_ns'); out.append(p)
    return out

def _ulw(w): return 0 if w == 1 else w.bit_length() - 1

def model(nb, s, w, nu):
    lo, hi, kind = MM.predict(nb, s, _ulw(w), nu)
    return (None if hi is None else (lo + hi) / 2.0), kind

def level_delta(level, nb, s):
    f = LEVEL_FACTOR.get(level)
    return None if f is None else f * nb * (LEVEL_A + LEVEL_B * s)

def imem_term(nb, imem): return IMEM_PER_WORD_BLOCK * nb * (imem - 128)

FIT_MIN_SHAPES = 3           # 3 constants (+1 per extra unit width): with exactly as many shapes as constants the fit is exact (no residual to look at); with more, the residual is shown by loo_errors
def _shape_key(r): return (r['nb'], r['s'], r['w'])
def fitted(nb, s, w, nu, imem, level, refs):
    """-> (luts, how) from a least-squares fit  a + b x blocks + c x blocks x slices + d_w x blocks  over the measured SHAPES (blocks, slices, unit width) with the same unit count, after taking
    away the level and code-store terms of each build (as in v1 and v2) and adding them back for the target.  d_w is one extra cost per block for each unit width other than the smallest
    measured width (the smallest has d = 0).  None (v1's scaling is used instead) when the target's width has no measured shape, when there are fewer shapes than constants (3 + one per extra width),
    or when the target's blocks x slices lies outside half to twice the measured range of shapes of its own width and the smallest width together.  Builds of one shape (hj / hk / hp at 4 x 16) are averaged first."""
    ld = level_delta(level, nb, s)
    if ld is None: return None
    ys = {}
    for r in refs:
        if r['nu'] != nu or r['name'].startswith('hh'): continue
        l = level_delta(r['level'], r['nb'], r['s'])
        if l is None: continue
        ys.setdefault(_shape_key(r), []).append(r['luts'] - l - imem_term(r['nb'], r['imem']))
    widths = sorted({k[2] for k in ys})
    if w not in widths: return None
    extra = widths[1:]
    if len(ys) < max(FIT_MIN_SHAPES, 3 + len(extra)): return None
    prod = [k[0] * k[1] for k in ys if k[2] in (widths[0], w)]
    if not (min(prod) / 2.0 <= nb * s <= max(prod) * 2.0): return None
    ks = sorted(ys); n = 3 + len(extra)
    def row(k_nb, k_s, k_w): return [1.0, float(k_nb), float(k_nb * k_s)] + [float(k_nb) if k_w == e else 0.0 for e in extra]
    A = [row(*k) for k in ks]; b = [sum(ys[k]) / len(ys[k]) for k in ks]
    AtA = [[sum(A[i][p] * A[i][q] for i in range(len(A))) for q in range(n)] for p in range(n)]; Atb = [sum(A[i][p] * b[i] for i in range(len(A))) for p in range(n)]
    c = _solve(AtA, Atb)
    if c is None: return None
    luts = sum(ci * xi for ci, xi in zip(c, row(nb, s, w))) + ld + imem_term(nb, imem)
    wtxt = ', '.join(str(x) for x in widths)
    ex = ''.join(', +%d per block for %d-lane units' % (round(c[3 + i]), e) for i, e in enumerate(extra))
    return luts, 'fitted on the %d measured shapes (unit widths %s lanes; constant %d, per block %d, per block-slice %d LUTs%s) plus the level and code-store terms' % (len(ks), wtxt, round(c[0]), round(c[1]), round(c[2]), ex)

def _solve(M, v):
    """Gauss elimination with partial pivoting (no package needed); None if the system is singular"""
    n = len(v); A = [row[:] + [v[i]] for i, row in enumerate(M)]
    for i in range(n):
        p = max(range(i, n), key=lambda r: abs(A[r][i]))
        if abs(A[p][i]) < 1e-9: return None
        A[i], A[p] = A[p], A[i]
        for r in range(i + 1, n):
            f = A[r][i] / A[i][i]
            for cidx in range(i, n + 1): A[r][cidx] -= f * A[i][cidx]
    x = [0.0] * n
    for i in range(n - 1, -1, -1): x[i] = (A[i][n] - sum(A[i][j] * x[j] for j in range(i + 1, n))) / A[i][i]
    return x

def estimate(nb, s, w, nu, imem, level, refs=None):
    """-> dict(luts, how, trust).  trust: 'measured' (the same build), 'scaled' (from a measured build of the same unit width), 'model' (no usable measured build)"""
    refs = measured() if refs is None else refs
    for r in refs:
        if (r['nb'], r['s'], r['w'], r['nu'], r['imem'], r['level']) == (nb, s, w, nu, imem, level):
            return dict(luts=r['luts'], how='measured: %s' % r['name'], trust='measured')
    if level == 6 and w == 32 and nu > 1:
        one = estimate(nb, s, w, 1, imem, level, refs)
        if one['luts'] is None: return one
        extra = (nu - 1) * nb * (UNIT2_A + UNIT2_B * s + UNIT2_C * nb)
        return dict(luts=int(round(one['luts'] + extra)), trust='scaled', how='one unit: %s (%d LUTs); plus %d more unit(s) at %d + %d x slices + %d x blocks = %d LUTs per block (an exact fit through the three measured n1 / n2 pairs: 2 x 8, 2 x 24 and 4 x 8; nothing tests it%s)' % (one['how'], one['luts'], nu - 1, round(UNIT2_A), round(UNIT2_B), round(UNIT2_C), round(UNIT2_A + UNIT2_B * s + UNIT2_C * nb), ('; %d blocks is beyond the 4 measured, so this part is an extrapolation' % nb) if nb > 4 else ''))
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
    return json.load(open(os.path.join(HERE, 'pick_recipe_v2.json')))

def _sfx(dsh, jk=32): return ('' if dsh == 256 else 'd%d' % dsh) + ('' if jk == 32 else 'j%d' % jk)

def project_name(level, nb, s, w, nu, imem, dsh=256, jk=32):
    return 'sc_k7_%s%ds%du%dn%di%d%s' % (LEVELS[level], nb, s, w, nu, imem, _sfx(dsh, jk))

def short_name(level, nb, s, w, nu, imem, dsh=256, jk=32):
    return '%s%ds%du%dn%di%d%s' % (LEVELS[level], nb, s, w, nu, imem, _sfx(dsh, jk))

def _newchain(jk): return {'sc_sys_v30': 'sc_sys_v31', 'sc_block_v11': 'sc_block_v12', 'sc_top_k7_v23': 'sc_top_k7_v25' if jk != 32 else 'sc_top_k7_v24'}

def _chain(f, dsh, jk=32):
    """v9: above 4096 shared words the dispatcher, block and top are the v31 / v12 / v24 files (make_mb_v20.py); v10: also with a window other than 32 bytes, and then the top is v25 (make_mb_v21.py)"""
    return _newchain(jk).get(f, f) if (dsh > 4096 or jk != 32) else f

def recipe_sources(level, w, dsh=256, jk=32):
    """the ADDITIONAL_SOURCES list (without rtl/ and .sv) in the order the generator writes it, from the recipe record.  v9: with dsh above 4096 the dispatcher, block and top are the v31 / v12 / v24 files (make_mb_v20.py)"""
    R = recipe(); L = R['levels'][str(level)]
    units = [u.replace('{W}', str(w)) for u in L['unit_files']] if w > 1 else []
    out = [L['core'], L['dispatcher'], L['search']] + units + R['common'][:1] + R['common'][1:4] + R['common'][4:] + [L['block'], L['top']]
    if dsh > 4096 or jk != 32: out = [_newchain(jk).get(x, x) for x in out]
    return out

def generator_sources(level, nb, s, w, nu, imem, workdir, dsh=256, jk=32):
    """run the REAL generator (a copy in workdir) and read the source list back from the Makefile it wrote; this is the check, not the recipe"""
    import shutil, subprocess
    os.makedirs(os.path.join(workdir, 'k7'), exist_ok=True)
    for f in ('k7/make_mb_v21.py', 'k7/Makefile.v2', 'make_manifest_v7.py', 'targets_v1.json', 'builds_measured_v1.json'):
        shutil.copy(os.path.join(HERE, f), os.path.join(workdir, f))
    ulw = _ulw(w)
    r = subprocess.run([sys.executable, os.path.join(workdir, 'k7', 'make_mb_v21.py'), str(nb), str(s), str(ulw), str(nu), str(imem), str(level)] + ([str(dsh)] if (dsh != 256 or jk != 32) else []) + ([str(jk)] if jk != 32 else []), capture_output=True, text=True, cwd=os.path.join(workdir, 'k7'))
    if r.returncode: raise RuntimeError('make_mb_v21.py failed: ' + r.stderr[-300:])
    mk = os.path.join(workdir, 'k7', 'Makefile.%s%d_s%d_u%d_n%d_i%d%s' % (LEVELS[level], nb, s, w, max(nu, 1) if w == 1 else nu, imem, _sfx(dsh, jk)))
    for line in open(mk):
        if line.startswith('ADDITIONAL_SOURCES'):
            return [x[4:-3] for x in line.split('=', 1)[1].split()]
    raise RuntimeError('no ADDITIONAL_SOURCES in ' + mk)

def check_recipe(workdir):
    """-> list of (level, width, ok, recipe list, generator list) for every level and width"""
    out = []
    for level in range(7):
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

def legal(nb, s, w, nu, imem, level, dsh=256, jk=32):
    """-> list of reasons the numbers cannot be built (empty = legal)"""
    why = []
    if level not in LEVELS: why.append('level %s is not 0 to 6' % level)
    if nb < 1 or nb > 16: why.append('blocks %d: the recipe has been tried with 1 to 16 (12 and 16 were built only on the older line)' % nb)
    if s < 1: why.append('slices per block must be 1 or more')
    if w not in UNIT_WIDTHS: why.append('unit lanes %d: the repo has units for %s lanes only (1 = no unit)' % (w, ', '.join(str(x) for x in UNIT_WIDTHS[1:])))
    if nu < 1: why.append('units per block must be 1 or more (the generator makes a unit-less build with 1)')
    if imem < 16 or imem & (imem - 1): why.append('code words per block %d: use a power of two, 16 or more' % imem)
    if dsh < 32 or dsh > 8192 or dsh & (dsh - 1): why.append('shared RAM words per block %d: a power of two from 32 to 8192 (the shared window starts at word 2^14; sc_sys_v31 allows 8192 there, more needs a different SHL and the address map changed)' % dsh)
    if 4096 < dsh <= 8192 and level != 6: why.append('shared RAM above 4096 words needs level 6 (the ht line, sc_sys_v31)')
    if jk < 1 or jk > 255: why.append('scan window %d bytes: 1 to 255 (the count of the scan word is 8 bits; 256 cannot work, #1824)' % jk)
    elif jk != 32 and level != 6: why.append('a scan window other than 32 bytes needs level 6 (the ht line, sc_sys_v31 / sc_block_v12 / sc_top_k7_v25)')
    return why

def commands(nb, s, w, nu, imem, level, dsh=256, jk=32, repo='~/Imago-Unicell-score', vivado_settings='/media/alan/InternalHDD/Xilinx/2026.2/Vivado/settings64.sh'):
    """the exact commands that make and build the design, in order (they are the ones of K7_BUILDS_AND_LOADING_v1.md section 2, with the numbers filled in)"""
    R = recipe(); name = short_name(level, nb, s, w, nu, imem, dsh, jk)
    return ['source %s' % vivado_settings,
            'cd %s && git pull' % repo,
            'cd %s/s-core/k7' % repo,
            ('python3 make_mb_v21.py %d %d %d %d %d %d %d %d' % (nb, s, _ulw(w), nu, imem, level, dsh, jk)) if jk != 32 else 'python3 make_mb_v20.py %d %d %d %d %d %d%s' % (nb, s, _ulw(w), nu, imem, level, (' %d' % dsh) if dsh != 256 else ''),
            'S_CORE=%s/s-core sh %s' % (repo, 'stage_mb_v19.sh' if jk != 32 else 'stage_mb_v18.sh' if dsh > 4096 else os.path.basename(R['stage_script'])),
            'vivado -mode batch -source %s -tclargs %s 2>&1 | tee vivado_%s_v5.log' % (R['vivado_script'].split('/', 1)[1], name, name)]

def checks(level, nb, s, w, nu, imem, dsh=256, jk=32):
    name = short_name(level, nb, s, w, nu, imem, dsh, jk)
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

# ---- shared RAM size and block RAM (v8) ---------------------------------------------------------------------------------------------------------------------
BRAM_TILES = 955                    # RAMB36 tiles on the card's chip (K7_BUILDS_AND_LOADING_v1.md)
BRAM_MEASURED = {'ht8s8u32n2i1024': 172.5}     # tiles of the whole design (Alan's utilisation grep, 8-block build, 2 Dec 2026; 18.06 % of 955); builds_measured_v1.json adds 'bram_tiles' for builds collected from v6 on

def shared_tiles(dsh):
    """block RAM tiles (RAMB36 = 1,024 words of 32 bits) of one block's shared RAM, rounded up to half a tile (a RAMB18); ARITHMETIC, not measured"""
    return math.ceil(dsh / 512.0) / 2.0

def bram_extra(nb, dsh):
    """tiles more than the same build with 256 shared words (arithmetic, not measured)"""
    return nb * (shared_tiles(dsh) - shared_tiles(256))

def measured_dsh():
    """measured builds with a shared RAM other than 256 -> list of dicts (name, nb, dsh, luts, bram_tiles)"""
    out = []
    for k, v in json.load(open(os.path.join(HERE, 'builds_measured_v1.json'))).items():
        p = None if k.startswith('_') else parse_name(k)
        if p and p['dsh'] != 256 and p['jk'] == 32: out.append(dict(name=k, nb=p['nb'], dsh=p['dsh'], luts=v.get('luts'), bram_tiles=v.get('bram_tiles')))
    return out

def shared_lines(nb, imem, dsh, name):
    """-> report lines about the shared RAM: what a job window can be, the block RAM it adds (arithmetic) and what is measured"""
    lines = ['shared RAM: %d words per block%s: one job window of up to about %d words for a reduction (vsum and the like), about %d for an element-wise kind (input and output both need room)' % (dsh, '' if dsh != 256 else ' (the size of every build so far)', dsh - 9, (dsh - 8) // 2)]
    if dsh != 256:
        ex = bram_extra(nb, dsh)
        lines.append('block RAM: about +%.1f tiles over the same build with 256 shared words (%d blocks x %.1f tiles for %d words, 1 RAMB36 = 1,024 words; arithmetic, not measured)' % (ex, nb, shared_tiles(dsh) - shared_tiles(256), dsh))
        for m in measured_dsh():
            if m['name'] == name and m['luts']: lines.append('measured: %s took %d LUTs%s' % (name, m['luts'], (' and %.1f block RAM tiles' % m['bram_tiles']) if m['bram_tiles'] else ''))
        lines.append('LUTs: the effect of a bigger shared RAM on the LUT count is NOT known (the fit above is for 256 words); build a small one and `build collect` it to measure')
    base = BRAM_MEASURED.get(re.sub(r'd\d+$', '', name))
    if base is not None: lines.append('block RAM measured for the 256-word build of this shape: %.1f tiles (%.1f %% of %d)%s' % (base, 100 * base / BRAM_TILES, BRAM_TILES, ('; with this shared RAM about %.1f tiles (%.1f %%)' % (base + bram_extra(nb, dsh), 100 * (base + bram_extra(nb, dsh)) / BRAM_TILES)) if dsh != 256 else ''))
    return lines

def pick_report(nb, s, w, nu, imem, level, dsh=256, jk=32):
    """-> text for the shell: what it is, what it takes, whether it fits, and the commands"""
    why = legal(nb, s, w, nu, imem, level, dsh, jk)
    if why: return 'cannot be built: ' + '; '.join(why)
    R = recipe(); L = R['levels'][str(level)]; f = fit(nb, s, w, nu, imem, level); name = short_name(level, nb, s, w, nu, imem, dsh, jk)
    lines = ['%s: %d blocks x %d slices = %d slices, %s lanes per unit, %d unit(s) per block, %d code words, level %d (%s)' % (name, nb, s, nb * s, w if w > 1 else 'no', nu if w > 1 else 0, imem, level, L['text']),
             'files: dispatcher %s, block %s, top %s, core %s%s' % (_chain(L['dispatcher'], dsh, jk), _chain(L['block'], dsh, jk), _chain(L['top'], dsh, jk), L['core'], '' if w == 1 else ', units ' + ' + '.join(u.replace('{W}', str(w)) for u in L['unit_files']))]
    if f['luts'] is None: lines.append('size: %s' % f['how'])
    else: lines.append('size: %d LUTs = %.1f %% of the card (%s): %s; the 80 %% target is %d' % (f['luts'], 100.0 * f['frac'], f['trust'], f['verdict'], f['limit'])); lines.append('       how: ' + f['how'])
    if f['luts'] is not None and f['trust'] == 'fitted':
        same = [abs(e[3]) for e in loo_errors() if e[4] == 'fitted']
        lines.append('       the same fit, run on the builds already measured with each shape left out in turn, is off by up to %.1f %% (see score_pick_v7.loo_errors); beyond the measured range the error is not known' % max(same))
    elif f['luts'] is not None and f['trust'] != 'measured':
        lines.append('       no such test exists for a shape like this (scaled from a measured build, or only modelled): the error is not known; the older scaling method missed 24.2 % on hs2s24u32n1i1024 and 20.6 % on hs5s8u32n1i1024 (#1676, #1679)')
    if w > 1 and level < 6 and w > (1 << (s.bit_length() - 1)):
        lines.append('warning: the %d-lane unit is wider than a block of %d slices can use at level %d: a job fuses at most %d lanes there (the dispatcher reserves 2^lw slices and a wider group never fits); level 6 (ht) lets a job ask for the whole unit' % (w, s, level, 1 << (s.bit_length() - 1)))
    if level >= 6 and w > 1 and w > (1 << (s.bit_length() - 1)):
        lines.append('note: at level 6 a job wider than the %d slices of a block reserves a group of the largest power of two of slices that fits (lw up to %d is accepted); the unit works at its full %d lanes whatever the group size. Run on the card: 8 and 24 slice blocks, lw 0 to 5 (#1693 to #1722)' % (s, (w.bit_length() - 1), w))
    lines += shared_lines(nb, imem, dsh, name)
    if jk != 32: lines.append('JTAG scan window: %d bytes per scan (the default is 32): RXGAP 32, link FIFO 2**%d bytes; a card with this build is driven with SCORE_JTAG_K=%d (the shell sets it from the name). Simulated in #1824 at 32, 64, 128 and 255 bytes; other values are not simulated. About %.1f times the bytes per scan of the 32-byte window; the real speed-up is estimated, not measured (#1824).' % (jk, max(9, (8 * jk - 1).bit_length()), jk, jk / 32.0))
    lines.append('commands (a plain terminal on the machine with Vivado; %s):' % build_time_text(f['luts']))
    lines += ['  ' + c for c in commands(nb, s, w, nu, imem, level, dsh, jk)]
    lines.append('after it finishes, before loading anything:')
    lines += ['  ' + c for c in checks(level, nb, s, w, nu, imem, dsh, jk)]
    return '\n'.join(lines)
