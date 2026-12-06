#!/usr/bin/env python3
"""matrix_test_v3.py (ledger #1858): matrix_test_v2 (left as it was) that also reads a run the shell split into WAVES.  Why: with 15x15 tiles (#1857 run) the 64 jobs no longer fit one run, the shell ran them in waves, and v2 looked for the one-run text ("block N: ... clocks = ... ms" lines) that a wave run does not print, so it showed "slowest block ?" and called six good runs NOT ALL CORRECT.  v3 reads the wave lines ("wave 3: jobs 20-29 (10): 10 of 10 jobs correct, slowest block 1234567 clocks"): the card time is the sum of the slowest block of each wave (the waves run one after another), the jobs run are the sum of the wave sizes, and the check at the end of a wave run (MATCH / DIFFERENT lines of the shell's comparison) decides the verdict.  The first run of each block count prints the wave header and the last lines of the shell's text; --text FILE writes the whole text of every run.  A one-run result is read as in v2.  matrix_test_v2.py (ledger #1856): matrix_test_v1 (left as it was) with the last column replaced: v1 printed "vs Python" as card time against Python time, which came out 0.0 x (Python does a tile in 0.1 ms, the card in 10 ms) and said nothing useful; v2 prints the card's milliseconds a tile (one block) and the share of the wall time that is the card.  Python's time is still printed once at the top.  Otherwise as v1: a real matrix test on the card, with timing.
The job is `matmul` (programs/matmul.s): C = A x B for one n-by-n TILE of 32-bit words (no multiply on the core, so each product is shift and add; the cost per product grows with the
bit length of B's words, which is why --bits matters).  T random tiles are added as ordinary jobs (arg = n), the shell plans them over the blocks, runs them, reads the C tiles back
and checks every word against the Python answer.  The same jobs are run with each block count asked for (--blocks 1,2,4) and each is repeated --rounds times, so you see how the card
time scales and how much of the wall time is not the card.
What is printed for each run:  wall seconds (the whole `run`: reset, load, run, read back), jobs correct, card time of each block (from its clocks at 50 MHz, as the shell reports them), the
slowest block (the card's part of the wall time), the spread between blocks, tiles per second and multiply-adds per second (MACs: n*n*n a tile) on the wall time and on the card time alone,
and the share of the wall time that is the card, and the card's milliseconds a tile for one block (slowest block time x blocks / tiles).  Round 1 of the FIRST run also carries the one-off card check
(about 2 s, once per session); the report says so.
  nix shell nixpkgs#openocd --command python3 matrix_test_v3.py --build ht4s8u32n2i1024d8192j128
Options: --build NAME (needed), --n N tile size (default 8), --tiles T (default 64), --bits B (words of A and B are below 2^B, default 8), --blocks LIST (default 1,2,4), --rounds R (default 2),
--text FILE (write the shell's whole text of every run to FILE), --seed S, --shell MODULE (default score_shell_v47).  Exit code 0 = every run correct, 1 = a run was not all correct, 2 = could not run.  Nothing is written to the card's files."""
import sys, os, re, time, random, importlib
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import ram_kept_v3 as R

CLK_HZ = 50_000_000
BLOCK_LINE = re.compile(r'block (\d+): (\d+) jobs, (\d+) steps, (\d+) clocks = ([0-9.]+) ms')

def make_tiles(t, n, bits, seed):
    rnd = random.Random(seed); hi = (1 << bits) - 1
    return [[rnd.randint(0, hi) for _ in range(2 * n * n)] for _ in range(t)]

