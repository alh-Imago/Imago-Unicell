#!/usr/bin/env python3
"""scale_t1_t2_v5.py (ledger #1827): scale_t1_t2_v4.py (left as it is) with a `--shell` option (default score_shell_v41): v4's rig starts score_shell_v37 when given none, which cannot read the build names with a d<DSH> part (d8192) and would make T2 load the wrong bitstream; nothing else changed.
(Old header of v4:) scale_t1_t2_v4.py (ledger #1781): scale_t1_t2_v3.py (left as it is) with one addition: a `blocks` setting (Rig(blocks=N), `--blocks N`, default 4 as before) so the same tests can run on an 8-block build; nothing else changed.  scale_t1_t2_v3.py (ledger #1778): scale_t1_t2_v2.py (left as it is) with ONE correction: a run in which a job gives a wrong answer ends with a failure code, the shell then prints "the run did not finish cleanly ... nothing to compare" and counts an error, and v2 called such a run NO ANSWER (so a wrong answer would have been reported as "no wrong answer, but N runs gave no answer", exit 3).  v3 reads "N of M jobs correct" and the clocks from the run's own text, so a wrong answer is WRONG; a run is NO ANSWER only when that line is missing.  The card runs of #1775 and #1776 are not affected: every answered run was 8 of 8 correct and the three no-answer runs of T1 were link errors (their text said so).  scale_t1_t2_v2.py (ledger #1775): scale_t1_t2_v1.py (left as it is) after Alan's first card runs (#1775): v2 (1) closes the OpenOCD links that `run` leaves open in this process BEFORE every `load` (the loader said "unable to open ftdi device: -5", libftdi's "unable to claim", on every load after the first run), (2) tries a load twice (waiting 5 s) and counts the second tries, and (3) reports the clock counts as spread and trend instead of calling any difference a drift (v1 called a 6-clock spread in 393,540 a FAULT).  scale_t1_t2_v1.py (ledger #1774): scale tests T1 (repeat) and T2 (reload) of USAGE_MANUAL_AND_SCALE_TESTS_PLAN_v1.md, driven through the shell's own `run` and `load` (score_shell_v37), so they test what you use.
T1 repeat   the eight-job set of batches/ht4_unlike_jobs.score (eight different programs, one slice each, 4 blocks) is run N times (default 100) on the card WITHOUT reloading the bitstream.  The data ALTERNATES between two different sets
            (run 1 set A, run 2 set B, ...), so anything left over from the run before (shared RAM, queues, counters) would give a WRONG answer in the next run, not the same answer again.  After each run: the shell's own check against its
            Python answers (8 of 8 correct), the answers compared word for word with the first run on the same data set, and the slowest block's clocks, which must not drift (the spread and the trend of the clock counts are reported; above 0.05 % is called drift).
T2 reload   `load BUILD` then the same eight jobs (set A), N cycles (default 10); each cycle must load cleanly (first-read test healthy, label written), give 8 of 8 correct, the same answers as cycle 1 and the same clocks.
A run that gives no answer (the link failed) is counted as NO ANSWER, not as wrong; it does not stop the test (the shell's own link check has already tried 4 times); a wrong answer is a fault.  Needs the build loaded (`load ht4s8u32n2i1024`) and the shell's start-up conditions:
  nix shell nixpkgs#openocd --command python3 scale_t1_t2_v5.py t1 [--runs 100] [--pause 0] [--build ht4s8u32n2i1024] [--log t1.log] [--dry]
  nix shell nixpkgs#openocd --command python3 scale_t1_t2_v5.py t2 [--runs 10]  [--pause 3] [--build ht4s8u32n2i1024] [--log t2.log] [--dry]
It prints the JTAG clock it will use (read from the OpenOCD config, #1772).  One RESULT line at the end; exit 0 all good, 1 a wrong answer or a drift, 2 refused, 3 some runs gave no answer (and none wrong)."""
import sys, os, re, io, json, time, argparse
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)

