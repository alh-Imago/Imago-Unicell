#!/usr/bin/env python3
"""unmix_flow_v7.py (ledger #1882; v6 (#1881, run on the card for 32 mixtures) is left as it is).  v7 is v6 with the program programs/unmix_pat_v4.s: the same 64-point search, but every product goes through the build's hardware MULTIPLY UNIT (a memory-mapped device window; the ht builds have it, as every build from hm on: MUL_UNIT_BUILD_v1.md) instead of a shift-and-add loop.  Offline (interpreter) the same search takes about 2.7 times fewer steps (424,747 against 1,158,301 for one mixture) and gives exactly the same answers.  So a unit can hold more sweeps: defaults are 32 sweeps a unit (a unit is then about 0.7 s of the 1.34 s the WAIT allows, by the 135-clock model) and 3 rounds a script (v6: 16 and 6).  Needs a build with the unit (name starting hm, hq, hp, hr, hs or ht); the driver refuses any other.
  python3 unmix_flow_v7.py --build ht4s8u32n2i1024d8192j128 --M 32 --blocks 4
The text of v6 follows (it describes the same flow; the program name, the sizes of a unit and the figures that depend on them are the ones named above).
Every mixture is one job per round (programs/unmix_pat_v4.s: at most CAP cost sweeps, then its 14-word state is left in the output).  A script (blockflow_v1 node, one per batch of jobs) is
   load the header, the 144-word pattern image and the mixture's 32 words (by copy from far RAM) -> ROUNDS times { load the state (14 words) from far RAM, SUBMIT every job, WAIT, SAVE every state to far RAM } -> save the statuses.
So one WAIT never has to hold a whole search (the sequencer's WAIT is at most 1.34 s at 50 MHz, found in #1869): it holds one unit of every job of the batch.  A mixture that finishes early costs about 100 interpreter steps in
the later rounds.  If some mixtures are not finished after the rounds of one run, the host runs the SAME scripts again (a pass): the states are still in far RAM and the card carries on from them (--passes).
The link carries each pattern image once (144 words) and 32 + 14 words a mixture, in; 14 + 2 words a mixture, out.
  python3 unmix_flow_v6.py --build ht4s8u32n2i1024d8192j128 --M 32 --blocks 1,2,4
Options: --build NAME (needed), --M MIXTURES (default 32), --blocks LIST (default 1,2,4), --preset low|medium|high (variation of the basis, default medium), --cap SWEEPS (a unit's limit, default 24), --rounds R (units a script
runs, default 3), --passes P (most runs of the scripts, default 6), --seed S, --data-base ADDRESS|auto (where the data area starts in far RAM; default 0x4000, the scripts live below it from 0x0100; 'auto' puts it just above the scripts, which lets the most mixtures in: scripts cost about 61 far words and data about 49 a mixture with 3 rounds, so about 580 mixtures at most in one run), --group-size N (mixtures a run; default: as many as one run holds, by the planner), --rewrite-scripts (write the scripts in every pass and the fixed part of the image for every group, as v3 did: use it if scripts turn out not to survive a block reset), --text FILE.  Exit code 0 = every mixture finished and equal to the Python answer, 1 = a mixture wrong, unfinished or not reported, 2 = could not run.
Layout of far RAM (words): scripts from 0x0100, then from data_base 0x4000: header (8), pattern image (144), mixtures (32 each), states (14 each), statuses (2 each), code images."""
import sys, os, time
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); sys.path.insert(0, os.path.join(HERE, 'fpga'))
import numpy as np
import jobio as J, jobcomp as JC, progs
import host_sc as hs
import blockflow_v1 as F, scblocks_v9 as S
import programs.examples_v13 as E
import unmix_ref_v1 as U

M32 = 0xFFFFFFFF
KIND = 'unmix_pat4'
SENTINEL = 0xDEAD0000
ASTEP, STEP0 = 128, 32
NPAT, NMIX, NSTATE = 3 * E.NB, 2 * E.ND, 14            # 576, 128, 14 words
WAIT_LIMIT = 0xFFFF * 1024                             # clocks (sequencer: 16-bit count of 1,024-clock ticks)
CLK_PER_STEP = 135                                     # one calibration (#1868, matrix program): an estimate for this program
STEPS_PER_SWEEP = 8000                                 # measured on the interpreter with the multiply unit (#1882): about 7,600 a sweep over a whole search (424,747 steps for 56 sweeps), 7,500 in the most loaded 12-sweep unit; rounded up
UNIT_FIXED = 3000                                      # steps: table of squares, state copy
MARGIN = 0.8
class UnmixError(Exception): pass
SCRIPT_BASE = 0x0100

