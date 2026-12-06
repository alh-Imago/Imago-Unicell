#!/usr/bin/env python3
"""matrix_big_v2.py (ledger #1863): matrix_big_v1 (left as it was) that also times the PHASES of every run, with the probe of crc_files_v10 (wraps the JTAG scan, the OpenOCD call, the sleeps and the load / start / verify steps of scblocks_v9): add+checks (the shell's own work before the load), load (setup, code and data into the card), wait (the card runs the jobs), readback; for each phase the seconds, the scans, bytes out and in a scan, milliseconds a scan, seconds in OpenOCD, in host scan code, in sleeps and the rest.  Why: in #1862 about 3 s of the wall time was neither the card time nor in proportion to the data (the #1860 guess, a JTAG move of the tile data at 24 KB/s, did not fit), and nothing had timed the phases of a matrix run.  After the table it prints the bytes a second the link reached in the load and the readback.  If a run is split into waves the phases are those of the last wave only (the marks repeat), and it says so.  Without the probe (it cannot be imported) the test runs as v1.  matrix_big_v1.py (ledger #1861): a BIG matrix product on the card, cut into tiles, with the answer checked as a whole.
C = A x B for two N x N matrices, N = g * n, cut into g x g tiles of n x n.  C tile (I,J) = sum over K of A tile (I,K) x B tile (K,J).  The card does every tile product as an ordinary
`matmul` job (programs/matmul.s, the job of matrix_test_v3: 8 slices a block run jobs side by side); the HOST adds the g products of each C tile (words wrap at 2^32, as on the card) and puts
the C tiles together.  The whole C is then compared with the product worked out in plain Python for the whole matrices, so this checks the tiling as well as the tiles.
Link cost it shows: each A tile and each B tile is sent g times (once for every product it is in) and every product tile is read back, g^3 jobs in all.  The printout says how many words go
over the JTAG link and how many would if each tile were sent once and the card added the products itself (2 N^2 in, N^2 out) -- that is what a design which keeps tiles in the far RAM and
adds on the card could save; this test does NOT do that, it measures the plain version first.  Per run: wall time, waves, card time (sum over waves of the slowest block, 50 MHz assumed, not measured),
card share, the host's own time to add the tiles, and whether the whole C equals the Python answer.
  nix shell nixpkgs#openocd --command python3 matrix_big_v2.py --build ht4s8u32n2i1024d8192j128
Options: --build NAME (needed), --n TILE (default 14; out = n*n must be 244 words or less, so n <= 15: #1857), --g GRID (default 4, so N = 56 and 64 jobs), --bits B (words of A and B below 2^B, default 8),
--blocks LIST (default 1,2,4), --rounds R (default 1), --seed S, --shell MODULE (default score_shell_v47), --text FILE (the shell's whole text of every run).
Exit code 0 = every run gave the right C, 1 = a run gave a wrong C or missing results, 2 = could not run."""
import sys, os, re, time, random, json
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import ram_kept_v3 as R
import matrix_test_v3 as M

M32 = 0xFFFFFFFF

def make_matrices(N, bits, seed):
    rnd = random.Random(seed); hi = (1 << bits) - 1
    return [[rnd.randint(0, hi) for _ in range(N)] for _ in range(N)], [[rnd.randint(0, hi) for _ in range(N)] for _ in range(N)]

def full_product(A, B):
    N = len(A); return [[sum(A[i][k] * B[k][j] for k in range(N)) & M32 for j in range(N)] for i in range(N)]

def tile(Mx, I, J, n):
    return [Mx[I * n + i][J * n + j] for i in range(n) for j in range(n)]

def jobs_for(A, B, n, g):
    """-> [(I, J, K, words)] in the order they are added: the words are A tile (I,K) then B tile (K,J), each row by row"""
    return [(I, J, K, tile(A, I, K, n) + tile(B, K, J, n)) for I in range(g) for J in range(g) for K in range(g)]

def assemble(jobs, results, n, g):
    """-> (C as a list of rows, missing): sum the products of each C tile on the host and place the tiles"""
    acc = {}; missing = 0
    for idx, (I, J, K, _) in enumerate(jobs):
        r = results.get(idx)
        if r is None or len(r) != n * n: missing += 1; continue
        t = acc.setdefault((I, J), [0] * (n * n)); acc[(I, J)] = [(x + y) & M32 for x, y in zip(t, r)]
    N = n * g; C = [[0] * N for _ in range(N)]
    for (I, J), t in acc.items():
        for i in range(n):
            for j in range(n): C[I * n + i][J * n + j] = t[i * n + j]
    return C, missing

def read_results(rig):
    path = rig.sh.set['out']
    if not os.path.isabs(path): path = os.path.join(os.getcwd(), path) if os.path.exists(os.path.join(os.getcwd(), path)) else os.path.join(HERE, path)
    return {r['job']: r['result'] for r in json.load(open(path))}

