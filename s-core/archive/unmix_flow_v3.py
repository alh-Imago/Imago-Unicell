#!/usr/bin/env python3
"""unmix_flow_v3.py (ledger #1877; v2 (#1874) is left as it is and was run on the card; v3 only makes the DATA AREA MOVABLE: --data-base ADDRESS|auto.  v2 note: v1, ledger #1873, is left as it is and was run on the card in #1874: its LOAD figure left out the reset, script-write and settle time of each pass, so wall did not equal load + run + readback; v2 only corrects that report line): optimal-transport unmixing (D. Mirauta's thesis, see unmix_ref_v1.py) of M mixtures on the card, SPLIT INTO UNITS whose state is saved to far RAM and carried on by the card itself.
Every mixture is one job per round (programs/unmix_pat_v2.s: at most CAP cost sweeps, then its 14-word state is left in the output).  A script (blockflow_v1 node, one per batch of jobs) is
   load the header, the 144-word pattern image and the mixture's 32 words (by copy from far RAM) -> ROUNDS times { load the state (14 words) from far RAM, SUBMIT every job, WAIT, SAVE every state to far RAM } -> save the statuses.
So one WAIT never has to hold a whole search (the sequencer's WAIT is at most 1.34 s at 50 MHz, found in #1869): it holds one unit of every job of the batch.  A mixture that finishes early costs about 100 interpreter steps in
the later rounds.  If some mixtures are not finished after the rounds of one run, the host runs the SAME scripts again (a pass): the states are still in far RAM and the card carries on from them (--passes).
The link carries each pattern image once (144 words) and 32 + 14 words a mixture, in; 14 + 2 words a mixture, out.
  python3 unmix_flow_v3.py --build ht4s8u32n2i1024d8192j128 --M 32 --blocks 1,2,4
Options: --build NAME (needed), --M MIXTURES (default 32), --blocks LIST (default 1,2,4), --preset low|medium|high (variation of the basis, default medium), --cap SWEEPS (a unit's limit, default 24), --rounds R (units a script
runs, default 3), --passes P (most runs of the scripts, default 6), --seed S, --data-base ADDRESS|auto (where the data area starts in far RAM; default 0x4000, the scripts live below it from 0x0100; 'auto' puts it just above the scripts, which lets the most mixtures in: scripts cost about 61 far words and data about 49 a mixture with 3 rounds, so about 580 mixtures at most in one run), --text FILE.  Exit code 0 = every mixture finished and equal to the Python answer, 1 = a mixture wrong, unfinished or not reported, 2 = could not run.
Layout of far RAM (words): scripts from 0x0100, then from data_base 0x4000: header (8), pattern image (144), mixtures (32 each), states (14 each), statuses (2 each), code images."""
import sys, os, time
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); sys.path.insert(0, os.path.join(HERE, 'fpga'))
import numpy as np
import jobio as J, jobcomp as JC, progs
import host_sc as hs
import blockflow_v1 as F, scblocks_v9 as S
import programs.examples_v12 as E
import unmix_ref_v1 as U

M32 = 0xFFFFFFFF
KIND = 'unmix_pat2'
SENTINEL = 0xDEAD0000
ASTEP, STEP0 = 128, 32
NPAT, NMIX, NSTATE = 3 * E.NB, 2 * E.ND, 14            # 144, 32, 14 words
WAIT_LIMIT = 0xFFFF * 1024                             # clocks (sequencer: 16-bit count of 1,024-clock ticks)
CLK_PER_STEP = 135                                     # one calibration (#1868, matrix program): an estimate for this program
STEPS_PER_SWEEP = 5600                                 # measured on the interpreter: mean 5,440 (#1872), rounded up
UNIT_FIXED = 3000                                      # steps: table of squares, state copy
MARGIN = 0.8
class UnmixError(Exception): pass
SCRIPT_BASE = 0x0100

def register(imem=1024, dsh=8192):
    progs.register(KIND, os.path.join(HERE, 'programs', 'unmix_pat_v2.s'), expect='programs.examples_v12:unmix_pat2_ref', out=16, base_dir=HERE, imem=imem, dsh=dsh, replace=True)

def make_problem(M, preset, seed, peaks=4):
    """-> (pattern image [144], mixtures [[32] each], true abundances [M x 3], the dataset (grid, basis densities, mixture densities)).  Thesis recipe through unmix_ref_v1; 8-bit positions, weight total 512, 16 points."""
    U.ProblemInt.POS_MAX = 255; U.ProblemInt.WTOT = 512
    rng = np.random.default_rng(seed); grid, bd, mixes, A = U.make_dataset(rng, 3, M, peaks, preset, 256)
    bsig = [U.signature(grid, bd[i], 16) for i in range(3)]; pat = None; mix = []
    for j in range(M):
        pi = U.ProblemInt(bsig, U.signature(grid, mixes[j], 16), ASTEP)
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

def plan(M, nb, cap=24, rounds=3, slices=8, imem=1024, dsh=8192, far_words=1 << 16, script_base=0x0100, data_base=0x4000, margin=MARGIN, cps=CLK_PER_STEP, per_batch=16):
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

def host_image(p, pat, mix, step0=STEP0):
    """{far address: word}: the pattern image, every mixture's 32 words and START STATE, the header and the code images"""
    im = dict(p.image)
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