ANSI = re.compile(r'\x1b\[[0-9;]*m')
WAVE_LINE = re.compile(r'wave (\d+)(?: \(stage \d+\))?: jobs ([0-9,\-]+) \((\d+)\): (\d+) of (\d+) jobs correct(?:, slowest block (\d+) clocks)?')
def parse_run(text):
    text = ANSI.sub('', text)
    m = re.search(r'(\d+) of (\d+) jobs correct \(all waves', text) or re.search(r'(\d+) of (\d+) jobs correct', text)      # a wave run prints one line a wave first, then the total with "(all waves"
    blocks = [dict(blk=int(a), jobs=int(b), steps=int(c), clocks=int(d), ms=float(e)) for a, b, c, d, e in BLOCK_LINE.findall(text)]
    waves = [dict(n=int(a), size=int(c), correct=int(d), of=int(e), clocks=int(f) if f else None) for a, _, c, d, e, f in WAVE_LINE.findall(text)]
    return dict(correct=int(m.group(1)) if m else None, total=int(m.group(2)) if m else None, blocks=blocks, waves=waves,
                match=len(re.findall(r'MATCH', text)), different=len(re.findall(r'DIFFERENT', text)), header=next((l.strip() for l in text.split('\n') if l.strip().startswith('waves:')), ''), text=text)

def make_rig(a, out):
    import scale_t1_t2_v5 as T
    return T.Rig(shell_module=importlib.import_module(a.shell), build=a.build, blocks=max(a.blocks_list), say=lambda *x: None)

