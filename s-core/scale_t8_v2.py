#!/usr/bin/env python3
"""scale_t8_v2 (ledger #1905): scale_t8_v1.py (left as it is) with the SHELL NAMED: --shell (default score_shell_v48). v1 drove score_shell_v37 through scale_t1_t2_v4, which cannot read a build name with a d<DSH> part (d8192) and does not know the unit width of the build, so lw 4 and 5 were refused before a run (#1905, Alan's T8 on ht4s8u32n2i1024d8192j128: lw 0 to 3 correct, lw 4 and 5 "did not finish cleanly (code 2)"). The rig is now scale_t1_t2_v5 and the helpers scale_t5_t6_v7. Nothing else changed.
(Old header:) scale_t8_v1.py (ledger #1787): scale test T8 (mixed widths) of USAGE_MANUAL_AND_SCALE_TESTS_PLAN_v1.md, through the shell's own `run` (score_shell_v38), built on scale_t1_t2_v4.py (Rig) and scale_t5_t6_v3.py (run_lines, packing, nums, MIX).
The plan said T8 was blocked until fusion exists on the Vivado line; level 6 builds (`ht`) have run lw 0 to 5 on the card (#1693 to #1722), so it can be run on `ht8s8u32n2i1024` (8 blocks of 8 slices, 32-lane units, lw 0 to 5).
lw is the width of a job: 2**lw slices fused (lw 0 = one slice, lw 5 = 32 lanes; in an 8-slice block a wider job holds the largest aligned group the block has, 8 slices).
  (a) LADDER: for each width lw = 0 to 5 one run of one job of every kind (vsum vscale vgain vprefix vmax vmin vxor vcount crc32), 3 to 60 data words, random data and arguments, all at that width.  Prints per width how many of the 9 were correct and, if not, which kinds, so a kind that fails at one width shows up by name.
  (b) MIXED: R rounds (default 5) of N random jobs (default 40), each job with its own random width 0 to 5 (all the kinds, all the widths together on the blocks), planned and packed by the shell (the packing is printed), every answer compared by the shell with the Python answer.
A run that gives no answer (the link failed) is NO ANSWER, not wrong.  A wrong or refused job is WRONG with its kind and width.  Needs the build loaded.
  nix shell nixpkgs#openocd --command python3 scale_t8_v1.py [--blocks 8] [--build ht8s8u32n2i1024] [--rounds 5] [--jobs 40] [--seed 8] [--log t8.log] [--dry]
One RESULT line; exit 0 all good, 1 a wrong answer, 2 refused to start, 3 no wrong answer but some runs gave no answer."""
import sys, os, re, time, random, argparse
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import scale_t1_t2_v5 as T
import scale_t5_t6_v7 as M

KINDS = [k for k, _ in M.MIX]
WIDTHS = [0, 1, 2, 3, 4, 5]


def add_line(rng, kind, arg0, lw):
    n = rng.randint(3, 60) if kind != 'crc32' else rng.randint(4, 40)
    arg = arg0 if kind in ('vsum', 'vmax', 'vmin', 'crc32') else rng.randint(1, 255) if kind in ('vgain', 'vxor') else rng.randint(1, 9) if kind == 'vscale' else rng.getrandbits(31)
    return 'add %s %s%s lw=%d' % (kind, M.nums(rng, n), (' arg=%d' % arg) if arg0 or kind in ('vgain', 'vscale', 'vxor', 'vcount') else '', lw)


def ladder_lines(rng, lw): return ['clear'] + [add_line(rng, k, a, lw) for k, a in M.MIX]


def mixed_lines(rng, njobs):
    lines = ['clear']
    for _ in range(njobs):
        k, a = rng.choice(M.MIX); lines.append(add_line(rng, k, a, rng.choice(WIDTHS)))
    return lines


def wrong_text(r, lines):
    """-> 'kind@lw: what the shell said' for each wrong job (job numbers follow the add lines)"""
    adds = [l for l in lines if l.startswith('add ')]; out = []
    for j, txt in r['bad'][:6]:
        l = adds[j] if j < len(adds) else ''; m = re.match(r'add (\w+) .*lw=(\d)', l)
        out.append('%s@lw%s: %s' % (m.group(1) if m else '?', m.group(2) if m else '?', txt[:90]))
    return out


