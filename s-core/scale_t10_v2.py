#!/usr/bin/env python3
"""scale_t10_v2 (ledger #1905): scale_t10_v1.py (left as it is) with the SHELL NAMED: --shell (default score_shell_v48). v1 drove score_shell_v37 through scale_t1_t2_v4, which cannot read a build name with a d<DSH> part (d8192) and does not know the unit width of the build, so lw 4 and 5 were refused before a run (#1905, Alan's T8 on ht4s8u32n2i1024d8192j128: lw 0 to 3 correct, lw 4 and 5 "did not finish cleanly (code 2)"). The rig is now scale_t1_t2_v5 and the helpers scale_t5_t6_v7. Nothing else changed.
(Old header:) scale_t10_v1.py (ledger #1792): scale test T10 (work larger than the card) of USAGE_MANUAL_AND_SCALE_TESTS_PLAN_v1.md, through the shell's own `add` and `run` (score_shell_v38), built on scale_t1_t2_v4.py (Rig), scale_t5_t6_v3.py (nums) and scale_t9_v1.py (merge_ref).
What exists already: the shell cuts a design bigger than the far RAM into waves and runs a pipeline stage by stage (`from=`); what T10 checks is that this holds at a size well beyond what the card holds at once.
  (a) DEEP: C chains (default 8, one per block) of D stages (default 40) on 16 random words: stage 1 vprefix, then D-1 random element-wise stages (vprefix vscale vgain vxor), each `from=` the one before, so 40 waves.  The programs of the stages added together are several times the 1,024-word code store of a block (printed from the shell's plan), so the work could never be loaded as ONE program: every stage is loaded as its own wave.  The shell compares every job with the Python chain.
  (b) TREE: N chunks (default 600) of 100 random words (60,000 words in all, about as much as the far RAM, 65,536 words, and far more than one block's 256 shared words or one job's window of 124 words): one job per chunk (the shell cuts them into waves), then the partial answers are read back and merged by jobs of at most F partials (default 100), level after level, until ONE answer is left, which must equal the Python answer over ALL the words (programs.examples refs, independent of the card).  For vsum, vmax, vmin and vcount (counting words above 2**31, about half of them, so a wrong comparison would show; T9's threshold of 1000 counted nearly everything).
A run that gives no answer (the link failed) is NO ANSWER, not wrong.  Needs the build loaded.
  nix shell nixpkgs#openocd --command python3 scale_t10_v1.py [--blocks 8] [--build ht8s8u32n2i1024] [--chains 8] [--depth 40] [--chunks 600] [--chunk-words 100] [--fan 100] [--parts a,b] [--seed 10] [--log t10.log] [--dry]
One RESULT line; exit 0 all good, 1 a wrong answer, 2 refused to start, 3 no wrong answer but some runs gave no answer."""
import sys, os, re, json, time, random, argparse
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import scale_t1_t2_v5 as T
import scale_t5_t6_v7 as M
import scale_t9_v2 as N9
from programs.examples_v3 import vcount_ref

M32 = 0xffffffff
ELEM = [('vprefix', None), ('vscale', 3), ('vgain', 200), ('vxor', 255)]
THRESH = 2 ** 31
MERGE_KIND = {'vsum': 'vsum', 'vmax': 'vmax', 'vmin': 'vmin', 'vcount': 'vsum'}


def chain_lines(rng, chains, depth):
    lines = ['clear']; n = 0
    for _ in range(chains):
        lines.append('add vprefix %s' % M.nums(rng, 16)); n += 1
        for _ in range(1, depth):
            k, a = rng.choice(ELEM); lines.append('add %s from=%d%s' % (k, n - 1, (' arg=%d' % a) if a else '')); n += 1
    return lines


def run_any(rig, lines):
    """-> dict(status ok|wrong|noanswer|setup, answers=[words per job], waves, jobs, correct, text, seconds); works for one wave or many (the shell's own total 'N of M jobs match' is used)"""
    r = dict(status='setup', answers=[], waves=0, jobs=0, correct=0, text='', seconds=0.0)
    for l in lines:
        o, e, _ = rig.do(l)
        if e: r['text'] = o; return r
    njobs = sum(1 for l in lines if l.startswith('add '))
    wo, _, _ = rig.do('waves'); m = re.search(r'in (\d+) waves?', wo); r['waves'] = int(m.group(1)) if m else 1
    t0 = time.time(); text, errs, runs = rig.do('run'); r['seconds'] = time.time() - t0; r['text'] = text
    fin = re.search(r'^(\d+) of (\d+) jobs match', text, re.M); parts = [(int(x), int(y)) for x, y in re.findall(r'(\d+) of (\d+) jobs correct', text)]
    if fin:
        c, tot = int(fin.group(1)), int(fin.group(2))
        if tot != njobs: r['status'] = 'noanswer'; return r
        r.update(jobs=tot, correct=c)
        try: res = json.load(open(rig.sh.set['out'])); r['answers'] = [list(x['result']) for x in sorted(res, key=lambda x: x['job'])]
        except (OSError, ValueError, KeyError): r['status'] = 'noanswer'; return r
        r['status'] = 'ok' if c == tot else 'wrong'; return r
    r['status'] = 'wrong' if any(x < y for x, y in parts) else 'noanswer'; return r