MAKES = ['make mix_a mul arg mul arg mul arg mul arg mul arg mul arg then sum', 'make mix_b mul arg mul arg mul arg mul arg mul arg mul arg then max',
         'make mix_c mul arg xor 85 mul arg xor 85 mul arg xor 85 mul arg xor 85 mul arg xor 85 mul arg xor 85 then xor', 'make mix_d mul arg mul arg mul arg mul arg mul arg mul arg then min',
         'make mix_e mul arg add 3 mul arg add 3 mul arg add 3 mul arg add 3 mul arg add 3 mul arg add 3 then or', 'make mix_f mul arg shl 1 mul arg shl 1 mul arg shl 1 mul arg shl 1 mul arg shl 1 mul arg shl 1 then and',
         'make mix_g pair mul mul arg mul arg mul arg mul arg mul arg mul arg mul arg mul arg then sum']
KINDS = ['mix_a', 'mix_b', 'mix_c', 'mix_d', 'mix_e', 'mix_f', 'mix_g']
SETS = {'A': dict(seq='seq 3 24 1', arg=3, crc='seq 3 14 1'), 'B': dict(seq='seq 1000 24 7', arg=5, crc='seq 500 14 3')}


def job_lines(which):
    s = SETS[which]
    return ['clear'] + ['add %s %s arg=%d' % (k, s['seq'], s['arg']) for k in KINDS] + ['add crc32 ' + s['crc']]


def jtag_clock():
    """-> text for the JTAG clock of the OpenOCD config in use"""
    try:
        import jtagport
        cfg = os.environ.get('SCORE_OPENOCD_CFG') or jtagport.DEFAULT_CFG
        m = re.search(r'^\s*adapter speed\s+(\d+)', open(cfg).read(), re.M)
        return '%s kHz (from %s)' % (m.group(1), cfg) if m else 'not stated in %s' % cfg
    except Exception as e: return 'unknown (%s)' % e


class Rig:
    """one Shell, its output captured; run_set(which) -> dict(status 'ok'|'wrong'|'noanswer', correct, total, slowest, answers, text, seconds)"""
    def __init__(self, shell_module=None, build='ht4s8u32n2i1024', say=print, blocks=4):
        import importlib; self.S = shell_module or importlib.import_module('score_shell_v37'); self.say = say; self.build = build; self.blocks = blocks
        self.buf = io.StringIO(); self.sh = self.S.Shell(out=self.buf); self.scanners = []; self._watch_links()
    def _watch_links(self):
        """remember every OpenOCD link opened in this process (scblocks opens one for each `run` and never closes it; jtagport only closes them when the program ends)"""
        try: import jtagport as JP
        except Exception: return
        if getattr(JP.OpenOcdScanner, '_scale_watch', None) is not None: JP.OpenOcdScanner._scale_watch = self.scanners; return
        orig = JP.OpenOcdScanner.__init__
        def init(s, *a, **k):
            JP.OpenOcdScanner._scale_watch.append(s); orig(s, *a, **k)
        JP.OpenOcdScanner.__init__ = init; JP.OpenOcdScanner._scale_watch = self.scanners
    def release_link(self, wait=1.0):
        """close the OpenOCD links `run` left open, so the adapter is free for the loader; -> how many were open"""
        n = len(self.scanners)
        for sc in list(self.scanners):
            try: sc.close()
            except Exception: pass
        del self.scanners[:]
        if n and wait: time.sleep(wait)
        return n
    def do(self, line):
        self.buf.truncate(0); self.buf.seek(0); e0, r0 = self.sh.errors, len(self.sh.runlog); self.sh.execute(line)
        return self.buf.getvalue(), self.sh.errors - e0, self.sh.runlog[r0:]
    def prepare(self):
        for l in ['use ' + self.build, 'set blocks %d' % self.blocks, 'set lw 0', 'set fused-split on'] + MAKES:
            o, e, _ = self.do(l)
            if e: raise RuntimeError('setting up %r failed: %s' % (l, o.strip()[-200:]))
    def run_set(self, which):
        for l in job_lines(which):
            o, e, _ = self.do(l)
            if e: raise RuntimeError('setting up %r failed: %s' % (l, o.strip()[-200:]))
        t0 = time.time(); text, errs, runs = self.do('run'); dt = time.time() - t0
        r = dict(text=text, seconds=dt, correct=None, total=None, slowest=None, answers=None)
        m = re.search(r'(\d+) of (\d+) jobs correct', text); ck = [int(x) for x in re.findall(r'(\d+) clocks = ', text)]
        if not m: r['status'] = 'noanswer'; return r
        r.update(correct=int(m.group(1)), total=int(m.group(2)), slowest=max(ck) if ck else None); rl = dict(correct=r['correct'], total=r['total'])
        try: res = json.load(open(self.sh.set['out'])); r['answers'] = [(x['job'], tuple(x['result'])) for x in sorted(res, key=lambda x: x['job'])]
        except (OSError, ValueError, KeyError): r['status'] = 'noanswer'; return r
        r['status'] = 'ok' if rl['correct'] == rl['total'] else 'wrong'; return r
    def load(self, tries=2, wait=5.0, sleep=time.sleep):
        """-> (ok, seconds, text, tries used); the links of earlier runs are closed first, a failed load is tried once more after `wait` s"""
        self.release_link(); t0 = time.time(); used = 0
        while True:
            used += 1; text, errs, _ = self.do('load ' + self.build)
            ok = errs == 0 and 'first-read test healthy' in text and 'label written' in text and self.sh.card_build == self.build
            if ok or used >= tries: return ok, time.time() - t0, text, used
            sleep(wait)


