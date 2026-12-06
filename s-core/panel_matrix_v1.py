#!/usr/bin/env python3
"""panel_matrix_v1.py (ledger #1867): C = A x B for two N x N matrices with the ADDING AND THE ASSEMBLY DONE ON THE CARD, so the link carries data only once.
Earlier design (matrix_big_v2, #1862 to #1864): every tile product was a job whose window image (both tiles) was written from the host, g^3 jobs, the host added the g products of each C tile and put the C tiles together.
This design: A is written to far RAM ONCE (as it is, row by row), B ONCE (cut into column panels, panel by panel), and the host sends one 8-word job header.  C tile (I,J) is ONE job (programs/matmul_rect.s, #1866) whose window is
 [header (8)] [row panel I of A: n rows of N words] [column panel J of B: N rows of n words] [C tile: n x n]
loaded by three copies on the card (LOAD_DATA from far RAM), so the product of the two panels IS the sum over K of the tile products.  The job's answer is then saved by the card: with assemble='card' row by row straight into the finished
C in far RAM (n copies a job), with assemble='tile' as one tile (the host puts the tiles in place).  The host reads back N x N words and 2 status words a job.  Scripts are blockflow_v1 nodes (one node a batch of jobs, the next
batch of a block waits for the one before); jobs are the ordinary class/clone batches of jobcomp (same windows, same dispatcher steps).  Every status word is set to a sentinel before the run and saved AFTER the job's answer, so
an answer that never arrived (far RAM is kept between runs) cannot look valid.
  nix shell nixpkgs#openocd --command python3 panel_matrix_v1.py --build ht4s8u32n2i1024d8192j128
Options: --build NAME (needed), --N SIZE (default 56), --n TILE (default 7; N must be a multiple of n; a job window is 8 + 2*n*N + n*n words and must fit the shared RAM), --blocks LIST (default 1,2,4), --bits B (words of A and B below 2^B,
default 8), --assemble card|tile (default card), --rounds R, --seed S, --text FILE.   Exit code 0 = every run right, 1 = a wrong C or a job that did not report, 2 = could not run."""
import sys, os, time, random
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); sys.path.insert(0, os.path.join(HERE, 'fpga'))
import jobio as J, jobcomp as JC, progs, batch as B
import host_sc as hs
import blockflow_v1 as F, scblocks_v9 as S
import programs.examples_v10 as E

M32 = 0xFFFFFFFF
KIND = 'matmul_rect'
SENTINEL = 0xDEAD0000
class PanelError(Exception): pass

def register(imem=1024, dsh=8192):
    if not progs.known(KIND) or True:
        progs.register(KIND, os.path.join(HERE, 'programs', 'matmul_rect.s'), expect='programs.examples_v10:matmul_rect_ref', out=64, base_dir=HERE, imem=imem, dsh=dsh, replace=True)

def make_matrices(N, bits, seed):
    rnd = random.Random(seed); hi = (1 << bits) - 1
    return [[rnd.randint(0, hi) for _ in range(N)] for _ in range(N)], [[rnd.randint(0, hi) for _ in range(N)] for _ in range(N)]
def full_product(A, Bm):
    N = len(A); return [[sum(A[i][k] * Bm[k][j] for k in range(N)) & M32 for j in range(N)] for i in range(N)]

class Plan: pass

