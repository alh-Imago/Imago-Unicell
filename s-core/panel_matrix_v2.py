#!/usr/bin/env python3
"""panel_matrix_v2.py (ledger #1869): panel_matrix_v1.py (left as it is, proven on the card in #1868) that knows the WAIT LIMIT of the sequencer.  Found in #1869: with words below 2^32 the 7 x 7 tile jobs of v1 ran past the longest WAIT the card
allows and block 0 stopped with error 6 ("a WAIT timed out").  The WAIT field of the batch sequencer (fpga/batch_seq.v) is 16 bits of 1,024-clock ticks: at most 65,535 x 1,024 = 67.1 million clocks = 1.34 s at 50 MHz, for ALL the jobs of one batch.
What v2 adds: it ESTIMATES the clocks of every job from the real data and refuses, or cuts the batches shorter, before anything is sent.
  steps of a job  = n * sum over the words of its B panel of (11 + 6.5 * bit length)      (the shift-and-add loop of matmul_rect.s; within 2% of the interpreter's step count in #1869 checks)
  clocks of a job = steps * CLK_PER_STEP (135)                                           (ONE calibration from the card run of #1868: 155,494 interpreter steps took about 0.415 s = 133.5 clocks a step, words below 2^8;
                                                                                          other instruction mixes may differ: this is an ESTIMATE, hence the margin below)
  a batch of k jobs on S slices takes about ceil(k / S) rounds of the slowest job; a batch is kept below MARGIN (0.8) of the WAIT limit.
  --n auto picks the largest tile size that divides N, fits the shared RAM and gives a job below the margin; --per-batch K caps the jobs of a batch (the planner also lowers it to what the margin allows).
Everything else (the design, the flow, the checks, the sentinel statuses) is v1's, imported.
  nix shell nixpkgs#openocd --command python3 panel_matrix_v2.py --build ht4s8u32n2i1024d8192j128 --bits 32 --n auto
Options as v1, and --n auto (the largest tile that fits; not always the fastest; default 7, the size proven in #1868), --per-batch K (default 16), --margin F (default 0.8), --clk-per-step C (default 135).  Exit code 0 = every run right, 1 = a wrong C or a job that did not report, 2 = could not run."""
import sys, os, time
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); sys.path.insert(0, os.path.join(HERE, 'fpga'))
import jobio as J, jobcomp as JC
import blockflow_v1 as F, programs.examples_v10 as E
import panel_matrix_v1 as P1
from panel_matrix_v1 import PanelError, Plan, make_matrices, full_product, host_image, write_image, read_result, run_once, check_result

WAIT_LIMIT = 0xFFFF * 1024          # clocks: the longest WAIT of the sequencer (16-bit count of 1,024-clock ticks)
CLK_PER_STEP = 135                  # clocks per interpreter step, calibrated once on the card (#1868)
MARGIN = 0.8