def main(argv=None, rig_factory=None, out=print, clock=time.time):
    import argparse
    ap = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    ap.add_argument('--build', required=True); ap.add_argument('--n', type=int, default=8); ap.add_argument('--tiles', type=int, default=64); ap.add_argument('--bits', type=int, default=8)
    ap.add_argument('--blocks', default='1,2,4'); ap.add_argument('--rounds', type=int, default=2); ap.add_argument('--seed', type=int, default=20261208)
    ap.add_argument('--shell', default='score_shell_v47'); ap.add_argument('--text', default=None)
    a = ap.parse_args(argv); P = R.parse_build(a.build); n, T = a.n, a.tiles
    try: a.blocks_list = [int(x) for x in a.blocks.split(',') if x]
    except ValueError: out('--blocks wants numbers like 1,2,4'); return 2
    if not a.blocks_list or any(k < 1 or k > P['blocks'] for k in a.blocks_list): out('--blocks %s: this build has %d blocks' % (a.blocks, P['blocks'])); return 2
    if n < 1 or T < 1 or not 1 <= a.bits <= 32: out('need n >= 1, tiles >= 1, 1 <= bits <= 32'); return 2
    if 2 * n * n + n * n + 8 > P['dsh']: out('a tile of n=%d needs %d shared words; the build has %d' % (n, 3 * n * n + 8, P['dsh'])); return 2
    kind = 'matmul%d' % n; macs = n ** 3
    out('matrix test, build %s: %d tiles of %dx%d (%d multiply-adds a tile, %d in all), words below 2^%d, blocks %s, %d rounds each' % (a.build, T, n, n, macs, T * macs, a.bits, a.blocks, a.rounds))
    rig = (rig_factory or make_rig)(a, out)
    def do(line, what=None):
        o, e, _ = rig.do(line)
        if e: raise RuntimeError('%s failed: %s' % (what or line[:40], o.strip()[-300:]))
        return o
    tiles = make_tiles(T, n, a.bits, a.seed)
    try:
        for l in ('use ' + a.build, 'set blocks %d' % max(a.blocks_list), 'set lw 0', 'clear'): do(l)
        do('register %s %s expect=programs.examples_v9:matmul_ref out=%d' % (kind, os.path.join(HERE, 'programs', 'matmul.s'), n * n))
        t0 = clock()
        for t in tiles: do('add %s %s arg=%d' % (kind, ' '.join(map(str, t)), n), 'add')
        t_add = clock() - t0
        sys.path.insert(0, HERE); import programs.examples_v9 as E
        t0 = clock(); [E.matmul_ref(t, n, n * n) for t in tiles]; t_py = clock() - t0
        out('adding %d jobs took %.2f s on the host; plain Python does the %d tiles in %.3f s (%.1f ms a tile)' % (T, t_add, T, t_py, 1000.0 * t_py / T))
        rows = []; first = True; alltext = []
        for k in a.blocks_list:
            do('set blocks %d' % k)
            for rnd in range(1, a.rounds + 1):
                t0 = clock(); o = do('run', 'run'); wall = clock() - t0; r = parse_run(o); r.update(k=k, rnd=rnd, wall=wall, first=first); first = False
                alltext.append('==== blocks %d round %d ====\n%s' % (k, rnd, r['text']))
                if r['waves']:
                    r['nwaves'] = len(r['waves']); r['jobs_run'] = sum(w['size'] for w in r['waves']); clk = sum(w['clocks'] or 0 for w in r['waves'])
                    r['slow_ms'] = 1000.0 * clk / CLK_HZ if clk else None; r['spread'] = None
                    r['ok'] = all(w['correct'] == w['of'] == w['size'] for w in r['waves']) and r['jobs_run'] == T and r['different'] == 0
                else:
                    r['nwaves'] = 1; r['jobs_run'] = r['total']; bl = r['blocks']; r['slow_ms'] = max([b_['ms'] for b_ in bl], default=None)
                    ms_ = [b_['ms'] for b_ in bl]; r['spread'] = ((max(ms_) - min(ms_)) / max(ms_) * 100 if max(ms_) else 0.0) if ms_ else None
                    r['ok'] = r['correct'] == r['total'] == T and r['different'] == 0
                rows.append(r)
                out('blocks %d round %d: %s, %d wave%s, %s jobs run of %d, wall %.2f s, card time %s ms' % (k, rnd, 'all correct' if r['ok'] else 'NOT ALL CORRECT', r['nwaves'], '' if r['nwaves'] == 1 else 's', r['jobs_run'], T, wall, ('%.2f' % r['slow_ms']) if r['slow_ms'] is not None else '?'))
                if rnd == 1 and r['waves']:
                    out('    shell says: %s' % (r['header'] or '(no wave header)'))
                    out('    waves: ' + ', '.join('%d jobs%s' % (w['size'], '' if w['correct'] == w['of'] == w['size'] else ' (%d of %d correct)' % (w['correct'], w['of'])) for w in r['waves']) + '; MATCH lines %d, DIFFERENT lines %d' % (r['match'], r['different']))
                    out('    shell total line: %s of %s jobs correct' % (r['correct'], r['total']))
        if a.text:
            open(a.text, 'w').write('\n'.join(alltext)); out('the shell\'s whole text of every run is in %s' % a.text)
    except RuntimeError as e:
        out('could not run: %s' % e); return 2
    finally:
        try: rig.release_link(wait=0)
        except Exception: pass
    out('-' * 118)
    out('blocks round waves |   wall s | card ms (sum of slowest) | spread | tiles/s wall | tiles/s card | MAC/s wall | MAC/s card | wall - card s | card share | ms a tile (card, 1 block)')
    bad = 0
    for r in rows:
        bad += (not r['ok'])
        if r['slow_ms'] is None: out('%6d %5d %5d | %8.2f |  no card time in the run text%s' % (r['k'], r['rnd'], r['nwaves'], r['wall'], '' if r['ok'] else '  <-- NOT ALL CORRECT')); continue
        cs = r['slow_ms'] / 1000.0
        out('%6d %5d %5d | %8.2f | %24.2f | %7s | %12.1f | %12.1f | %10.2fM | %9.2fM | %13.2f | %8.1f%% | %9.2f%s%s' % (r['k'], r['rnd'], r['nwaves'], r['wall'], r['slow_ms'], ('%5.1f%%' % r['spread']) if r['spread'] is not None else 'n/a', T / r['wall'], T / cs,
              T * macs / r['wall'] / 1e6, T * macs / cs / 1e6, r['wall'] - cs, 100.0 * cs / r['wall'], r['slow_ms'] * r['k'] / T, '  (round 1 of the session: includes the one-off card check)' if r['first'] else '', '' if r['ok'] else '  <-- NOT ALL CORRECT'))
    base = next((r for r in rows if r['k'] == 1 and r['slow_ms'] and r['rnd'] == 1), None)
    if base:
        for r in rows:
            if r['k'] > 1 and r['rnd'] == 1 and r['slow_ms']: out('card time with %d blocks against 1 block: %.2f x faster (ideal %d x)' % (r['k'], base['slow_ms'] / r['slow_ms'], r['k']))
    out('RESULT: ' + ('PASS: every run gave every C tile correct' if not bad else 'FAIL: %d run(s) not all correct' % bad))
    return 1 if bad else 0

if __name__ == '__main__': sys.exit(main(sys.argv[1:]))