def code_words(rig):
    """-> {kind: code words} from the shell's plan of one job of each element-wise kind (no card)"""
    out = {}
    for k, a in ELEM:
        for l in ['clear', 'add %s 1 2 3 4%s' % (k, (' arg=%d' % a) if a else '')]: rig.do(l)
        o, _, _ = rig.do('plan'); m = re.search(r'jobs? \(%s\), code (\d+)/(\d+) words' % k, o)
        if m: out[k] = (int(m.group(1)), int(m.group(2)))
    return out


def t10a(rig, chains, depth, seed, put=print):
    out = dict(status='ok', jobs=0, correct=0, waves=0); rng = random.Random(seed); lines = chain_lines(rng, chains, depth); cw = code_words(rig)
    r = run_any(rig, lines); out.update(jobs=r['jobs'], correct=r['correct'], waves=r['waves'], status=r['status'])
    kinds = [re.match(r'add (\w+)', l).group(1) for l in lines if l.startswith('add ')]; per_chain = sum(cw.get(k, (0, 0))[0] for k in kinds[:depth]); store = max([v[1] for v in cw.values()] or [1024])
    if r['status'] == 'setup': put('chains: setting up failed: %s' % r['text'].strip()[-160:])
    elif r['status'] == 'noanswer': put('chains: NO ANSWER: %s' % ' | '.join(l for l in r['text'].split('\n') if 'error' in l.lower() or 'no result' in l)[:200])
    elif r['status'] == 'wrong': put('chains: WRONG: %d of %d jobs: %s' % (r['jobs'] - r['correct'], r['jobs'], '; '.join(l.strip()[:90] for l in r['text'].split('\n') if 'DIFFERENT' in l)[:260] or 'a wave stopped'))
    else: put('chains: %d chains of %d stages (%d jobs) in %d waves, %d of %d correct; one chain\'s stage programs add up to about %d code words against a code store of %d words; %.0f s' % (chains, depth, r['jobs'], r['waves'], r['correct'], r['jobs'], per_chain, store, r['seconds']))
    return out


def t10b(rig, kind, nchunks, cw, fan, seed, put=print):
    out = dict(status='ok', jobs=0, correct=0, levels=0, got=None, want=None); rng = random.Random(seed)
    words = [rng.getrandbits(32) for _ in range(nchunks * cw)]; a = THRESH if kind == 'vcount' else None
    lines = ['clear'] + ['add %s %s%s' % (kind, ' '.join(map(str, words[i * cw:(i + 1) * cw])), (' arg=%d' % a) if a else '') for i in range(nchunks)]
    r = run_any(rig, lines); out['levels'] = 1; w0 = r['waves']
    def bail(s, why):
        out['status'] = s; put('%s x %d chunks of %d words (%d words): %s' % (kind, nchunks, cw, nchunks * cw, why)); return out
    if r['status'] != 'ok':
        return bail(r['status'], {'setup': 'setting up failed: ' + r['text'].strip()[-120:], 'noanswer': 'NO ANSWER in the chunk run', 'wrong': 'WRONG in the chunk run: %d of %d jobs' % (r['jobs'] - r['correct'], r['jobs'])}[r['status']])
    out['jobs'] += r['jobs']; out['correct'] += r['correct']
    partial = [x[0] for x in r['answers'] if x]
    if len(partial) != nchunks: return bail('wrong', 'WRONG: the chunk run gave %d answers for %d jobs' % (len(partial), nchunks))
    mk = MERGE_KIND[kind]
    while len(partial) > 1:
        groups = [partial[i:i + fan] for i in range(0, len(partial), fan)]
        r = run_any(rig, ['clear'] + ['add %s %s' % (mk, ' '.join(map(str, g))) for g in groups]); out['levels'] += 1
        if r['status'] != 'ok': return bail(r['status'], 'NO ANSWER' if r['status'] == 'noanswer' else 'WRONG' if r['status'] == 'wrong' else 'setting up failed: ' + r['text'].strip()[-100:])
        out['jobs'] += r['jobs']; out['correct'] += r['correct']; partial = [x[0] for x in r['answers'] if x]
        if len(partial) != len(groups): return bail('wrong', 'WRONG: a merge level gave %d answers for %d jobs' % (len(partial), len(groups)))
    got = partial[0]; want = vcount_ref(words, THRESH, 1)[0] if kind == 'vcount' else N9.merge_ref(kind, words); out.update(got=got, want=want)
    if got != want: return bail('wrong', 'WRONG: merged answer %s, Python answer over all the words %s' % (got, want))
    put('%s x %d chunks of %d words (%d words, %d levels, first level in %d waves): merged answer %d equals the Python answer over all the words' % (kind, nchunks, cw, nchunks * cw, out['levels'], w0, got)); return out