def plan(N, n, nb, imem=1024, dsh=8192, assemble='card', far_words=1 << 16, script_base=0x0100, data_base=0x4000):
    """-> Plan: the flow (nodes, scripts), the far-RAM layout, the image the host must write before the run (A, B panels, header, code images; the scripts are written by the flow)"""
    if assemble not in ('card', 'tile'): raise PanelError("assemble must be 'card' or 'tile'")
    if n < 1 or N < 1 or N % n: raise PanelError('N (%d) must be a multiple of the tile size n (%d)' % (N, n))
    if N > 255 or n > 255: raise PanelError('the program packs its sizes in 8 bits each: N and n must be 255 or less')
    g = N // n; ww = J.HDR + 2 * n * N + n * n
    if ww > dsh: raise PanelError('a job window of %d words does not fit the shared RAM (%d words): use a smaller n' % (ww, dsh))
    register(imem, dsh); arg = E.pack(n, N, n)
    p = Plan(); p.N, p.n, p.g, p.nb, p.assemble, p.window_words, p.arg = N, n, g, nb, assemble, ww, arg
    p.FH = data_base; p.FA = p.FH + J.HDR; p.FB = p.FA + N * N; p.FC = p.FB + N * N; p.FS = p.FC + N * N; p.FCODE = p.FS + 2 * g * g
    p.jobs = [(I, K) for I in range(g) for K in range(g)]                                   # job t = I*g + K  makes C tile (I,K)
    blocks = [[t for t in range(len(p.jobs)) if t % nb == k] for k in range(nb)]
    p.flow = F.Flow(script_base=script_base, data_base=data_base, far_words=far_words); p.nodes = []; p.links = {}; p.codeat = {}; p.image = {}; p.hdr = None
    nextcode = p.FCODE; p.batches = []
    for k, ts in enumerate(blocks):
        if not ts: continue
        tasks = [JC.Task(KIND, [0] * (2 * n * N), out_len=n * n, arg=arg) for _ in ts]
        prev = None
        for bi, b in enumerate(JC.pack(tasks, imem, dsh, 16)):
            mine = [ts[i] for i in b]; first = {}; jobs = []
            for cid, t in enumerate(mine):
                jobs.append(JC.PJob(cid, KIND, [0] * (2 * n * N), n * n, arg=arg, clone_of=first.get(KIND), pad=ww, lw=0)); first.setdefault(KIND, cid)
            lk = J.build_link(jobs, shared_words=dsh, code_words=imem); key = tuple(lk.words)
            if key not in p.codeat:
                p.codeat[key] = nextcode; p.links[key] = lk
                for i, w in enumerate(lk.words): p.image[nextcode + i] = w & M32
                nextcode += len(lk.words)
            for j in jobs:
                h = J.prepare(lk, j); base = J.window_base(lk, j); hd = [h[base + i] for i in range(J.HDR)]
                if p.hdr is None: p.hdr = hd
                elif p.hdr != hd: raise PanelError('the job headers differ between jobs; one shared header image cannot serve them')
            node = p.flow.node('b%d_%d' % (k, bi), k); node.steps(_script_fn(p, lk, jobs, mine, p.codeat[key]))
            if prev is not None: p.flow.after(prev, node)
            prev = node; p.nodes.append(node); p.batches.append((k, bi, mine))
    if nextcode > far_words: raise PanelError('far RAM is full: the plan needs %d words, the far RAM has %d' % (nextcode, far_words))
    for i, w in enumerate(p.hdr): p.image[p.FH + i] = w & M32
    p.far_end = nextcode; p.flow.place()
    return p

def _script_fn(p, lk, jobs, ts, code_far):
    N, n, g = p.N, p.n, p.g
    def fn(sc):
        if lk.lib[1]: sc.library(*lk.lib)
        for cid, c in sorted(lk.classes.items()):
            sc.region(cid, c['cbase'], c['clen'], c['dlen'])
            if c['win'] and c['win'][1]: sc.window(cid, *c['win'])
        sc.load_code(0, code_far, len(lk.words))
        for j, t in zip(jobs, ts):
            I, K = divmod(t, g); base = J.window_base(lk, j)
            sc.load_data(base, p.FH, J.HDR); sc.load_data(base + J.HDR, p.FA + I * n * N, n * N); sc.load_data(base + J.HDR + n * N, p.FB + K * N * n, N * n)
        for tid, j in enumerate(jobs): sc.submit(tid, lk.classes[j.cid]['entry'], j.cid, 0)
        sc.wait(0xFFFF)
        for j, t in zip(jobs, ts):
            I, K = divmod(t, g); base = J.window_base(lk, j); o = base + j.out_off
            if p.assemble == 'card':
                for r in range(n): sc.save(o + r * n, p.FC + (I * n + r) * N + K * n, n)
            else: sc.save(o, p.FC + t * n * n, n * n)
            sc.save(base + J.F_STATUS, p.FS + 2 * t, 2)             # last: a fresh status means the answer above was saved too
    return fn