def job_steps(n, bpanel): return n * sum(11 + 6.5 * w.bit_length() for w in bpanel)
def panel_words(Bm, N, n, K): return [Bm[k][K * n + j] for k in range(N) for j in range(n)]
def worst_job_clocks(Bm, N, n, cps=CLK_PER_STEP): return max(job_steps(n, panel_words(Bm, N, n, K)) for K in range(N // n)) * cps

def fits(N, n, dsh, Bm, margin=MARGIN, cps=CLK_PER_STEP):
    return N % n == 0 and J.HDR + 2 * n * N + n * n <= dsh and worst_job_clocks(Bm, N, n, cps) <= margin * WAIT_LIMIT

def choose_n(N, dsh, Bm, margin=MARGIN, cps=CLK_PER_STEP):
    """the largest tile size that divides N, fits the shared RAM and keeps one job under the margin; None when none does"""
    for n in range(min(N, 255), 0, -1):
        if fits(N, n, dsh, Bm, margin, cps): return n
    return None

def plan(N, n, nb, imem=1024, dsh=8192, assemble='card', far_words=1 << 16, script_base=0x0100, data_base=0x4000, Bm=None, per_batch=16, slices=8, margin=MARGIN, cps=CLK_PER_STEP):
    """as panel_matrix_v1.plan, and with Bm (the matrix B) the jobs are timed: a tile whose job is over the margin of the WAIT limit is refused (with the largest tile that would do), and a batch gets no more jobs than the margin allows"""
    if assemble not in ('card', 'tile'): raise PanelError("assemble must be 'card' or 'tile'")
    if n < 1 or N < 1 or N % n: raise PanelError('N (%d) must be a multiple of the tile size n (%d)' % (N, n))
    if N > 255 or n > 255: raise PanelError('the program packs its sizes in 8 bits each: N and n must be 255 or less')
    g = N // n; ww = J.HDR + 2 * n * N + n * n
    if ww > dsh: raise PanelError('a job window of %d words does not fit the shared RAM (%d words): use a smaller n' % (ww, dsh))
    cap = per_batch; est = None
    if Bm is not None:
        est = worst_job_clocks(Bm, N, n, cps)
        if est > margin * WAIT_LIMIT:
            alt = choose_n(N, dsh, Bm, margin, cps)
            raise PanelError('a %d x %d tile job would take about %.2f s on the card (estimate: %d clocks at %d clocks a step for these words), more than %.0f%% of the longest WAIT the sequencer allows (%.2f s at 50 MHz); %s'
                             % (n, n, est / 50e6, est, cps, 100 * margin, WAIT_LIMIT / 50e6, ('use --n %d' % alt) if alt else 'no tile size of this N is short enough: use a smaller N or words with fewer bits'))
        cap = max(1, min(per_batch, int(margin * WAIT_LIMIT // est) * slices))
    P1.register(imem, dsh); arg = E.pack(n, N, n)
    p = Plan(); p.N, p.n, p.g, p.nb, p.assemble, p.window_words, p.arg = N, n, g, nb, assemble, ww, arg
    p.est_job_clocks, p.batch_cap = est, cap
    p.FH = data_base; p.FA = p.FH + J.HDR; p.FB = p.FA + N * N; p.FC = p.FB + N * N; p.FS = p.FC + N * N; p.FCODE = p.FS + 2 * g * g
    p.jobs = [(I, K) for I in range(g) for K in range(g)]
    blocks = [[t for t in range(len(p.jobs)) if t % nb == k] for k in range(nb)]
    p.flow = F.Flow(script_base=script_base, data_base=data_base, far_words=far_words); p.nodes = []; p.links = {}; p.codeat = {}; p.image = {}; p.hdr = None
    nextcode = p.FCODE; p.batches = []
    for k, ts in enumerate(blocks):
        if not ts: continue
        tasks = [JC.Task(P1.KIND, [0] * (2 * n * N), out_len=n * n, arg=arg) for _ in ts]
        prev = None
        for bi, b in enumerate(JC.pack(tasks, imem, dsh, cap)):
            mine = [ts[i] for i in b]; first = {}; jobs = []
            for cid, t in enumerate(mine):
                jobs.append(JC.PJob(cid, P1.KIND, [0] * (2 * n * N), n * n, arg=arg, clone_of=first.get(P1.KIND), pad=ww, lw=0)); first.setdefault(P1.KIND, cid)
            lk = J.build_link(jobs, shared_words=dsh, code_words=imem); key = tuple(lk.words)
            if key not in p.codeat:
                p.codeat[key] = nextcode; p.links[key] = lk
                for i, w in enumerate(lk.words): p.image[nextcode + i] = w & P1.M32
                nextcode += len(lk.words)
            for j in jobs:
                h = J.prepare(lk, j); base = J.window_base(lk, j); hd = [h[base + i] for i in range(J.HDR)]
                if p.hdr is None: p.hdr = hd
                elif p.hdr != hd: raise PanelError('the job headers differ between jobs; one shared header image cannot serve them')
            node = p.flow.node('b%d_%d' % (k, bi), k); node.steps(P1._script_fn(p, lk, jobs, mine, p.codeat[key]))
            if prev is not None: p.flow.after(prev, node)
            prev = node; p.nodes.append(node); p.batches.append((k, bi, mine))
    if nextcode > far_words: raise PanelError('far RAM is full: the plan needs %d words, the far RAM has %d' % (nextcode, far_words))
    for i, w in enumerate(p.hdr): p.image[p.FH + i] = w & P1.M32
    p.far_end = nextcode; p.flow.place()
    return p

def main(argv=None, open_board=None, out=print, sleep=time.sleep, clock=time.time):
    import argparse, host_sc as hs, ram_kept_v3 as R
    ap = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    ap.add_argument('--build', required=True); ap.add_argument('--N', type=int, default=56); ap.add_argument('--n', default='7'); ap.add_argument('--blocks', default='1,2,4')
    ap.add_argument('--bits', type=int, default=8); ap.add_argument('--assemble', default='card'); ap.add_argument('--rounds', type=int, default=1); ap.add_argument('--seed', type=int, default=20261207)
    ap.add_argument('--per-batch', type=int, default=16); ap.add_argument('--margin', type=float, default=MARGIN); ap.add_argument('--clk-per-step', type=float, default=CLK_PER_STEP); ap.add_argument('--text')
    a = ap.parse_args(argv); P = R.parse_build(a.build)
    if not 1 <= a.bits <= 32: out('--bits must be 1 to 32'); return 2
    try: blocks = [int(x) for x in a.blocks.split(',')]
    except ValueError: out('--blocks: a list of numbers, like 1,2,4'); return 2
    if any(k < 1 or k > P['blocks'] for k in blocks): out('this build has %d blocks; --blocks asks for %s' % (P['blocks'], a.blocks)); return 2
    if open_board is None:
        os.environ.setdefault('SCORE_JTAG_K', str(P['k'])); open_board = lambda: hs.Board('jtag')
    b = open_board(); card = R.Card(b, sleep=sleep); v = b.version()
    if v['version'] < 11: out('not the batch-sequencer design (board version %d)' % v['version']); return 2
    imem = v.get('imem_words', 1024); slices = v.get('S', 8); A, Bm = make_matrices(a.N, a.bits, a.seed); t0 = clock(); want = full_product(A, Bm); t_ref = clock() - t0
    if a.n == 'auto':
        n = choose_n(a.N, P['dsh'], Bm, a.margin, a.clk_per_step)
        if n is None: out('no tile size of N = %d gives a job short enough for the longest WAIT (%.2f s) with words of %d bits' % (a.N, WAIT_LIMIT / 50e6, a.bits)); return 2
    else:
        try: n = int(a.n)
        except ValueError: out('--n: a number or auto'); return 2
    out('panel matrix test v2, build %s, board version %d: C = A x B, %d x %d, tiles %d x %d (%d jobs, window %d words), words below 2^%d, assemble on the card by: %s'
        % (a.build, v['version'], a.N, a.N, n, n, (a.N // n) ** 2 if a.N % n == 0 else 0, J.HDR + 2 * n * a.N + n * n, a.bits, a.assemble))
    out('the host\'s own Python product for the check: %.2f s (not part of any run)' % t_ref); allok = True; rows = []
    for rnd_ in range(a.rounds):
        for nb in blocks:
            try: p = plan(a.N, n, nb, imem=imem, dsh=P['dsh'], assemble=a.assemble, Bm=Bm, per_batch=a.per_batch, slices=slices, margin=a.margin, cps=a.clk_per_step)
            except (PanelError, JC.JobCompError, F.FlowError) as e: out('cannot plan: %s' % e); return 2
            if rnd_ == 0 and nb == blocks[0]:
                out('estimate (not measured): the slowest job about %.2f s, at most %d jobs a batch (%d slices), the longest WAIT the sequencer allows %.2f s'
                    % (p.est_job_clocks / 50e6, p.batch_cap, slices, WAIT_LIMIT / 50e6))
            t0 = clock(); r = run_once(p, card, v, A, Bm, say=out, sleep=sleep, clock=clock); wall = clock() - t0
            bad = check_result(p, r, want); allok &= not bad
            if 'C' in r:
                card_s = max(r['clocks'].values()) / 50e6 if r['clocks'] else 0.0
                out('blocks %d: wall %.2f s = load %.2f + run %.2f (card %.2f s, 50 MHz assumed) + readback %.2f;  link: %d words out (%.0f KB), %d words in (%.0f KB);  %s'
                    % (nb, wall, r['load'], r['run'], card_s, r['readback'], r['words_out'], 8 * r['words_out'] / 1024, r['words_in'], 4 * r['words_in'] / 1024, 'C is right' if not bad else 'WRONG: ' + '; '.join(bad)))
                rows.append((nb, wall, r['load'], r['run'], card_s, r['readback']))
            else: out('blocks %d: %s' % (nb, '; '.join(bad)))
    if a.text: open(a.text, 'w').write('n %d; rows (blocks, wall, load, run, card, readback): %r\n' % (n, rows))
    out('RESULT: ' + ('PASS: every C is right' if allok else 'FAIL'))
    return 0 if allok else 1

if __name__ == '__main__': sys.exit(main(sys.argv[1:]))
