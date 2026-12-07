#!/usr/bin/env python3
"""scale_t9_v2 (ledger #1905): scale_t9_v1.py (left as it is) with the SHELL NAMED: --shell (default score_shell_v48). v1 drove score_shell_v37 through scale_t1_t2_v4, which cannot read a build name with a d<DSH> part (d8192) and does not know the unit width of the build, so lw 4 and 5 were refused before a run (#1905, Alan's T8 on ht4s8u32n2i1024d8192j128: lw 0 to 3 correct, lw 4 and 5 "did not finish cleanly (code 2)"). The rig is now scale_t1_t2_v5 and the helpers scale_t5_t6_v7. Nothing else changed.
(Old header:) scale_t9_v1.py (ledger #1790): scale test T9 (multi-stage) of USAGE_MANUAL_AND_SCALE_TESTS_PLAN_v1.md, through the shell's own `add` and `run` (score_shell_v38), built on scale_t1_t2_v4.py (Rig) and scale_t5_t6_v3.py (run_lines, nums, MIX).
The plan text said a stage could not reuse earlier results without a host round trip; the shell already has pipelines (`add KIND from=J argfrom=J`, measured in #1548: the card's own answer of job J feeds the data (`from`) or the arg (`argfrom`) of a later job, each stage its own wave, the Python answers are computed along the chain).  What it does not have is one stage reading SEVERAL jobs' answers (manual, "known open items"); this script does that on the host.
  (a) PIPELINES: P pipelines (default 12) of 3 stages, each with random data of 4 to 40 words: stage 1 an element-wise kind (vprefix vscale vgain vxor), stage 2 `from=` stage 1 (an element-wise kind or a reduction), stage 3 a reduction `from=` the previous one (vsum vmax vmin vcount crc32); a third of the pipelines get a fourth job whose arg is the stage 3 answer (`argfrom=`).  All pipelines run together in ONE run (waves 1 to 4), and the shell compares the card's answer of every job with the Python chain.
  (b) MERGE: K chunks (default 16, then 64, then 120) of 100 random words each (up to 12,000 words, more than one block's 256-word shared RAM holds, or one job's window): one job per chunk gives a partial answer (vsum, vmax, vmin, or vcount), the host reads the K partial answers back from the card's results and adds ONE job that merges them (vsum of the partial sums, vmax of the maxima, vmin of the minima, vsum of the partial counts), and the card's merged answer must equal the Python answer over ALL the words (programs.examples refs, independent of the card).
A run that gives no answer (the link failed) is NO ANSWER, not wrong.  Needs the build loaded.
  nix shell nixpkgs#openocd --command python3 scale_t9_v1.py [--blocks 8] [--build ht8s8u32n2i1024] [--pipes 12] [--chunks 16,64,120] [--chunk-words 100] [--seed 9] [--log t9.log] [--dry]
One RESULT line; exit 0 all good, 1 a wrong answer, 2 refused to start, 3 no wrong answer but some runs gave no answer."""
import sys, os, re, random, argparse
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import scale_t1_t2_v5 as T
import scale_t5_t6_v7 as M
from programs.examples import vmax_ref, crc32_ref
from programs.examples_v2 import vmin_ref
from programs.examples_v3 import vcount_ref

M32 = 0xffffffff
ELEM = [('vprefix', None), ('vscale', 3), ('vgain', 200), ('vxor', 255)]       # element-wise kinds (arg: fixed or random)
RED = ['vsum', 'vmax', 'vmin', 'vcount', 'crc32']                              # reductions (one answer word)
REDARG = {'vsum': None, 'vmax': None, 'vmin': None, 'vcount': 1000, 'crc32': None}


def build_pipelines(rng, npipes):
    """-> lines (starting with clear), description list [(job numbers, kinds)]"""
    lines, desc = ['clear'], []
    for _ in range(npipes):
        base = sum(1 for l in lines if l.startswith('add ')); n = rng.randint(4, 40)
        k1, a1 = rng.choice(ELEM); k2 = rng.choice([e[0] for e in ELEM] + ['vmax', 'vmin', 'vsum']); a2 = dict(ELEM).get(k2) if k2 in dict(ELEM) else None
        k3 = rng.choice(RED); a3 = REDARG[k3]
        lines.append('add %s %s%s' % (k1, M.nums(rng, n), (' arg=%d' % a1) if a1 else ''))
        lines.append('add %s from=%d%s' % (k2, base, (' arg=%d' % a2) if a2 else ''))
        lines.append('add %s from=%d%s' % (k3, base + 1, (' arg=%d' % a3) if a3 else ''))
        kinds = [k1, k2, k3]; ids = [base, base + 1, base + 2]
        if rng.random() < 1 / 3:
            k4 = rng.choice(['vxor', 'vgain', 'vcount']); lines.append('add %s %s argfrom=%d' % (k4, M.nums(rng, rng.randint(3, 20)), base + 2)); kinds.append(k4); ids.append(base + 3)
        desc.append((ids, kinds))
    return lines, desc


