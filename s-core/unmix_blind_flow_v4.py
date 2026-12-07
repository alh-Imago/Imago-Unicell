#!/usr/bin/env python3
"""unmix_blind_flow_v4.py (ledger #1899; clone of v3 plus a family check for the AT027 scans: the fumaric fraction in each file name (Fum0375, Fum05, Fum0625) gives the family named in the group's list (0.625 MOF-801-like, 0.5 new phase, 0.375 UiO-66-like) and after every start the run prints how each family spreads over the three patterns; --no-families turns it off. v3: clone of v2 plus --xy FOLDER...: run on real scans, one .xy file a mixture, read and cleaned by unmix_import_v1 -- there is then no truth, so no error figure; the result is the cost, the abundance table and the recovered patterns, and the card is still checked against Python every iteration. v2: clone of v1 plus an early stop: when an iteration gives the same counts and cost as the one before, the loop is at a fixed point and every later iteration would be identical, so it stops; --no-stop keeps v1's behaviour). v1: ledger #1892: BLIND unmixing with the card doing the separation (the thesis's Algorithm 3: averaging + separation, repeated).
Each iteration the PC rebuilds the three basis patterns (averaging, 1-D barycentre, exact: unmix_blind_ref_v1.average), writes the new pattern image and the mixtures to the card, the card runs the 64-point separation of unmix_flow_v7 (multiply unit, resumable units, passes) for EVERY mixture, the PC reads the counts back, reads the transport plan off the merge sweep and averages again.  The card's answer for every mixture is checked against the Python answer each iteration (--no-check turns that off: it costs about 0.3 s a mixture).
The offline loop of the same name (unmix_blind_ref_v1.py) is the answer this must equal: same start, same integers.

  python3 unmix_blind_flow_v2.py --build ht4s8u32n2i1024d8192j128 --M 60 --iters 10 --preset medium
Requires a build with the multiply unit (name starting hm, hq, hp, hr, hs or ht), as unmix_flow_v7.py.
Options: --build (required), --M (60), --iters (10), --starts (1; more random starts, the lowest total cost is kept), --preset low|medium|high, --seed, --blocks (one number, default 4), --cap, --rounds, --passes, --group-size, --no-check, --no-stop, --text FILE.
"""
import sys, os, time
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); sys.path.insert(0, os.path.join(HERE, 'fpga'))
import numpy as np
import unmix_flow_v7 as F7
import unmix_blind_ref_v1 as BR
import unmix_ref_v1 as U
import unmix_import_v1 as IM
import programs.examples_v13 as E
import jobcomp as JC, blockflow_v1 as F
import host_sc as hs

ASTEP, ND, NPAT = F7.ASTEP, E.ND, F7.NPAT


def images(B, csig_q):
    """the pattern image of these bases and the mixture images (they do not depend on the bases)"""
    bx = [BR.quant_pos(b[0]) for b in B]; bw = [BR.quant_w(b[1]) for b in B]
    bs = [list(zip(bx[i].tolist(), bw[i].tolist())) for i in range(len(B))]
    pat = None; mix = []
    for cx, cw1 in csig_q:
        st = E.pack_static(bs, list(zip(cx.tolist(), cw1.tolist())), ASTEP)
        if pat is None: pat = st[:NPAT]
        mix.append(st[NPAT:])
    return pat, mix, bx, bw


FAMILY = {0.625: 'MOF-801-like', 0.5: 'new phase', 0.375: 'UiO-66-like'}


def family_of(name):
    """fumaric fraction from a file name like AT027-10_ML075_Fum0625_BDC035_...: the digits after 'Fum' are the fraction after '0.' (0375 -> 0.375, 05 -> 0.5, 050 -> 0.50); None if the name has none"""
    import re
    m = re.search(r'Fum0(\d+)', name)
    return float('0.' + m.group(1)) if m else None


def family_lines(names, ab):
    """per family: how many scans, mean abundance on each pattern, the pattern each scan mostly uses.  A family with no labelled scan is not printed."""
    fam = [family_of(n) for n in names]; out = []
    for f in sorted(set(x for x in fam if x is not None), reverse=True):
        rows = ab[[i for i, x in enumerate(fam) if x == f]]
        out.append('    %-13s (Fum %.3f) %2d scans: mean on patterns %s | mostly: %s' % (FAMILY.get(f, '?'), f, len(rows), ' '.join('%.2f' % x for x in rows.mean(0)), ''.join(str(1 + int(np.argmax(r))) for r in rows)))
    return out