def host_image(p, A, Bm):
    """{far address: word}: A as it is, B panel by panel (the column panel K is N rows of n words), the header and the code images"""
    N, n, g = p.N, p.n, p.g; im = dict(p.image)
    for i in range(N):
        for k in range(N): im[p.FA + i * N + k] = A[i][k] & M32
    for K in range(g):
        for k in range(N):
            for j in range(n): im[p.FB + K * N * n + k * n + j] = Bm[k][K * n + j] & M32
    return im

def write_image(card, im, every=2000):
    """write the image through block 0 in runs of consecutive addresses; -> number of words"""
    addrs = sorted(im); i = 0; total = 0
    while i < len(addrs):
        j = i
        while j + 1 < len(addrs) and addrs[j + 1] == addrs[j] + 1: j += 1
        card.far_write([im[a] for a in addrs[i:j + 1]], base=addrs[i], every=every); total += j - i + 1; i = j + 1
    return total

def read_result(p, card):
    """-> (C as a list of N rows, statuses [(status, n_out)] a job, words read)"""
    N, n, g = p.N, p.n, p.g
    st = card.far_read(2 * g * g, base=p.FS); flat = card.far_read(N * N, base=p.FC)
    if p.assemble == 'card': C = [flat[i * N:(i + 1) * N] for i in range(N)]
    else:
        C = [[0] * N for _ in range(N)]
        for t in range(g * g):
            I, K = divmod(t, g)
            for r in range(n):
                for c in range(n): C[I * n + r][K * n + c] = flat[t * n * n + r * n + c]
    return C, [(st[2 * t], st[2 * t + 1]) for t in range(g * g)], 2 * g * g + N * N

def run_once(p, card, version, A, Bm, say=print, sleep=time.sleep, clock=time.time, limit=600.0, wait_reset=None, wait_setup=None):
    """one whole run on the card (or a stand-in): load, run, read back.  -> dict"""
    r = dict(ok=False); t0 = clock()
    wr = S.wait_reset() if wait_reset is None else wait_reset; ws = S.wait_setup() if wait_setup is None else wait_setup
    for k in sorted({n_.blk for n_ in p.flow.nodes}): card.reset(k, wait=wr); card.select(k); card.put(hs.cmd_G())
    p.flow.write(card); card.select(0)
    im = host_image(p, A, Bm); words = write_image(card, im)
    words += write_image(card, {p.FS + i: SENTINEL for i in range(2 * p.g * p.g)})
    sleep(ws); t1 = clock(); r['load'] = t1 - t0; r['words_out'] = words + sum(len(n_.script().words()) for n_ in p.flow.nodes)
    res = p.flow.run(card, version, limit=limit, sleep=sleep, clock=clock); t2 = clock(); r['run'] = t2 - t1; r['flow'] = res
    if not res['ok']: r['error'] = res['error']; return r
    C, st, nin = read_result(p, card); r['readback'] = clock() - t2; r['words_in'] = nin
    perblk = {}
    for nm, v_ in res['nodes'].items():
        if 'clocks' in v_: perblk[v_['blk']] = perblk.get(v_['blk'], 0) + v_['clocks']
    r['clocks'] = perblk; r['C'] = C; r['status'] = st
    return r

def check_result(p, r, want):
    """-> list of problems (empty = right)"""
    bad = []
    if 'C' not in r: return ['the flow did not finish: %s' % r.get('error')]
    nb_ = [t for t, s in enumerate(r['status']) if s != (1, p.n * p.n)]
    if nb_: bad.append('%d of %d jobs did not report status 1 and %d words (first: job %d gave %s)' % (len(nb_), len(r['status']), p.n * p.n, nb_[0], r['status'][nb_[0]]))
    wrong = sum(1 for i in range(p.N) for j in range(p.N) if r['C'][i][j] != want[i][j])
    if wrong: bad.append('%d of %d words of C differ from the Python product' % (wrong, p.N * p.N))
    return bad