def merge_ref(kind, words):
    """the Python answer for the whole data (independent of the card)"""
    if kind == 'vsum': return sum(words) & M32
    if kind == 'vmax': return vmax_ref(words, 0, 1)[0]
    if kind == 'vmin': return vmin_ref(words, 0, 1)[0]
    if kind == 'vcount': return vcount_ref(words, REDARG['vcount'], 1)[0]
    raise ValueError(kind)


MERGE_KIND = {'vsum': 'vsum', 'vmax': 'vmax', 'vmin': 'vmin', 'vcount': 'vsum'}


def t9a(rig, npipes, seed, put=print):
    out = dict(runs=0, wrong=0, noanswer=0, setup=0, jobs=0, correct=0, stages=0)
    rng = random.Random(seed); lines, desc = build_pipelines(rng, npipes)
    for l in lines:
        o, e, _ = rig.do(l)
        if e: out['setup'] += 1; put('pipelines: setting up %r failed: %s' % (l[:60], o.strip()[-150:])); return out
    wo, _, _ = rig.do('waves'); m = re.search(r'in (\d+) waves?, (\d+) stages', wo); out['stages'] = int(m.group(2)) if m else 0
    text, errs, runs = rig.do('run'); njobs = sum(1 for l in lines if l.startswith('add '))
    fin = re.search(r'^(\d+) of (\d+) jobs match', text, re.M); parts = [(int(x), int(y)) for x, y in re.findall(r'(\d+) of (\d+) jobs correct', text)]
    if fin:                                                 # every wave ran: the shell's own total over all jobs
        c, tot = int(fin.group(1)), int(fin.group(2))
        if tot != njobs: out['noanswer'] += 1; put('pipelines: NO ANSWER (the shell reported %d of %d jobs)' % (tot, njobs)); return out
        out.update(runs=1, correct=c, jobs=tot)
        if c != tot:
            out['wrong'] += 1; bad = [(int(x.group(1)), x.group(2)) for x in re.finditer(r'^job (\d+)\s+(\w+).*DIFFERENT', text, re.M)]
            put('pipelines: WRONG %d of %d jobs: %s' % (tot - c, tot, ', '.join('job %d %s' % b for b in bad[:8])))
        else: put('pipelines: %d pipelines, %d jobs in %d stages, %d of %d correct (every job compared with the Python chain)' % (npipes, tot, out['stages'], c, tot))
    elif any(x < y for x, y in parts):                      # a wave had a wrong job and the shell stopped there
        out['wrong'] += 1; w = re.search(r'wave (\d+) did not finish', text); out.update(jobs=njobs)
        put('pipelines: WRONG: a wave gave a wrong answer (%s); the shell stopped there: %s' % ('wave %s' % w.group(1) if w else 'wave ?', '; '.join(l.strip()[:90] for l in text.split('\n') if re.match(r'\s+job \d+ \(', l))[:200]))
    else: out['noanswer'] += 1; put('pipelines: NO ANSWER: %s' % ' | '.join(l for l in text.split('\n') if 'error' in l.lower() or 'no result' in l)[:200])
    return out


def t9b(rig, kind, k, cw, seed, put=print):
    """one merge: K chunks of cw words -> K partial answers -> one merging job -> compared with the Python answer over all words"""
    out = dict(status='ok', jobs=0, correct=0, got=None, want=None); rng = random.Random(seed)
    words = [rng.getrandbits(32) for _ in range(k * cw)]; chunks = [words[i * cw:(i + 1) * cw] for i in range(k)]; a = REDARG[kind]
    lines = ['clear'] + ['add %s %s%s' % (kind, ' '.join(map(str, ch)), (' arg=%d' % a) if a else '') for ch in chunks]
    r = M.run_lines(rig, lines)
    if r['status'] == 'setup': out['status'] = 'setup'; put('%s x %d: setting up failed: %s' % (kind, k, r['text'].strip()[-140:])); return out
    if r['status'] == 'noanswer': out['status'] = 'noanswer'; put('%s x %d chunks: NO ANSWER in the chunk run: %s' % (kind, k, ' | '.join(l for l in r['text'].split('\n') if 'error' in l.lower())[:140])); return out
    out['jobs'] += r['total']; out['correct'] += r['correct']
    if r['status'] == 'wrong': out['status'] = 'wrong'; put('%s x %d chunks: WRONG in the chunk run: %s' % (kind, k, '; '.join('job %d %s' % b for b in r['bad'][:4]))); return out
    partial = [x[1][0] for x in r['answers']]
    if len(partial) != k: out['status'] = 'wrong'; put('%s x %d chunks: the chunk run gave %d answers' % (kind, k, len(partial))); return out
    mk = MERGE_KIND[kind]; r2 = M.run_lines(rig, ['clear', 'add %s %s' % (mk, ' '.join(map(str, partial)))])
    if r2['status'] == 'setup': out['status'] = 'setup'; put('%s x %d: setting up the merge failed: %s' % (kind, k, r2['text'].strip()[-140:])); return out
    if r2['status'] == 'noanswer': out['status'] = 'noanswer'; put('%s x %d chunks: NO ANSWER in the merge run' % (kind, k)); return out
    out['jobs'] += r2['total']; out['correct'] += r2['correct']; got = r2['answers'][0][1][0] if r2['answers'] else None; want = merge_ref(kind, words); out.update(got=got, want=want)
    if r2['status'] == 'wrong' or got != want: out['status'] = 'wrong'; put('%s x %d chunks of %d words (%d words): WRONG: merged answer %s, Python answer over all the words %s' % (kind, k, cw, k * cw, got, want))
    else: put('%s x %d chunks of %d words (%d words): merged answer %d equals the Python answer over all the words' % (kind, k, cw, k * cw, got))
    return out