def reseed_dead(B, csig):
    """a basis pattern that no mixture uses any more (all its abundances 0) has no average: v1/v2 made it NaN.  Here it restarts from the mixture farthest (squared W2) from the other patterns.  -> (bases, [(basis, mixture)] reseeded)"""
    dead = [i for i, b in enumerate(B) if not np.isfinite(b[0]).all()]
    if not dead: return B, []
    B = list(B); done = []
    live = [b for i, b in enumerate(B) if i not in dead]
    for i in dead:
        far = [min([BR.w2sq_float(np.sort(c[0]), c[1][np.argsort(c[0])] / c[1].sum(), b[0], b[1]) for b in live] or [0.0]) for c in csig]
        j = int(np.argmax(far)); o = np.argsort(csig[j][0]); B[i] = (np.asarray(csig[j][0])[o], np.asarray(csig[j][1])[o] / csig[j][1].sum()); live.append(B[i]); done.append((i, j))
    return B, done


def blind_loop(csig, K, iters, rng, sep, say=None, tsig=None, A=None, stop=True):
    """Algorithm 3, one random start.  sep(pat, mix) -> (counts [M x K], total cost, info dict): where the separation runs.  -> (bases, counts, total, per-iteration log).  stop: end when an iteration repeats the one before (same counts, same cost): the averaging and the separation are both deterministic, so the rest would repeat it"""
    M = len(csig)
    csig_q = [(BR.quant_pos(c[0]), BR.quant_w(c[1])) for c in csig]
    cpos = np.array([np.sort(c[0]) for c in csig])
    r = rng.dirichlet(np.ones(K), size=(M, ND))
    cw = np.array([c[1] / c[1].sum() for c in csig])
    M_ij = np.transpose(r * cw[:, :, None], (0, 2, 1)); a = M_ij.sum(axis=2); log = []; prev = None
    for it in range(iters):
        with np.errstate(invalid='ignore', divide='ignore'): B = BR.average(cpos, M_ij, a)
        B, reseeded = reseed_dead(B, csig)
        pat, mix, bx, bw = images(B, csig_q)
        counts, total, info = sep(pat, mix)
        M_ij = np.array([BR.split_plan(bx, bw, counts[j], csig_q[j][0], csig_q[j][1]) for j in range(M)]).astype(float); a = counts / ASTEP
        row = dict(iter=it, cost=total, info=info, reseeded=reseeded)
        same = stop and prev is not None and prev[0] == total and (prev[1] == counts).all(); prev = (total, counts.copy()); row['same'] = bool(same)
        if tsig is not None:
            d, perm = BR.best_perm(B, tsig); At = np.zeros_like(A); At[:, list(perm)] = counts / ASTEP; row['err'] = float(np.abs(At - A).mean() * 100)
        log.append(row)
        if say: say(row)
        if same: break
    return B, counts, total, log


def offline_sep(pat, mix):
    """the Python answer (what the card must equal)"""
    st = F7.expected(pat, mix)
    return np.array([s[0:3] for s in st], np.int64), sum(s[3] for s in st), {}


def card_sep(p, card, v, passes, check, out, clock):
    def sep(pat, mix):
        t0 = clock(); R_ = F7.run_groups(p, card, v, pat, mix, passes=passes, say=lambda *x: None, clock=clock); wall = clock() - t0
        if not R_['ok']: raise F7.UnmixError('a group did not finish: %s' % '; '.join(str(o.get('error')) for o in R_['groups'] if not o.get('ok')))
        bad = []
        if check:
            for gi, o in enumerate(R_['groups']): bad += ['group %d: %s' % (gi + 1, x) for x in F7.check_result(p, o, F7.want_of(pat, o))]
        else:
            bad = ['%d mixtures not finished' % sum(1 for s in R_['states'] if s[5] != 0)] if any(s[5] != 0 for s in R_['states']) else []
        load = run = card_s = rb = 0.0; npass = 0
        for o in R_['groups']:
            load += o['image_time'] + sum(q['load'] for q in o['passes']); run += sum(q['run'] for q in o['passes']); rb += sum(q['readback'] for q in o['passes'])
            card_s += sum(max(q['clocks'].values()) for q in o['passes'] if q['clocks']) / 50e6; npass += len(o['passes'])
        info = dict(wall=wall, load=load, run=run, card=card_s, readback=rb, passes=npass, bad=bad)
        if bad: raise F7.UnmixError('wrong or unfinished: ' + '; '.join(bad))
        st = R_['states']
        return np.array([s[0:3] for s in st], np.int64), sum(s[3] for s in st), info
    return sep