def register(imem=1024, dsh=8192):
    progs.register(KIND, os.path.join(HERE, 'programs', 'unmix_pat_v4.s'), expect='programs.examples_v13:unmix_pat2_ref', out=16, base_dir=HERE, imem=imem, dsh=dsh, replace=True)

def make_problem(M, preset, seed, peaks=4):
    """-> (pattern image [576], mixtures [[128] each], true abundances [M x 3], the dataset (grid, basis densities, mixture densities)).  Thesis recipe through unmix_ref_v1; 7-bit positions, weight total 2048, 64 points."""
    U.ProblemInt.POS_MAX = 127; U.ProblemInt.WTOT = 2048
    rng = np.random.default_rng(seed); grid, bd, mixes, A = U.make_dataset(rng, 3, M, peaks, preset, 256)
    bsig = [U.signature(grid, bd[i], E.ND) for i in range(3)]; pat = None; mix = []
    for j in range(M):
        pi = U.ProblemInt(bsig, U.signature(grid, mixes[j], E.ND), ASTEP)
        bs = [list(zip(pi.bx[k].tolist(), pi.bw[k].tolist())) for k in range(3)]; cs = list(zip(pi.cx.tolist(), (pi.cw // ASTEP).tolist()))
        st = E.pack_static(bs, cs, ASTEP)
        if pat is None: pat = st[:NPAT]
        elif st[:NPAT] != pat: raise UnmixError('the pattern image differs between mixtures')
        mix.append(st[NPAT:])
    return pat, mix, A, (grid, bd, mixes)

def start_counts(): return [ASTEP // 3, ASTEP // 3, ASTEP - 2 * (ASTEP // 3)]

def unit_clocks(cap, waves, cps=CLK_PER_STEP): return waves * (cap * STEPS_PER_SWEEP + UNIT_FIXED) * cps

def max_cap(waves, margin=MARGIN, cps=CLK_PER_STEP):
    return max(0, int((margin * WAIT_LIMIT / (waves * cps) - UNIT_FIXED) // STEPS_PER_SWEEP))

class Plan: pass

def plan(M, nb, cap=32, rounds=3, slices=8, imem=1024, dsh=8192, far_words=1 << 16, script_base=0x0100, data_base=0x4000, margin=MARGIN, cps=CLK_PER_STEP, per_batch=16):
    if M < 1 or nb < 1: raise UnmixError('M and the number of blocks must be at least 1')
    if not 1 <= cap <= 255: raise UnmixError('cap (sweeps a unit) must be 1 to 255')
    if rounds < 1: raise UnmixError('rounds must be at least 1')
    ww = J.HDR + (NPAT + NMIX + NSTATE) + E.OUT_MIN
    if ww > dsh: raise UnmixError('a job window of %d words does not fit the shared RAM (%d words)' % (ww, dsh))
    register(imem, dsh)
    p = Plan(); p.M, p.nb, p.cap, p.rounds, p.window_words = M, nb, cap, rounds, ww
    p.FH = data_base; p.FP = p.FH + J.HDR; p.FM = p.FP + NPAT; p.FST = p.FM + NMIX * M; p.FS = p.FST + NSTATE * M; p.FCODE = p.FS + 2 * M
    p.flow = F.Flow(script_base=script_base, data_base=data_base, far_words=far_words); p.nodes = []; p.links = {}; p.codeat = {}; p.image = {}; p.hdr = None
    blocks = [[m for m in range(M) if m % nb == k] for k in range(nb)]; nextcode = p.FCODE; p.batches = []; p.worst_waves = 1
    for k, ms in enumerate(blocks):
        if not ms: continue
        tasks = [JC.Task(KIND, [0] * (NPAT + NMIX + NSTATE), out_len=E.OUT_MIN, arg=cap) for _ in ms]; prev = None
        for bi, b in enumerate(JC.pack(tasks, imem, dsh, per_batch)):
            mine = [ms[i] for i in b]; first = {}; jobs = []
            waves = -(-len(mine) // slices); p.worst_waves = max(p.worst_waves, waves)
            if unit_clocks(cap, waves, cps) > margin * WAIT_LIMIT:
                raise UnmixError('a unit of %d sweeps for a batch of %d jobs (%d waves on %d slices) would take about %.2f s on the card (estimate), more than %.0f%% of the longest WAIT (%.2f s): use --cap %d or less'
                                 % (cap, len(mine), waves, slices, unit_clocks(cap, waves, cps) / 50e6, 100 * margin, WAIT_LIMIT / 50e6, max(1, max_cap(waves, margin, cps))))
            for cid, m in enumerate(mine):
                jobs.append(JC.PJob(cid, KIND, [0] * (NPAT + NMIX + NSTATE), E.OUT_MIN, arg=cap, clone_of=first.get(KIND), pad=ww, lw=0)); first.setdefault(KIND, cid)
            lk = J.build_link(jobs, shared_words=dsh, code_words=imem); key = tuple(lk.words)
            if key not in p.codeat:
                p.codeat[key] = nextcode; p.links[key] = lk
                for i, w in enumerate(lk.words): p.image[nextcode + i] = w & M32
                nextcode += len(lk.words)
            for j in jobs:
                h = J.prepare(lk, j); base = J.window_base(lk, j); hd = [h[base + i] for i in range(J.HDR)]
                if p.hdr is None: p.hdr = hd
                elif p.hdr != hd: raise UnmixError('the job headers differ between jobs; one shared header image cannot serve them')
            node = p.flow.node('b%d_%d' % (k, bi), k); node.steps(_script_fn(p, lk, jobs, mine, p.codeat[key]))
            if prev is not None: p.flow.after(prev, node)
            prev = node; p.nodes.append(node); p.batches.append((k, bi, mine))
    if nextcode > far_words: raise UnmixError('far RAM is full: the plan needs %d words, the far RAM has %d (fewer mixtures, or the host feeds them in groups)' % (nextcode, far_words))
    for i, w in enumerate(p.hdr): p.image[p.FH + i] = w & M32
    p.far_end = nextcode
    try: p.flow.place()
    except F.FlowError as e: raise UnmixError('%s: the scripts need more room than the %d far words below the data area; use --data-base auto (the data area just above the scripts) or fewer mixtures, rounds or blocks' % (e, data_base - script_base))
    return p

def plan_auto(M, nb, far_words=1 << 16, script_base=SCRIPT_BASE, **kw):
    """plan with the data area just above the scripts (rounded up to 256 words).  The script length does not depend on the addresses, so a trial plan in a far RAM made big enough measures it."""
    q = plan(M, nb, far_words=1 << 22, script_base=script_base, data_base=1 << 21, **kw)
    end = max(n_.at + len(n_.script().words()) for n_ in q.flow.nodes)
    return plan(M, nb, far_words=far_words, script_base=script_base, data_base=((end + 255) // 256) * 256, **kw)

def _script_fn(p, lk, jobs, ms, code_far):
    def fn(sc):
        if lk.lib[1]: sc.library(*lk.lib)
        for cid, c in sorted(lk.classes.items()):
            sc.region(cid, c['cbase'], c['clen'], c['dlen'])
            if c['win'] and c['win'][1]: sc.window(cid, *c['win'])
        sc.load_code(0, code_far, len(lk.words))
        for j, m in zip(jobs, ms):
            base = J.window_base(lk, j)
            sc.load_data(base, p.FH, J.HDR); sc.load_data(base + J.HDR, p.FP, NPAT); sc.load_data(base + J.HDR + NPAT, p.FM + NMIX * m, NMIX)
        for r in range(p.rounds):
            for j, m in zip(jobs, ms): sc.load_data(J.window_base(lk, j) + J.HDR + NPAT + NMIX, p.FST + NSTATE * m, NSTATE)
            for tid, j in enumerate(jobs): sc.submit(tid + 16 * r, lk.classes[j.cid]['entry'], j.cid, 0)
            sc.wait(0xFFFF)
            for j, m in zip(jobs, ms): sc.save(J.window_base(lk, j) + j.out_off, p.FST + NSTATE * m, NSTATE)
        for j, m in zip(jobs, ms): sc.save(J.window_base(lk, j) + J.F_STATUS, p.FS + 2 * m, 2)          # last: a fresh status means the states above were saved too
    return fn

def host_image(p, pat, mix, step0=STEP0, static=True):
    """{far address: word}: the pattern image, every mixture's 32 words and START STATE, the header and the code images"""
    im = dict(p.image) if static else {}
    if static:
        for i, w in enumerate(pat): im[p.FP + i] = w & M32
    for m in range(p.M):
        for i, w in enumerate(mix[m]): im[p.FM + NMIX * m + i] = w & M32
        for i, w in enumerate(E.fresh_state(start_counts(), step0)): im[p.FST + NSTATE * m + i] = w & M32
    return im

def write_image(card, im, every=2000):
    addrs = sorted(im); i = 0; total = 0
    while i < len(addrs):
        j = i
        while j + 1 < len(addrs) and addrs[j + 1] == addrs[j] + 1: j += 1
        card.far_write([im[a] for a in addrs[i:j + 1]], base=addrs[i], every=every); total += j - i + 1; i = j + 1
    return total

def read_states(p, card):
    flat = card.far_read(NSTATE * p.M, base=p.FST); st = card.far_read(2 * p.M, base=p.FS)
    return [flat[NSTATE * m:NSTATE * (m + 1)] for m in range(p.M)], [(st[2 * m], st[2 * m + 1]) for m in range(p.M)], (NSTATE + 2) * p.M

def run_pass(p, card, version, say=print, sleep=time.sleep, clock=time.time, limit=600.0, wait_reset=None, wait_setup=None, write_scripts=True):
    """one run of the scripts (the states in far RAM are carried on).  -> dict(ok, run, readback, clocks, states, status, words_in, words_out)"""
    r = dict(ok=False); wr = S.wait_reset() if wait_reset is None else wait_reset; ws = S.wait_setup() if wait_setup is None else wait_setup; t0 = clock()
    for k in sorted({n_.blk for n_ in p.flow.nodes}): card.reset(k, wait=wr); card.select(k); card.put(hs.cmd_G())
    if write_scripts: p.flow.write(card)
    else:
        for k in sorted({n_.blk for n_ in p.flow.nodes}): card.window(0, p.flow.far_words, blk=k)          # the copy window after the reset; the scripts are still in far RAM
    card.select(0)
    words = write_image(card, {p.FS + i: SENTINEL for i in range(2 * p.M)}); sleep(ws); t1 = clock()
    r['load'] = t1 - t0; r['words_out'] = words + (sum(len(n_.script().words()) for n_ in p.flow.nodes) if write_scripts else 0)
    res = p.flow.run(card, version, limit=limit, sleep=sleep, clock=clock); t2 = clock(); r['run'] = t2 - t1; r['flow'] = res
    if not res['ok']: r['error'] = res['error']; return r
    st, stat, nin = read_states(p, card); r['readback'] = clock() - t2; r['words_in'] = nin; r['states'] = st; r['status'] = stat; r['ok'] = True
    perblk = {}
    for nm, v_ in res['nodes'].items():
        if 'clocks' in v_: perblk[v_['blk']] = perblk.get(v_['blk'], 0) + v_['clocks']
    r['clocks'] = perblk
    return r

def run_all(p, card, version, pat, mix, passes=6, say=print, sleep=time.sleep, clock=time.time, wait_reset=None, wait_setup=None, limit=600.0, write_scripts=True, static=True, scripts_every_pass=False):
    """image once, then passes until every mixture is finished (state step 0) or the passes are used.  -> dict with the passes and the final states"""
    out = dict(passes=[], ok=False); t0 = clock()
    words = write_image(card, host_image(p, pat, mix, static=static)); out['image_words'] = words; out['image_time'] = clock() - t0
    for n in range(passes):
        r = run_pass(p, card, version, say=say, sleep=sleep, clock=clock, wait_reset=wait_reset, wait_setup=wait_setup, limit=limit, write_scripts=(write_scripts and (n == 0 or scripts_every_pass))); out['passes'].append(r)
        if not r['ok']: out['error'] = r['error']; return out
        r['unfinished'] = sum(1 for s in r['states'] if s[5] != 0)
        if r['unfinished'] == 0: break
    last = out['passes'][-1]; out['states'], out['status'], out['ok'] = last['states'], last['status'], True
    return out

def capacity(nb, cap=32, rounds=3, lo=1, hi=1500, **kw):
    """the most mixtures one run takes (data area auto): binary search with the planner"""
    while lo < hi:
        mid = (lo + hi + 1) // 2
        try: plan_auto(mid, nb, cap=cap, rounds=rounds, **kw); lo = mid
        except UnmixError: hi = mid - 1
    return lo

def split_groups(M, per_run):
    """-> (group size, number of groups): equal groups, so that one plan (one set of scripts) serves all; the last group is filled up with copies of the last mixture"""
    n = -(-M // per_run); return -(-M // n), n

def run_groups(p, card, version, pat, mix, passes=6, rewrite_scripts=False, **kw):
    """mix = every mixture; p = the plan of ONE group (p.M mixtures).  The first group writes everything; the later ones only their mixtures, start states and sentinels (scripts, pattern, header, code stay in far RAM).
    -> dict(groups=[run_all results], states=[...for the real mixtures], padded=k, ok)"""
    G = p.M; n = -(-len(mix) // G); res = dict(groups=[], states=[], padded=n * G - len(mix), ok=True, wants=[])
    for g in range(n):
        part = list(mix[g * G:(g + 1) * G]); real = len(part); part += [part[-1]] * (G - real)
        first = (g == 0) or rewrite_scripts
        o = run_all(p, card, version, pat, part, passes=passes, write_scripts=True if rewrite_scripts else first, static=first, scripts_every_pass=rewrite_scripts, **kw); o['real'] = real; o['part'] = part; res['groups'].append(o)
        if not o.get('ok'): res['ok'] = False; break
        res['states'] += o['states'][:real]
    return res

def want_of(pat, o):
    """the Python answer for one group of run_groups (computed after the timing, not inside it)"""
    return expected(pat, o['part'])

def expected(pat, mix):
    """the Python answer for every mixture: the search run in one go (examples_v12), as a state"""
    return [E.run_to_end(pat + mx, E.fresh_state(start_counts(), STEP0), 0)[0] for mx in mix]

def check_result(p, out, want):
    bad = []
    if not out.get('ok'): return ['the flow did not finish: %s' % out.get('error')]
    nr = [m for m, s in enumerate(out['status']) if s != (1, NSTATE)]
    if nr: bad.append('%d of %d jobs did not report status 1 and %d words (first: mixture %d gave %s)' % (len(nr), p.M, NSTATE, nr[0], out['status'][nr[0]]))
    unf = [m for m, s in enumerate(out['states']) if s[5] != 0]
    if unf: bad.append('%d of %d mixtures are not finished (first: mixture %d)' % (len(unf), p.M, unf[0]))
    wrong = [m for m, s in enumerate(out['states']) if s[5] == 0 and (s[0:3] != want[m][0:3] or s[3] != want[m][3] or s[4] != want[m][4])]
    if wrong: bad.append('%d of %d finished mixtures differ from the Python answer (first: mixture %d, card %s, Python %s)' % (len(wrong), p.M, wrong[0], out['states'][wrong[0]][:5], want[wrong[0]][:5]))
    return bad

def abundance_error(states, A): return 100.0 * float(np.abs(np.array([s[0:3] for s in states], float) / ASTEP - A).mean())

def main(argv=None, open_board=None, out=print, sleep=time.sleep, clock=time.time):
    import argparse, ram_kept_v3 as R
    ap = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    ap.add_argument('--build', required=True); ap.add_argument('--M', type=int, default=32); ap.add_argument('--blocks', default='1,2,4'); ap.add_argument('--preset', default='medium', choices=sorted(U.PRESETS))
    ap.add_argument('--cap', type=int, default=32); ap.add_argument('--rounds', type=int, default=3); ap.add_argument('--passes', type=int, default=6); ap.add_argument('--seed', type=int, default=20261207); ap.add_argument('--data-base', default='0x4000'); ap.add_argument('--group-size', type=int, default=0); ap.add_argument('--rewrite-scripts', action='store_true'); ap.add_argument('--text')
    a = ap.parse_args(argv); P = R.parse_build(a.build)
    if a.build[:2] not in ('hm', 'hq', 'hp', 'hr', 'hs', 'ht'): out('this program needs a build with the multiply unit (name starting hm, hq, hp, hr, hs or ht); %s has none: use unmix_flow_v6.py (software multiply)' % a.build); return 2
    try: blocks = [int(x) for x in a.blocks.split(',')]
    except ValueError: out('--blocks: a list of numbers, like 1,2,4'); return 2
    if any(k < 1 or k > P['blocks'] for k in blocks): out('this build has %d blocks; --blocks asks for %s' % (P['blocks'], a.blocks)); return 2
    if open_board is None:
        os.environ.setdefault('SCORE_JTAG_K', str(P['k'])); open_board = lambda: hs.Board('jtag')
    b = open_board(); card = R.Card(b, sleep=sleep); v = b.version()
    if v['version'] < 11: out('not the batch-sequencer design (board version %d)' % v['version']); return 2
    try: dbase = 'auto' if a.data_base == 'auto' else int(a.data_base, 0)
    except ValueError: out("--data-base: a number like 0x4000, or auto"); return 2
    imem = v.get('imem_words', 1024); pat, mix, A, _ = make_problem(a.M, a.preset, a.seed); t0 = clock(); want = expected(pat, mix); t_ref = clock() - t0
    out('unmixing test, build %s, board version %d: %d mixtures, 3 patterns of %d points, variation %s, units of %d sweeps, %d rounds a script, at most %d passes'
        % (a.build, v['version'], a.M, E.ND, a.preset, a.cap, a.rounds, a.passes))
    out('the host\'s own Python answer for the check: %.2f s (not part of any run)' % t_ref); allok = True; rows = []
    for nb in blocks:
        try:
            if a.group_size: per_run = a.group_size
            elif dbase == 'auto': per_run = capacity(nb, cap=a.cap, rounds=a.rounds, imem=imem, dsh=P['dsh'])
            else: per_run = a.M
            G, ng = split_groups(a.M, per_run)
            p = plan_auto(G, nb, cap=a.cap, rounds=a.rounds, imem=imem, dsh=P['dsh']) if dbase == 'auto' else plan(G, nb, cap=a.cap, rounds=a.rounds, imem=imem, dsh=P['dsh'], data_base=dbase)
        except (UnmixError, JC.JobCompError, F.FlowError) as e: out('cannot plan: %s' % e); return 2
        out('blocks %d: far RAM: scripts from 0x0100 to 0x%04x, data from 0x%04x to 0x%04x (of 0x%04x)%s' % (nb, max(n_.at + len(n_.script().words()) for n_ in p.flow.nodes), p.FH, p.far_end, 1 << 16,
            '' if ng == 1 else ';  %d groups of %d mixtures (%d copies of the last mixture fill the last group), the same scripts for every group' % (ng, G, ng * G - a.M)))
        t0 = clock(); R_ = run_groups(p, card, v, pat, mix, passes=a.passes, rewrite_scripts=a.rewrite_scripts, say=out, sleep=sleep, clock=clock); wall = clock() - t0
        bad = []
        for gi, o in enumerate(R_['groups']):
            bg = check_result(p, o, want_of(pat, o)); bad += ['group %d: %s' % (gi + 1, x) for x in bg] if ng > 1 else bg
        if not R_['ok'] and not bad: bad = ['a group did not finish']
        allok &= not bad
        if R_['ok']:
            load_s = run_s = card_s = rb = 0.0; wout = win = 0; npass = 0
            for gi, o in enumerate(R_['groups']):
                gl = o['image_time'] + sum(q['load'] for q in o['passes']); gr = sum(q['run'] for q in o['passes']); gc = sum(max(q['clocks'].values()) for q in o['passes'] if q['clocks']) / 50e6
                grb = sum(q['readback'] for q in o['passes']); gw = o['image_words'] + sum(q['words_out'] for q in o['passes']); gin = sum(q['words_in'] for q in o['passes'])
                load_s += gl; run_s += gr; card_s += gc; rb += grb; wout += gw; win += gin; npass += len(o['passes'])
                if ng > 1: out('  group %d of %d: load %.2f + run %.2f (card %.2f s) + readback %.2f, %d pass%s, %d words out (%.0f KB)' % (gi + 1, ng, gl, gr, gc, grb, len(o['passes']), '' if len(o['passes']) == 1 else 'es', gw, 8 * gw / 1024))
            out('blocks %d: wall %.2f s = load %.2f + run %.2f (card %.2f s, 50 MHz assumed, %d pass%s) + readback %.2f;  link: %d words out (%.0f KB), %d words in (%.0f KB);  abundance error %.2f points;  %s'
                % (nb, wall, load_s, run_s, card_s, npass, '' if npass == 1 else 'es', rb, wout, 8 * wout / 1024, win, 4 * win / 1024, abundance_error(R_['states'], A),
                   'every mixture finished and equal to the Python answer' if not bad else 'WRONG: ' + '; '.join(bad)))
            rows.append((nb, wall, load_s, run_s, card_s, rb, npass))
        else: out('blocks %d: %s' % (nb, '; '.join(bad)))
    if a.text: open(a.text, 'w').write('rows (blocks, wall, load, run, card, readback, passes): %r\n' % (rows,))
    out('RESULT: ' + ('PASS: every mixture finished and equal to the Python answer' if allok else 'FAIL'))
    return 0 if allok else 1

if __name__ == '__main__': sys.exit(main(sys.argv[1:]))