def main(argv):
    ap = argparse.ArgumentParser(description=__doc__.split('\n')[0]); ap.add_argument('--seed', type=int, default=10); ap.add_argument('--chains', type=int, default=8); ap.add_argument('--depth', type=int, default=40)
    ap.add_argument('--chunks', type=int, default=600); ap.add_argument('--chunk-words', type=int, default=100); ap.add_argument('--fan', type=int, default=100); ap.add_argument('--parts', default='a,b')
    ap.add_argument('--blocks', type=int, default=8); ap.add_argument('--build', default='ht8s8u32n2i1024'); ap.add_argument('--log'); ap.add_argument('--shell', default='score_shell_v48'); ap.add_argument('--dry', action='store_true'); a = ap.parse_args(argv)
    parts = set(x for x in a.parts.split(',') if x)
    if not parts or not parts <= {'a', 'b'} or not (1 <= a.chains <= 60) or not (2 <= a.depth <= 200) or not (2 <= a.chunks <= 1000) or not (1 <= a.chunk_words <= 100) or not (2 <= a.fan <= 120) or not (1 <= a.blocks <= 64):
        print('RESULT: refused: chains 1 to 60, depth 2 to 200, chunks 2 to 1000, chunk-words 1 to 100, fan 2 to 120 (a merge job holds at most 124 words), parts a and/or b'); return 2
    print('JTAG clock: ' + T.jtag_clock())
    def put(s):
        print(s)
        if a.log: open(a.log, 'a').write(s + '\n')
    if a.dry:
        print('T10: (a) %d chains of %d stages (%d jobs, %d waves); (b) %d chunks of %d words (%d words) merged by jobs of at most %d partials for vsum vmax vmin vcount; seed %d; parts %s' % (a.chains, a.depth, a.chains * a.depth, a.depth, a.chunks, a.chunk_words, a.chunks * a.chunk_words, a.fan, a.seed, ','.join(sorted(parts))))
        print('RESULT: dry run, nothing sent to the card'); return 0
    try: rig = T.Rig(shell_module=__import__('importlib').import_module(a.shell), build=a.build, blocks=a.blocks)
    except Exception as e: print('RESULT: refused: the shell could not start: %s: %s' % (type(e).__name__, e)); return 2
    for l in ['use ' + a.build, 'set blocks %d' % a.blocks, 'set lw 0']:
        o, e, _ = rig.do(l)
        if e: print('RESULT: stopped: setting up %r failed: %s' % (l, o.strip()[-200:])); return 2
    wrong = noans = setup = jobs = correct = 0; merges = 0; t0 = time.time()
    if 'a' in parts:
        o = t10a(rig, a.chains, a.depth, a.seed, put); jobs += o['jobs']; correct += o['correct']; wrong += o['status'] == 'wrong'; noans += o['status'] == 'noanswer'; setup += o['status'] == 'setup'
    if 'b' in parts:
        for i, kind in enumerate(('vsum', 'vmax', 'vmin', 'vcount')):
            o = t10b(rig, kind, a.chunks, a.chunk_words, a.fan, a.seed + 10 * (i + 1), put); jobs += o['jobs']; correct += o['correct']
            wrong += o['status'] == 'wrong'; noans += o['status'] == 'noanswer'; setup += o['status'] == 'setup'; merges += o['status'] == 'ok'
    tail = '%.0f s; JTAG clock %s' % (time.time() - t0, T.jtag_clock())
    if wrong or setup: print('RESULT: FAULT FOUND: %d part(s) wrong or not set up, %d of %d jobs correct  (%s)' % (wrong + setup, correct, jobs, tail)); return 1
    if noans: print('RESULT: no wrong answer, but %d part(s) gave no answer (%d of %d jobs correct)  (%s)' % (noans, correct, jobs, tail)); return 3
    print('RESULT: every answer correct: %s%s  (%d of %d jobs; %s)' % ('%d chains of %d stages' % (a.chains, a.depth) if 'a' in parts else '', (' and ' if 'a' in parts else '') + '%d tree merges of %d words each' % (merges, a.chunks * a.chunk_words) if 'b' in parts else '', correct, jobs, tail)); return 0


if __name__ == '__main__': sys.exit(main(sys.argv[1:]))