def main(argv=None, open_board=None, out=print, sleep=time.sleep, clock=time.time):
    import argparse, ram_kept_v3 as R
    ap = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    ap.add_argument('--build', required=True); ap.add_argument('--M', type=int, default=60); ap.add_argument('--iters', type=int, default=10); ap.add_argument('--starts', type=int, default=1)
    ap.add_argument('--preset', default='medium', choices=sorted(U.PRESETS)); ap.add_argument('--seed', type=int, default=20261207); ap.add_argument('--blocks', type=int, default=4)
    ap.add_argument('--cap', type=int, default=32); ap.add_argument('--rounds', type=int, default=3); ap.add_argument('--passes', type=int, default=6); ap.add_argument('--group-size', type=int, default=0)
    ap.add_argument('--xy', nargs='+', help='folders of .xy files (one file a mixture) instead of the toy data'); ap.add_argument('--lo', type=float, default=4.0); ap.add_argument('--hi', type=float, default=21.5); ap.add_argument('--save', help='write the recovered patterns and abundances to FILE.npz'); ap.add_argument('--no-families', action='store_true'); ap.add_argument('--no-check', action='store_true'); ap.add_argument('--no-stop', action='store_true'); ap.add_argument('--text')
    a = ap.parse_args(argv); P = R.parse_build(a.build)
    if a.build[:2] not in ('hm', 'hq', 'hp', 'hr', 'hs', 'ht'): out('this program needs a build with the multiply unit (name starting hm, hq, hp, hr, hs or ht); %s has none' % a.build); return 2
    if a.blocks < 1 or a.blocks > P['blocks']: out('this build has %d blocks; --blocks asks for %d' % (P['blocks'], a.blocks)); return 2
    if open_board is None:
        os.environ.setdefault('SCORE_JTAG_K', str(P['k'])); open_board = lambda: hs.Board('jtag')
    b = open_board(); card = R.Card(b, sleep=sleep); v = b.version()
    if v['version'] < 11: out('not the batch-sequencer design (board version %d)' % v['version']); return 2
    imem = v.get('imem_words', 1024)
    if a.xy:
        found = IM.find_xy(a.xy)
        if not found: out('no .xy files found under: %s (a folder that does not exist, or one with no .xy files in it or below it; check the path)' % ' '.join(a.xy)); return 2
        d = IM.load(a.xy, a.lo, a.hi)
        for nm, why in d['skipped']: out('left out: %s (%s)' % (nm, why))
        if len(d['names']) < 3: out('%d .xy files found but fewer than 3 usable (the others were left out, see above)' % len(found)); return 2
        names = d['names']; csig = IM.signatures(d); a.M = len(csig); A = None; tsig = None
        U.ProblemInt.POS_MAX = 127; U.ProblemInt.WTOT = 2048
    else:
        pat0, mix0, A, (grid, bd, mixes) = F7.make_problem(a.M, a.preset, a.seed)
        tsig = [U.signature(grid, bd[i], ND) for i in range(3)]; csig = [U.signature(grid, mixes[j], ND) for j in range(a.M)]; names = None
    try:
        per_run = a.group_size or F7.capacity(a.blocks, cap=a.cap, rounds=a.rounds, imem=imem, dsh=P['dsh'])
        G, ng = F7.split_groups(a.M, per_run); p = F7.plan_auto(G, a.blocks, cap=a.cap, rounds=a.rounds, imem=imem, dsh=P['dsh'])
    except (F7.UnmixError, JC.JobCompError, F.FlowError) as e: out('cannot plan: %s' % e); return 2
    out('blind unmixing, build %s: %d mixtures of %d points, 3 unknown patterns, %s, %d iterations x %d start%s, %d blocks, %d group%s of %d, separation on the card, averaging on the PC, answers %s'
        % (a.build, a.M, ND, ('real scans (.xy), %.1f..%.1f' % (a.lo, a.hi)) if a.xy else 'variation ' + a.preset, a.iters, a.starts, '' if a.starts == 1 else 's', a.blocks, ng, '' if ng == 1 else 's', G, 'unchecked' if a.no_check else 'checked against Python every iteration'))
    sep = card_sep(p, card, v, a.passes, not a.no_check, out, clock)
    def say(row):
        i = row['info']
        if row['reseeded']: out('  (pattern %s had no abundance left and was restarted from mixture %s)' % (', '.join(str(i + 1) for i, j in row['reseeded']), ', '.join(str(j + 1) for i, j in row['reseeded'])))
        out('  iter %2d: cost %d%s%s' % (row['iter'] + 1, row['cost'], ', error vs truth %.2f points' % row['err'] if 'err' in row else '',
            '' if not i else ', wall %.2f s = load %.2f + run %.2f (card %.2f s) + readback %.2f, %d pass%s' % (i['wall'], i['load'], i['run'], i['card'], i['readback'], i['passes'], '' if i['passes'] == 1 else 'es')))
    best = None; t_all = clock(); tot_card = tot_wall = 0.0; n_runs = 0
    for s in range(a.starts):
        out('start %d of %d' % (s + 1, a.starts)); t0 = clock()
        try: B, cnt, tot, log = blind_loop(csig, 3, a.iters, np.random.default_rng(a.seed * 100 + s), sep, say=say, tsig=tsig, A=A, stop=not a.no_stop)
        except F7.UnmixError as e: out('FAIL: %s' % e); return 1
        tot_card += sum(r['info']['card'] for r in log); tot_wall += clock() - t0
        if log[-1]['same']: out('converged: iteration %d repeats iteration %d (same counts and cost); the remaining %d would repeat it, so the loop stops' % (len(log), len(log) - 1, a.iters - len(log)))
        n_runs += len(log)
        if tsig is not None:
            d, perm = BR.best_perm(B, tsig); At = np.zeros_like(A); At[:, list(perm)] = cnt / ASTEP; err = float(np.abs(At - A).mean() * 100)
            out('start %d: final cost %d, error %.2f points, basis distance^2 %.5f' % (s + 1, tot, err, d))
        else:
            err = d = float('nan'); out('start %d: final cost %d' % (s + 1, tot))
            if not a.no_families:
                for ln in family_lines(names, cnt / ASTEP): out(ln)
        if best is None or tot < best[0]: best = (tot, err, d, s + 1, B, cnt)
    if a.xy:
        if not a.no_families:
            out('families of the best start by cost:')
            for ln in family_lines(names, best[5] / ASTEP): out(ln)
        out('abundances of the best start (3 patterns, each row adds to 1):')
        for nm, row in zip(names, best[5] / ASTEP): out('  %-64s %s' % (nm[:64], ' '.join('%5.2f' % x for x in row)))
        if a.save: np.savez(a.save, names=np.array(names), abundances=best[5] / ASTEP, positions=np.array([b[0] for b in best[4]]), cost=best[0], lo=a.lo, hi=a.hi); out('saved %s' % a.save)
    out('best start by cost: %d (cost %d)%s;  card time %.1f s of %.1f s wall for %d separation runs' % (best[3], best[0], '' if a.xy else ', error %.2f points, basis distance^2 %.5f' % (best[1], best[2]), tot_card, clock() - t_all, n_runs))
    if a.text: open(a.text, 'w').write('best (cost, error, distance2, start): %r; card %.2f s, wall %.2f s\n' % (best, tot_card, clock() - t_all))
    out('RESULT: PASS: every iteration finished' + ('' if a.no_check else ' and equal to the Python answer'))
    return 0


if __name__ == '__main__': sys.exit(main(sys.argv[1:]))