def main(argv):
    ap = argparse.ArgumentParser(description=__doc__.split('\n')[0]); ap.add_argument('--seed', type=int, default=9); ap.add_argument('--pipes', type=int, default=12)
    ap.add_argument('--chunks', default='16,64,120'); ap.add_argument('--chunk-words', type=int, default=100); ap.add_argument('--blocks', type=int, default=8); ap.add_argument('--build', default='ht8s8u32n2i1024')
    ap.add_argument('--log'); ap.add_argument('--shell', default='score_shell_v48'); ap.add_argument('--dry', action='store_true'); a = ap.parse_args(argv)
    try: ks = [int(x) for x in a.chunks.split(',') if x]
    except ValueError: ks = []
    if not ks or not all(1 <= k <= 120 for k in ks) or not (1 <= a.pipes <= 60) or not (1 <= a.chunk_words <= 100) or not (1 <= a.blocks <= 64): print('RESULT: refused: pipes 1 to 60, chunks a list of 1 to 120 (the merge job holds at most 124 answers), chunk-words 1 to 100, blocks 1 to 64'); return 2
    print('JTAG clock: ' + T.jtag_clock())
    def put(s):
        print(s)
        if a.log: open(a.log, 'a').write(s + '\n')
    if a.dry:
        l, d = build_pipelines(random.Random(a.seed), a.pipes)
        print('T9: %d pipelines of 3 stages (+ argfrom jobs), %d jobs, in one run; then merges of %s chunks of %d words for vsum vmax vmin vcount; seed %d' % (a.pipes, len(l) - 1, ks, a.chunk_words, a.seed))
        print('first pipeline:'); [print('  ' + x[:100]) for x in l[1:4]]; print('RESULT: dry run, nothing sent to the card'); return 0
    try: rig = T.Rig(shell_module=__import__('importlib').import_module(a.shell), build=a.build, blocks=a.blocks)
    except Exception as e: print('RESULT: refused: the shell could not start: %s: %s' % (type(e).__name__, e)); return 2
    for l in ['use ' + a.build, 'set blocks %d' % a.blocks, 'set lw 0']:
        o, e, _ = rig.do(l)
        if e: print('RESULT: stopped: setting up %r failed: %s' % (l, o.strip()[-200:])); return 2
    wrong = noans = setup = jobs = correct = 0; merges = 0
    o = t9a(rig, a.pipes, a.seed, put); wrong += o['wrong']; noans += o['noanswer']; setup += o['setup']; jobs += o['jobs']; correct += o['correct']
    for kind in ('vsum', 'vmax', 'vmin', 'vcount'):
        for i, k in enumerate(ks):
            o = t9b(rig, kind, k, a.chunk_words, a.seed + 100 * (i + 1) + len(kind), put); jobs += o['jobs']; correct += o['correct']
            wrong += o['status'] == 'wrong'; noans += o['status'] == 'noanswer'; setup += o['status'] == 'setup'; merges += o['status'] == 'ok'
    tail = 'JTAG clock %s' % T.jtag_clock()
    if wrong or setup: print('RESULT: FAULT FOUND: %d part(s) wrong or not set up, %d of %d jobs correct  (%s)' % (wrong + setup, correct, jobs, tail)); return 1
    if noans: print('RESULT: no wrong answer, but %d part(s) gave no answer (%d of %d jobs correct, %d merges correct)  (%s)' % (noans, correct, jobs, merges, tail)); return 3
    print('RESULT: every pipeline answer correct and every merged answer equals the Python answer over all the words: %d pipelines, %d merges of up to %d words, %d of %d jobs  (%s)' % (a.pipes, merges, max(ks) * a.chunk_words, correct, jobs, tail)); return 0


if __name__ == '__main__': sys.exit(main(sys.argv[1:]))