def main(argv=None, open_board=None, out=print, sleep=time.sleep, clock=time.time):
    import argparse, ram_kept_v3 as R
    ap = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    ap.add_argument('--build', required=True); ap.add_argument('--N', type=int, default=56); ap.add_argument('--n', type=int, default=7); ap.add_argument('--blocks', default='1,2,4')
    ap.add_argument('--bits', type=int, default=8); ap.add_argument('--assemble', default='card'); ap.add_argument('--rounds', type=int, default=1); ap.add_argument('--seed', type=int, default=20261207); ap.add_argument('--text')
    a = ap.parse_args(argv); P = R.parse_build(a.build)
    if not 1 <= a.bits <= 32: out('--bits must be 1 to 32'); return 2
    try: blocks = [int(x) for x in a.blocks.split(',')]
    except ValueError: out('--blocks: a list of numbers, like 1,2,4'); return 2
    if any(k < 1 or k > P['blocks'] for k in blocks): out('this build has %d blocks; --blocks asks for %s' % (P['blocks'], a.blocks)); return 2
    if open_board is None:
        os.environ.setdefault('SCORE_JTAG_K', str(P['k'])); open_board = lambda: hs.Board('jtag')
    b = open_board(); card = R.Card(b, sleep=sleep); v = b.version()
    if v['version'] < 11: out('not the batch-sequencer design (board version %d)' % v['version']); return 2
    imem = v.get('imem_words', 1024); A, Bm = make_matrices(a.N, a.bits, a.seed); t0 = clock(); want = full_product(A, Bm); t_ref = clock() - t0
    out('panel matrix test, build %s, board version %d: C = A x B, %d x %d, tiles %d x %d (%d jobs, window %d words), words below 2^%d, assemble on the card by: %s'
        % (a.build, v['version'], a.N, a.N, a.n, a.n, (a.N // a.n) ** 2, J.HDR + 2 * a.n * a.N + a.n * a.n, a.bits, a.assemble))
    out('the host\'s own Python product for the check: %.2f s (not part of any run)' % t_ref); allok = True; rows = []
    for rnd_ in range(a.rounds):
        for nb in blocks:
            try: p = plan(a.N, a.n, nb, imem=imem, dsh=P['dsh'], assemble=a.assemble)
            except (PanelError, JC.JobCompError, F.FlowError) as e: out('cannot plan: %s' % e); return 2
            t0 = clock(); r = run_once(p, card, v, A, Bm, say=out, sleep=sleep, clock=clock); wall = clock() - t0
            bad = check_result(p, r, want); allok &= not bad
            if 'C' in r:
                card_s = max(r['clocks'].values()) / 50e6 if r['clocks'] else 0.0
                out('blocks %d: wall %.2f s = load %.2f + run %.2f (card %.2f s, 50 MHz assumed) + readback %.2f;  link: %d words out (%.0f KB), %d words in (%.0f KB);  %s'
                    % (nb, wall, r['load'], r['run'], card_s, r['readback'], r['words_out'], 8 * r['words_out'] / 1024, r['words_in'], 4 * r['words_in'] / 1024, 'C is right' if not bad else 'WRONG: ' + '; '.join(bad)))
                rows.append((nb, wall, r['load'], r['run'], card_s, r['readback']))
            else: out('blocks %d: %s' % (nb, '; '.join(bad)))
    if a.N == 56 and a.n == 7: out('for comparison, the earlier design (#1862 to #1864, 56 x 56, tiles 14 x 14, 4 blocks): 324,142 bytes out, 5.47 s wall (load 2.63, wait 2.20, add and checks 0.55)')
    if a.text: open(a.text, 'w').write('rows (blocks, wall, load, run, card, readback): %r\n' % (rows,))
    out('RESULT: ' + ('PASS: every C is right' if allok else 'FAIL'))
    return 0 if allok else 1

if __name__ == '__main__': sys.exit(main(sys.argv[1:]))