def run_pass(p, card, version, say=print, sleep=time.sleep, clock=time.time, limit=600.0, wait_reset=None, wait_setup=None):
    """one run of the scripts (the states in far RAM are carried on).  -> dict(ok, run, readback, clocks, states, status, words_in, words_out)"""
    r = dict(ok=False); wr = S.wait_reset() if wait_reset is None else wait_reset; ws = S.wait_setup() if wait_setup is None else wait_setup; t0 = clock()
    for k in sorted({n_.blk for n_ in p.flow.nodes}): card.reset(k, wait=wr); card.select(k); card.put(hs.cmd_G())
    p.flow.write(card); card.select(0)
    words = write_image(card, {p.FS + i: SENTINEL for i in range(2 * p.M)}); sleep(ws); t1 = clock()
    r['load'] = t1 - t0; r['words_out'] = words + sum(len(n_.script().words()) for n_ in p.flow.nodes)
    res = p.flow.run(card, version, limit=limit, sleep=sleep, clock=clock); t2 = clock(); r['run'] = t2 - t1; r['flow'] = res
    if not res['ok']: r['error'] = res['error']; return r
    st, stat, nin = read_states(p, card); r['readback'] = clock() - t2; r['words_in'] = nin; r['states'] = st; r['status'] = stat; r['ok'] = True
    perblk = {}
    for nm, v_ in res['nodes'].items():
        if 'clocks' in v_: perblk[v_['blk']] = perblk.get(v_['blk'], 0) + v_['clocks']
    r['clocks'] = perblk
    return r

def run_all(p, card, version, pat, mix, passes=6, say=print, sleep=time.sleep, clock=time.time, wait_reset=None, wait_setup=None, limit=600.0):
    """image once, then passes until every mixture is finished (state step 0) or the passes are used.  -> dict with the passes and the final states"""
    out = dict(passes=[], ok=False); t0 = clock()
    words = write_image(card, host_image(p, pat, mix)); out['image_words'] = words; out['image_time'] = clock() - t0
    for n in range(passes):
        r = run_pass(p, card, version, say=say, sleep=sleep, clock=clock, wait_reset=wait_reset, wait_setup=wait_setup, limit=limit); out['passes'].append(r)
        if not r['ok']: out['error'] = r['error']; return out
        r['unfinished'] = sum(1 for s in r['states'] if s[5] != 0)
        if r['unfinished'] == 0: break
    last = out['passes'][-1]; out['states'], out['status'], out['ok'] = last['states'], last['status'], True
    return out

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
    ap.add_argument('--cap', type=int, default=24); ap.add_argument('--rounds', type=int, default=3); ap.add_argument('--passes', type=int, default=6); ap.add_argument('--seed', type=int, default=20261207); ap.add_argument('--data-base', default='0x4000'); ap.add_argument('--text')
    a = ap.parse_args(argv); P = R.parse_build(a.build)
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
    out('unmixing test, build %s, board version %d: %d mixtures, 3 patterns of 16 points, variation %s, units of %d sweeps, %d rounds a script, at most %d passes'
        % (a.build, v['version'], a.M, a.preset, a.cap, a.rounds, a.passes))
    out('the host\'s own Python answer for the check: %.2f s (not part of any run)' % t_ref); allok = True; rows = []
    for nb in blocks:
        try: p = plan_auto(a.M, nb, cap=a.cap, rounds=a.rounds, imem=imem, dsh=P['dsh']) if dbase == 'auto' else plan(a.M, nb, cap=a.cap, rounds=a.rounds, imem=imem, dsh=P['dsh'], data_base=dbase)
        except (UnmixError, JC.JobCompError, F.FlowError) as e: out('cannot plan: %s' % e); return 2
        out('blocks %d: far RAM: scripts from 0x0100 to 0x%04x, data from 0x%04x to 0x%04x (of 0x%04x)' % (nb, max(n_.at + len(n_.script().words()) for n_ in p.flow.nodes), p.FH, p.far_end, 1 << 16))
        t0 = clock(); r = run_all(p, card, v, pat, mix, passes=a.passes, say=out, sleep=sleep, clock=clock); wall = clock() - t0
        bad = check_result(p, r, want); allok &= not bad
        if r.get('ok'):
            card_s = sum(max(q['clocks'].values()) for q in r['passes'] if q['clocks']) / 50e6; run_s = sum(q['run'] for q in r['passes']); rb = sum(q['readback'] for q in r['passes'])
            load_s = r['image_time'] + sum(q['load'] for q in r['passes'])
            wout = r['image_words'] + sum(q['words_out'] for q in r['passes']); win = sum(q['words_in'] for q in r['passes'])
            out('blocks %d: wall %.2f s = load %.2f + run %.2f (card %.2f s, 50 MHz assumed, %d pass%s) + readback %.2f;  link: %d words out (%.0f KB), %d words in (%.0f KB);  abundance error %.2f points;  %s'
                % (nb, wall, load_s, run_s, card_s, len(r['passes']), '' if len(r['passes']) == 1 else 'es', rb, wout, 8 * wout / 1024, win, 4 * win / 1024, abundance_error(r['states'], A),
                   'every mixture finished and equal to the Python answer' if not bad else 'WRONG: ' + '; '.join(bad)))
            rows.append((nb, wall, load_s, run_s, card_s, rb, len(r['passes'])))
        else: out('blocks %d: %s' % (nb, '; '.join(bad)))
    if a.text: open(a.text, 'w').write('rows (blocks, wall, load, run, card, readback, passes): %r\n' % (rows,))
    out('RESULT: ' + ('PASS: every mixture finished and equal to the Python answer' if allok else 'FAIL'))
    return 0 if allok else 1

if __name__ == '__main__': sys.exit(main(sys.argv[1:]))