def t8(rig, rounds, njobs, seed, put=print):
    out = dict(ladder=[], rows=[], wrong=0, noanswer=0, setup=0, jobs=0, correct=0, bad_cells=[])
    rng = random.Random(seed)
    for lw in WIDTHS:
        lines = ladder_lines(rng, lw); r = M.run_lines(rig, lines)
        if r['status'] == 'setup': out['setup'] += 1; put('lw %d: setting up failed: %s' % (lw, r['text'].strip()[-160:])); out['ladder'].append((lw, 'setup')); continue
        if r['status'] == 'noanswer':
            out['noanswer'] += 1; out['ladder'].append((lw, 'noanswer')); put('lw %d: NO ANSWER: %s' % (lw, ' | '.join(l for l in r['text'].split('\n') if 'error' in l.lower())[:160])); continue
        out['jobs'] += r['total']; out['correct'] += r['correct']; note = ''
        if r['status'] == 'wrong': out['wrong'] += 1; w = wrong_text(r, lines); out['bad_cells'] += [x.split(':')[0] for x in w]; note = '  WRONG: ' + '; '.join(w)
        out['ladder'].append((lw, r['status']))
        put('lw %d: %s of %s correct, slowest block %s clocks, %.1f s%s' % (lw, r['correct'], r['total'], r['slowest'], r['seconds'], note))
    for rd in range(1, rounds + 1):
        lines = mixed_lines(rng, njobs); n_by = {w: sum(1 for l in lines if l.endswith('lw=%d' % w)) for w in WIDTHS}
        for l in lines:
            o, e, _ = rig.do(l)
            if e: out['setup'] += 1; put('round %d: setting up %r failed: %s' % (rd, l[:50], o.strip()[-120:])); break
        else:
            po, pe, _ = rig.do('plan'); blocks = M.packing(po); batches = sum(len(b[2]) for b in blocks)
            t0 = time.time(); text, errs, runs = rig.do('run'); dt = time.time() - t0
            m = re.search(r'(\d+) of (\d+) jobs correct', text); r = dict(text=text, bad=[(int(x.group(1)), x.group(2) + ': ' + x.group(3)) for x in re.finditer(r'^\s+job (\d+) \((\w+)\): (.*)$', text, re.M)])
            widths = ' '.join('lw%d:%d' % (w, n_by[w]) for w in WIDTHS)
            if not m: out['noanswer'] += 1; out['rows'].append((rd, 'noanswer')); put('round %d of %d: NO ANSWER (%s)  %.1f s' % (rd, rounds, ' | '.join(l for l in text.split('\n') if 'error' in l.lower())[:140], dt)); continue
            c, tot = int(m.group(1)), int(m.group(2)); out['jobs'] += tot; out['correct'] += c; note = ''
            if c != tot: out['wrong'] += 1; w = wrong_text(r, lines); out['bad_cells'] += [x.split(':')[0] for x in w]; note = '  WRONG: ' + '; '.join(w)
            out['rows'].append((rd, 'ok' if c == tot else 'wrong'))
            put('round %d of %d: %d jobs (%s), %d batches: %d of %d correct, %.1f s%s' % (rd, rounds, njobs, widths, batches, c, tot, dt, note))
            put('   packing: ' + '; '.join('block %d: %d jobs in %d batches' % (b, j, len(s)) for b, j, s in blocks))
    return out


def main(argv):
    ap = argparse.ArgumentParser(description=__doc__.split('\n')[0]); ap.add_argument('--seed', type=int, default=8); ap.add_argument('--rounds', type=int, default=5); ap.add_argument('--jobs', type=int, default=40)
    ap.add_argument('--blocks', type=int, default=8); ap.add_argument('--build', default='ht8s8u32n2i1024'); ap.add_argument('--log'); ap.add_argument('--shell', default='score_shell_v48'); ap.add_argument('--dry', action='store_true'); a = ap.parse_args(argv)
    if not (1 <= a.rounds <= 100) or not (1 <= a.jobs <= 200) or not (1 <= a.blocks <= 64): print('RESULT: refused: rounds must be 1 to 100, jobs 1 to 200, blocks 1 to 64'); return 2
    print('JTAG clock: ' + T.jtag_clock())
    def put(s):
        print(s)
        if a.log: open(a.log, 'a').write(s + '\n')
    if a.dry:
        print('T8: ladder lw %s x kinds %s (one job of each kind per run, 6 runs); then %d rounds of %d random jobs with random widths 0 to 5; seed %d; %d blocks, build %s' % (WIDTHS, KINDS, a.rounds, a.jobs, a.seed, a.blocks, a.build))
        print('first ladder run, first lines:'); [print('  ' + l[:100]) for l in ladder_lines(random.Random(a.seed), 0)[:3]]; print('RESULT: dry run, nothing sent to the card'); return 0
    try: rig = T.Rig(shell_module=__import__('importlib').import_module(a.shell), build=a.build, blocks=a.blocks)
    except Exception as e: print('RESULT: refused: the shell could not start: %s: %s' % (type(e).__name__, e)); return 2
    for l in ['use ' + a.build, 'set blocks %d' % a.blocks, 'set lw none', 'set fused-split on']:
        o, e, _ = rig.do(l)
        if e: print('RESULT: stopped: setting up %r failed: %s' % (l, o.strip()[-200:])); return 2
    t0 = time.time(); o = t8(rig, a.rounds, a.jobs, a.seed, put)
    bad = o['wrong'] or o['setup']; part = o['noanswer']
    cells = sorted(set(o['bad_cells'])); msg = 'every answer correct at every width lw 0 to 5, alone (ladder) and mixed (%d rounds): %d of %d jobs' % (a.rounds, o['correct'], o['jobs'])
    tail = '%.0f s; JTAG clock %s' % (time.time() - t0, T.jtag_clock())
    print('RESULT: %s  (%s)' % (msg if not bad and not part else ('FAULT FOUND%s: %d of %d jobs correct' % ((' in ' + ', '.join(cells[:8])) if cells else '', o['correct'], o['jobs']) if bad else 'no wrong answer, but %d run(s) gave no answer (%d of %d jobs correct)' % (part, o['correct'], o['jobs'])), tail))
    return 1 if bad else (3 if part else 0)


if __name__ == '__main__': sys.exit(main(sys.argv[1:]))
