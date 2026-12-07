#!/usr/bin/env python3
"""scale_t7_v3.py (ledger #1906): scale_t7_v2.py (left as it is) with the SHELL NAMED (--shell, default score_shell_v48), the rig scale_t1_t2_v5 and the helpers scale_t5_t6_v7: v2 drove score_shell_v37 (through scale_t1_t2_v3), which cannot read the build name ht4s8u32n2i1024d8192j128 (#1905, T8). The rig now gets the number of blocks too (v2 did not pass it). Nothing else changed.
(Old header:) scale_t7_v2.py (ledger #1780): scale_t7_v1.py (left as it is) with one change: after a no-answer run v1 waited 2 s and gave up at the fifth in a row, about 10 s after the first (card run of 3 Dec: 15 no-answer runs in 126, all but the last five recovered by themselves, the last five were back-to-back and the test stopped after 15.7 min of a 60-minute soak).  v2 waits longer each time (2, 5, 10, 20, 30, 30, 30, 30, 30, 30 s, about 3 minutes (187 s of waiting) in all) and gives up only if the link has not answered once in that time.  Otherwise as v1.  scale_t7_v1.py: scale test T7 (soak) of USAGE_MANUAL_AND_SCALE_TESTS_PLAN_v1.md, through the shell's own `run` (score_shell_v37), built on scale_t1_t2_v3.py (Rig) and scale_t5_t6_v2.py (mix_lines, run_lines).
Runs random mixed batches (default 40 jobs of the T6 kinds, a new random mix each time) on all blocks for a set time (default 60 minutes).  Every answer is compared by the shell with the Python answer.
  * STOPS at the first wrong answer (exit 1) and keeps a dump file t7_dump_<time>.txt: the exact job lines that were run, the seed, the shell's text, and the card's answers, so the run can be repeated.
  * A run that gives no answer (the link dropped) is counted, the shell's OpenOCD links are closed and the run goes on after 2 s; the wait grows with each run in a row that gives no answer (2, 5, 10, 20, then 30 s) and 10 in a row, about 3 minutes (187 s of waiting), stop the test (exit 3): the link is not coming back.
  * Every --probe-every runs (default 10) the same fixed eight-job set A of T1 is run as a probe: its answers must equal the first probe's, and the slowest block's clocks are reported (spread and trend, as in T1) so slow drift shows.
  * A progress line every --report seconds (default 300) and one line per run (--quiet: only problems and the progress lines).
Needs the build loaded.  Use --blocks 8 for an 8-block build (default 4).
  nix shell nixpkgs#openocd --command python3 scale_t7_v2.py [--minutes 60] [--jobs 40] [--blocks 4] [--seed 7] [--build ht4s8u32n2i1024] [--log t7.log] [--quiet] [--dry]
One RESULT line; exit 0 the whole time clean, 1 a wrong answer (dump kept), 2 refused to start, 3 no wrong answer but runs gave no answer (or the link did not come back), 4 stopped by Ctrl-C with nothing wrong so far."""
import sys, os, re, time, random, argparse
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import scale_t1_t2_v5 as T
import scale_t5_t6_v7 as M

BACKOFF = [2.0, 5.0, 10.0, 20.0, 30.0, 30.0, 30.0, 30.0, 30.0, 30.0]      # seconds waited after the 1st, 2nd, ... no-answer run in a row (my choice, not measured)
GIVE_UP = len(BACKOFF)


def soak(rig, minutes, njobs, seed, probe_every=10, report=300.0, say=print, quiet=False, now=time.time, sleep=time.sleep, dump_dir='.'):
    """-> dict(runs, jobs, correct, noanswer, wrong_run, dump, probes, probe_differ, clock_stats, gave_up, interrupted, seconds)"""
    st = dict(runs=0, jobs=0, correct=0, noanswer=0, wrong_run=None, dump=None, probes=0, probe_differ=0, gave_up=False, interrupted=False, setup=None, clock_stats={})
    t0 = now(); end = t0 + minutes * 60.0; last_rep = t0; in_a_row = 0; base = None; clocks = []; rng = random.Random(seed); slow_lo = slow_hi = None
    try:
        while now() < end:
            n = st['runs'] + 1; probe = probe_every and n % probe_every == 0
            if probe: lines = T.job_lines('A')
            else: lines = M.mix_lines(rng, njobs)
            r = M.run_lines(rig, lines); tag = 'probe A' if probe else '%d jobs' % (len(lines) - 1)
            if r['status'] == 'setup': st['setup'] = r['text'].strip()[-200:]; say('run %d: setting up failed: %s' % (n, st['setup'])); break
            st['runs'] = n
            if r['status'] == 'noanswer':
                st['noanswer'] += 1; in_a_row += 1
                say('run %d (%s): NO ANSWER (%d in a row): %s' % (n, tag, in_a_row, ' | '.join(l for l in r['text'].split('\n') if 'error' in l.lower() or 'not' in l.lower())[:200]))
                if in_a_row >= GIVE_UP: st['gave_up'] = True; break
                rig.release_link(wait=0); sleep(BACKOFF[min(in_a_row, len(BACKOFF)) - 1]); continue
            in_a_row = 0; st['jobs'] += r['total']; st['correct'] += r['correct']
            if r['slowest'] is not None:
                slow_lo = r['slowest'] if slow_lo is None else min(slow_lo, r['slowest']); slow_hi = r['slowest'] if slow_hi is None else max(slow_hi, r['slowest'])
            if r['status'] == 'wrong':
                st['wrong_run'] = n; path = os.path.join(dump_dir, 't7_dump_%s.txt' % time.strftime('%Y%m%d_%H%M%S')); st['dump'] = path
                try:
                    with open(path, 'w') as f: f.write('T7 wrong answer in run %d (%s), seed %d, %d of %d correct\n\n--- job lines run (paste into the shell to repeat) ---\n%s\n\n--- shell text ---\n%s\n\n--- card answers ---\n%s\n' % (n, tag, seed, r['correct'], r['total'], '\n'.join(lines), r['text'], r['answers']))
                except OSError as e: st['dump'] = 'could not write %s: %s' % (path, e)
                say('run %d (%s): WRONG: %s of %s correct; %s  dump: %s' % (n, tag, r['correct'], r['total'], '; '.join('job %d %s' % b for b in r['bad'][:4]), st['dump'])); break
            if probe:
                st['probes'] += 1
                if base is None: base = r['answers']
                elif r['answers'] != base: st['probe_differ'] += 1; say('run %d: probe A answers DIFFER from the first probe (shell says all correct)' % n)
                if r['slowest'] is not None: clocks.append((n, 'A', r['slowest']))
            if not quiet: say('run %d (%s): %s of %s correct, slowest block %s clocks  %.1f s' % (n, tag, r['correct'], r['total'], r['slowest'], r['seconds']))
            if now() - last_rep >= report:
                last_rep = now(); say('--- %.0f min of %.0f: %d runs, %d jobs, %d correct, %d no answer, slowest-block clocks seen %s to %s ---' % ((now() - t0) / 60, minutes, st['runs'], st['jobs'], st['correct'], st['noanswer'], slow_lo, slow_hi))
    except KeyboardInterrupt: st['interrupted'] = True
    st['seconds'] = now() - t0; st['clock_stats'] = T.clock_stats(clocks); return st