PHASE_NAMES = ('add+checks', 'load', 'wait', 'readback')
def default_probe(out):
    try:
        import crc_files_v10 as CF; return CF.Probe10().install()
    except Exception as e:
        out('no phase timing (%s)' % e); return None

def phase_table(ph, title, out):
    out(title)
    out('  %-11s %7s %7s %9s %9s %8s | %8s %9s %8s %8s' % ('phase', 'seconds', 'scans', 'B out/scan', 'B in/scan', 'ms/scan', 'OpenOCD', 'host scan', 'sleeps', 'other'))
    for n, d in ph:
        if d is None: out('  %-11s (its marker did not fire)' % n); continue
        sc = d['scans']; out('  %-11s %7.2f %7d %9.1f %9.1f %8.3f | %8.2f %9.2f %8.2f %8.2f' % (n, d['s'], sc, d['out'] / sc if sc else 0, d['inn'] / sc if sc else 0, 1000 * d['exch'] / sc if sc else 0, d['cmd'], d['exch'] - d['cmd'], d['sleep'], d['s'] - d['exch'] - d['sleep']))

def main(argv=None, rig_factory=None, out=print, clock=time.time, probe_factory=None):
    import argparse
    ap = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    ap.add_argument('--build', required=True); ap.add_argument('--n', type=int, default=14); ap.add_argument('--g', type=int, default=4); ap.add_argument('--bits', type=int, default=8)
    ap.add_argument('--blocks', default='1,2,4'); ap.add_argument('--rounds', type=int, default=1); ap.add_argument('--seed', type=int, default=20261209)
    ap.add_argument('--shell', default='score_shell_v47'); ap.add_argument('--text', default=None)
    a = ap.parse_args(argv); P = R.parse_build(a.build); n, g = a.n, a.g; N = n * g
    try: a.blocks_list = [int(x) for x in a.blocks.split(',') if x]
    except ValueError: out('--blocks wants numbers like 1,2,4'); return 2
    if not a.blocks_list or any(k < 1 or k > P['blocks'] for k in a.blocks_list): out('--blocks %s: this build has %d blocks' % (a.blocks, P['blocks'])); return 2
    if n < 1 or g < 1 or not 1 <= a.bits <= 32: out('need n >= 1, g >= 1, 1 <= bits <= 32'); return 2
    if n * n > 244: out('a tile of n=%d returns %d words; the shell can register a program of 244 words out or less (#1857), so n is at most 15' % (n, n * n)); return 2
    if 3 * n * n + 8 > P['dsh']: out('a tile of n=%d needs %d shared words; the build has %d' % (n, 3 * n * n + 8, P['dsh'])); return 2
    kind = 'matmul%d' % n; njobs = g ** 3
    out('big matrix test, build %s: C = A x B, %d x %d words (words below 2^%d), cut into %d x %d tiles of %d x %d = %d tile products (jobs), blocks %s, %d round%s each' % (a.build, N, N, a.bits, g, g, n, n, njobs, a.blocks, a.rounds, '' if a.rounds == 1 else 's'))
    A, B = make_matrices(N, a.bits, a.seed); t0 = clock(); Cref = full_product(A, B); t_py = clock() - t0
    jobs = jobs_for(A, B, n, g); sent = njobs * 2 * n * n; back = njobs * n * n
    out('plain Python does the whole product in %.3f s on the host.  Words over the link: %d in (%d KB), %d out (%d KB); if each tile were sent once and the card added the products: %d in, %d out (%.1f x fewer each way)' %
        (t_py, sent, sent * 4 // 1024, back, back * 4 // 1024, 2 * N * N, N * N, njobs * 2 * n * n / (2.0 * N * N)))
    rig = (rig_factory or M.make_rig)(a, out); probe = (probe_factory or default_probe)(out); phases = []
    def do(line, what=None):
        o, e, _ = rig.do(line)
        if e: raise RuntimeError('%s failed: %s' % (what or line[:40], o.strip()[-300:]))
        return o
    rows = []; alltext = []; first = True
    try:
        for l in ('use ' + a.build, 'set blocks %d' % max(a.blocks_list), 'set lw 0', 'clear'): do(l)
        do('register %s %s expect=programs.examples_v9:matmul_ref out=%d' % (kind, os.path.join(HERE, 'programs', 'matmul.s'), n * n))
        t0 = clock()
        for (_, _, _, w) in jobs: do('add %s %s arg=%d' % (kind, ' '.join(map(str, w)), n), 'add')
        out('adding %d jobs took %.2f s on the host' % (njobs, clock() - t0))
        for k in a.blocks_list:
            do('set blocks %d' % k)
            for rnd in range(1, a.rounds + 1):
                i0 = len(probe.marks) if probe else 0
                if probe: probe.mark('round_start')
                t0 = clock(); o = do('run', 'run'); wall = clock() - t0; r = M.parse_run(o)
                if probe: probe.mark('round_end'); phases.append((k, rnd, len(r['waves']) if r['waves'] else 1, probe.phases(i0)))
                alltext.append('==== blocks %d round %d ====\n%s' % (k, rnd, r['text']))
                if r['waves']:
                    nw = len(r['waves']); jr = sum(w['size'] for w in r['waves']); clk = sum(w['clocks'] or 0 for w in r['waves']); shell_ok = all(w['correct'] == w['of'] == w['size'] for w in r['waves']) and jr == njobs and r['different'] == 0
                else:
                    nw = 1; jr = r['total']; bl = r['blocks']; clk = None; shell_ok = r['correct'] == r['total'] == njobs and r['different'] == 0
                    if bl: clk = max(b['clocks'] for b in bl)
                t1 = clock(); res = read_results(rig); C, missing = assemble(jobs, res, n, g); t_add = clock() - t1
                wrong = sum(1 for i in range(N) for j in range(N) if C[i][j] != Cref[i][j])
                rows.append(dict(k=k, rnd=rnd, wall=wall, nw=nw, jr=jr, ms=(1000.0 * clk / M.CLK_HZ) if clk else None, t_add=t_add, missing=missing, wrong=wrong, shell_ok=shell_ok, first=first)); first = False
                out('blocks %d round %d: %d wave%s, %d jobs run of %d, wall %.2f s, shell comparison %s, whole C: %s' % (k, rnd, nw, '' if nw == 1 else 's', jr, njobs, wall, 'all MATCH' if shell_ok else 'NOT all correct',
                    'EQUAL to the Python product (%d words)' % (N * N) if not wrong and not missing else '%d words differ, %d tile products missing' % (wrong, missing)))
        if a.text: open(a.text, 'w').write('\n'.join(alltext)); out('the shell\'s whole text of every run is in %s' % a.text)
    except RuntimeError as e:
        out('could not run: %s' % e); return 2
    except (OSError, ValueError, KeyError) as e:
        out('could not read the results the run wrote: %s' % e); return 2
    finally:
        try: rig.release_link(wait=0)
        except Exception: pass
        if probe is not None and hasattr(probe, 'uninstall'): probe.uninstall()
    out('-' * 112)
    out('blocks round waves |   wall s | card ms | card share | wall - card s | host adds tiles s | MAC/s wall | MAC/s card | whole C')
    macs = njobs * n ** 3; bad = 0
    for r in rows:
        ok = not r['wrong'] and not r['missing'] and r['shell_ok']; bad += (not ok); cs = (r['ms'] or 0) / 1000.0
        out('%6d %5d %5d | %8.2f | %7s | %9s | %13s | %17.3f | %9.3fM | %9s | %s%s%s' % (r['k'], r['rnd'], r['nw'], r['wall'], ('%.1f' % r['ms']) if r['ms'] else '?', ('%.1f%%' % (100 * cs / r['wall'])) if cs else '?', ('%.2f' % (r['wall'] - cs)) if cs else '?', r['t_add'],
            macs / r['wall'] / 1e6, ('%.3fM' % (macs / cs / 1e6)) if cs else '?', 'EQUAL' if ok else 'WRONG', '  (round 1 of the session: includes the one-off card check)' if r['first'] else '', ''))
    base = next((r for r in rows if r['k'] == 1 and r['ms'] and r['rnd'] == 1), None)
    if base:
        for r in rows:
            if r['k'] > 1 and r['rnd'] == 1 and r['ms']: out('card time with %d blocks against 1 block: %.2f x faster (ideal %d x)' % (r['k'], base['ms'] / r['ms'], r['k']))
    for k, rnd, nw, ph in phases:
        phase_table(ph, 'PHASES, blocks %d round %d%s' % (k, rnd, '' if nw == 1 else ' (%d waves: the phases are those of the last wave only)' % nw), out)
        d = dict(ph); ld, rb = d.get('load'), d.get('readback')
        if ld and ld['s'] > 0 and rb and rb['s'] > 0: out('  link rate: load %.1f KB/s (%d B out in %.2f s, sleeps %.2f s), readback %.1f KB/s (%d B in in %.2f s, sleeps %.2f s)' % (ld['out'] / ld['s'] / 1024, ld['out'], ld['s'], ld['sleep'], rb['inn'] / rb['s'] / 1024, rb['inn'], rb['s'], rb['sleep']))
    out('RESULT: ' + ('PASS: the whole %d x %d product from %d tile products equals the Python answer in every run' % (N, N, njobs) if not bad else 'FAIL: %d run(s) did not give the right C' % bad))
    return 1 if bad else 0

if __name__ == '__main__': sys.exit(main(sys.argv[1:]))