CLOCK_TOL = 0.05          # percent: my choice (no earlier figure to go by): a spread or trend of the slowest block's clocks above this is reported as drift


def clock_stats(clocks):
    """clocks: [(run, set, slowest-block clocks)] -> per set: how many, lowest, highest, spread in percent of the mean, trend (last third against first third of the runs) in percent"""
    out = {}
    for w in sorted({w for _, w, _ in clocks}):
        v = [c for n, ww, c in clocks if ww == w]; mean = sum(v) / len(v); k = max(1, len(v) // 3)
        out[w] = dict(n=len(v), lo=min(v), hi=max(v), spread_pct=100.0 * (max(v) - min(v)) / mean, trend_pct=100.0 * (sum(v[-k:]) / k - sum(v[:k]) / k) / mean)
    return out


def execute(test, rig, runs, pause, log=None, say=print, sleep=time.sleep, clock_tol=CLOCK_TOL):
    """-> summary dict"""
    base, clocks, st = {}, [], dict(ok=0, wrong=0, noanswer=0, different=0, load_bad=0, load_retries=0, rows=[])
    def put(s):
        say(s)
        if log: open(log, 'a').write(s + '\n')
    rig.prepare(); t0 = time.time()
    for n in range(1, runs + 1):
        which = 'A' if test == 't2' else ('A' if n % 2 else 'B'); lt = ''
        if test == 't2':
            ok, ldt, ltext, used = rig.load(sleep=sleep); lt = 'load %.1f s %s%s;  ' % (ldt, 'clean' if ok else 'NOT CLEAN', ' (second try)' if used > 1 and ok else '')
            if used > 1: st['load_retries'] += 1
            if not ok: st['load_bad'] += 1; put('cycle %d of %d: %sNOT CLEAN: %s' % (n, runs, lt, ' | '.join(l for l in ltext.split('\n') if 'error' in l.lower() or 'not' in l.lower())[:240])); sleep(pause); continue
        r = rig.run_set(which); tag = ''
        if r['status'] == 'noanswer': st['noanswer'] += 1; tag = 'NO ANSWER: ' + ' | '.join(l for l in r['text'].split('\n') if 'error' in l.lower() or 'not' in l.lower())[:200]
        else:
            if r['status'] == 'wrong': st['wrong'] += 1; tag = 'WRONG: %s of %s correct' % (r['correct'], r['total'])
            else: st['ok'] += 1
            key = which
            if key not in base: base[key] = r['answers']
            elif r['answers'] != base[key]: st['different'] += 1; tag += '  ANSWERS DIFFER from the first run on set %s' % key
            if r['slowest'] is not None: clocks.append((n, which, r['slowest']))
        put('%s %d of %d: set %s  %s%s%s  %.1f s' % ('cycle' if test == 't2' else 'run', n, runs, which, lt, ('%s of %s correct, slowest block %s clocks' % (r['correct'], r['total'], r['slowest'])) if r['correct'] is not None else '', ('  ' + tag) if tag else '', r['seconds']))
        st['rows'].append((n, which, r['status'], r['slowest']))
        if pause and n < runs: sleep(pause)
    st['seconds'] = time.time() - t0; st['clocks'] = clocks
    st['clock_stats'] = clock_stats(clocks); st['clock_values'] = {w: sorted({c for n, ww, c in clocks if ww == w}) for w in st['clock_stats']}
    st['drift'] = any(s['spread_pct'] > clock_tol or abs(s['trend_pct']) > clock_tol for s in st['clock_stats'].values())
    return st


def main(argv):
    ap = argparse.ArgumentParser(description=__doc__.split('\n')[0]); ap.add_argument('test', choices=['t1', 't2']); ap.add_argument('--runs', type=int); ap.add_argument('--pause', type=float)
    ap.add_argument('--build', default='ht4s8u32n2i1024'); ap.add_argument('--shell', default='score_shell_v41', help='the shell module the rig drives (default score_shell_v41)'); ap.add_argument('--blocks', type=int, default=4); ap.add_argument('--log'); ap.add_argument('--dry', action='store_true'); ap.add_argument('--clock-tol', type=float, default=CLOCK_TOL); a = ap.parse_args(argv)
    runs = a.runs if a.runs is not None else (100 if a.test == 't1' else 10); pause = a.pause if a.pause is not None else (0.0 if a.test == 't1' else 3.0)
    if runs < 1 or runs > 1000 or pause < 0: print('RESULT: refused: runs must be 1 to 1000 and the pause 0 or more'); return 2
    print('JTAG clock: ' + jtag_clock())
    if a.dry:
        print('%s: %d %s of the eight-job set (8 unlike jobs, 4 blocks, lw 0), pause %g s, build %s; data %s' % (a.test.upper(), runs, 'cycles (load, then run)' if a.test == 't2' else 'runs without reloading',
              pause, a.build, 'set A every time' if a.test == 't2' else 'alternating A (seq 3 24 1, arg 3) and B (seq 1000 24 7, arg 5)'))
        for l in job_lines('A'): print('  ' + l)
        print('RESULT: dry run, nothing sent to the card'); return 0
    try:
        import importlib; rig = Rig(shell_module=importlib.import_module(a.shell), build=a.build, blocks=a.blocks)
    except Exception as e: print('RESULT: refused: the shell could not start: %s: %s' % (type(e).__name__, e)); return 2
    try: st = execute(a.test, rig, runs, pause, a.log, clock_tol=a.clock_tol)
    except RuntimeError as e: print('RESULT: stopped: ' + str(e)); return 2
    print('answers: %d runs ok, %d wrong, %d with no answer, %d with answers different from the first run on the same data; %d loads not clean, %d loads that needed a second try' % (st['ok'], st['wrong'], st['noanswer'], st['different'], st['load_bad'], st['load_retries']))
    for w, s in sorted(st['clock_stats'].items()): print('slowest-block clocks, data set %s: %d runs, %d to %d (spread %d clocks = %.4f %%, trend %+.4f %%)' % (w, s['n'], s['lo'], s['hi'], s['hi'] - s['lo'], s['spread_pct'], s['trend_pct']))
    print(('clocks: DRIFT (spread or trend above %g %%)' % a.clock_tol) if st['drift'] else 'clocks: steady within %g %% (a few clocks of jitter between identical runs is not drift)' % a.clock_tol)
    bad = st['wrong'] or st['different'] or st['drift']; part = st['noanswer'] or st['load_bad']
    print('RESULT: %s  (%d %s in %.0f s; JTAG clock %s)' % ('every answer correct, identical on repeat, clocks steady' if not bad and not part else ('FAULT FOUND' if bad else 'no wrong answer, but %d run(s) gave no answer or did not load cleanly' % part), runs, 'cycles' if a.test == 't2' else 'runs', st['seconds'], jtag_clock()))
    return 1 if bad else (3 if part else 0)


if __name__ == '__main__': sys.exit(main(sys.argv[1:]))