def main(argv):
    ap = argparse.ArgumentParser(description=__doc__.split('\n')[0]); ap.add_argument('--minutes', type=float, default=60.0); ap.add_argument('--jobs', type=int, default=40); ap.add_argument('--blocks', type=int, default=4)
    ap.add_argument('--seed', type=int, default=7); ap.add_argument('--probe-every', type=int, default=10); ap.add_argument('--report', type=float, default=300.0); ap.add_argument('--build', default='ht4s8u32n2i1024')
    ap.add_argument('--log'); ap.add_argument('--shell', default='score_shell_v48'); ap.add_argument('--quiet', action='store_true'); ap.add_argument('--dry', action='store_true'); a = ap.parse_args(argv)
    if not (0 < a.minutes <= 720) or not (1 <= a.jobs <= 200) or not (1 <= a.blocks <= 64) or a.probe_every < 0: print('RESULT: refused: minutes must be above 0 and at most 720, jobs 1 to 200, blocks 1 to 64, probe-every 0 or more'); return 2
    print('JTAG clock: ' + T.jtag_clock())
    def put(s):
        print(s)
        if a.log: open(a.log, 'a').write(s + '\n')
    if a.dry:
        print('T7: %.0f minutes of random mixes of %d jobs (kinds %s) on %d blocks, seed %d; a fixed probe set every %d runs; progress every %.0f s' % (a.minutes, a.jobs, [k for k, _ in M.MIX], a.blocks, a.seed, a.probe_every, a.report))
        print('first run, first lines:'); [print('  ' + l[:100]) for l in M.mix_lines(random.Random(a.seed), a.jobs)[:4]]; print('RESULT: dry run, nothing sent to the card'); return 0
    try: rig = T.Rig(shell_module=__import__('importlib').import_module(a.shell), build=a.build, blocks=a.blocks)
    except Exception as e: print('RESULT: refused: the shell could not start: %s: %s' % (type(e).__name__, e)); return 2
    try: rig.prepare()
    except RuntimeError as e: print('RESULT: stopped: %s' % e); return 2
    o, e, _ = rig.do('set blocks %d' % a.blocks)
    if e: print('RESULT: stopped: set blocks %d failed: %s' % (a.blocks, o.strip()[-200:])); return 2
    st = soak(rig, a.minutes, a.jobs, a.seed, a.probe_every, a.report, say=put, quiet=a.quiet)
    for w, s in st['clock_stats'].items(): put('probe set %s: %d probes, slowest-block clocks %d to %d, spread %.3f %%, trend %+.3f %%' % (w, s['n'], s['lo'], s['hi'], s['spread_pct'], s['trend_pct']))
    tail = '%d runs, %d of %d jobs correct, %d no answer, %d probes (%d differing), %.1f min, JTAG clock %s' % (st['runs'], st['correct'], st['jobs'], st['noanswer'], st['probes'], st['probe_differ'], st['seconds'] / 60, T.jtag_clock())
    if st['setup']: print('RESULT: stopped, setting up a run failed: %s  (%s)' % (st['setup'], tail)); return 2
    if st['wrong_run'] or st['probe_differ']: print('RESULT: FAULT FOUND: %s  (%s)' % ('wrong answer in run %d, dump %s' % (st['wrong_run'], st['dump']) if st['wrong_run'] else 'a probe gave different answers from the first', tail)); return 1
    if st['gave_up']: print('RESULT: stopped, %d no-answer runs in a row (about %.0f s of waiting), the link is not coming back; no wrong answer  (%s)' % (GIVE_UP, sum(BACKOFF[:-1]), tail)); return 3
    if st['interrupted']: print('RESULT: stopped by you, no wrong answer so far  (%s)' % tail); return 4
    print('RESULT: %s  (%s)' % ('no wrong answer for the whole time' if not st['noanswer'] else 'no wrong answer, but %d run(s) gave no answer' % st['noanswer'], tail)); return 3 if st['noanswer'] else 0


if __name__ == '__main__': sys.exit(main(sys.argv[1:]))
